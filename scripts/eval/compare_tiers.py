"""比较两份 paper 记录标注（实验 E1：证据级别；E3：模型），以 --ref 为参考，--pred 为被评测方。

匹配规则
  实体：(type, key)。key = norm 归一化（小写、只保留字母和数字）。--loose 时 Tissue/Disease 再做
        包含匹配（"colorectal cancer" ⊂ "metastatic colorectal cancer"）。
  关系：(type, head_key, tail_key)。head 为 "P" 时 head_key = "P"；否则取实体的 key。
  只比较两边都有的 PMID；默认剔除 in_scope=peripheral 的论文在实体和关系上的计分（论文级字段仍比较）。
指标
  按实体类型、关系类型的 micro P / R / F1，按论文做 bootstrap（1000 次）给出 95% 置信区间；
  论文级字段（category、in_scope、new_data、gold_priority）的一致率；familiarity 分布。

用法
  python scripts/eval/compare_tiers.py --ref annotations/pilot/pilot_v0.jsonl \
      --pred annotations/deepseek_abstract/pilot15_extract-v1.jsonl --name pilot_E3 [--group-file selection.jsonl]
输出 reports/compare_<name>.md 和 .json
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def key(s) -> str:
    return re.sub(r"[^a-z0-9]", "", str(s or "").lower())


def load(path):
    out = {}
    for l in open(path):
        if l.strip():
            r = json.loads(l)
            out[r["pmid"]] = r
    return out


ALIASES = {}


def load_aliases(path):
    """别名表（name, type, canonical）：匹配前先把实体名映射到规范名。"""
    import csv
    for row in csv.DictReader(open(path), delimiter="\t"):
        if row.get("canonical"):
            ALIASES[(row["type"], key(row["name"]))] = key(row["canonical"])


def unspecified_key(typ, k):
    """各种"未指定平台"写法（"Spatial omics (unspecified)" 等）统一成一个兜底节点。"""
    return "unspecified" if typ == "Platform" and "unspecified" in k else k


def items(rec):
    ents = {}
    for e in rec.get("entities", []):
        k = key(e.get("norm") or e.get("mention"))
        if ALIASES:
            k = unspecified_key(e["type"], ALIASES.get((e["type"], k), k))
        ents[e["id"]] = (e["type"], k)
    E = set(ents.values())
    R = set()
    for r in rec.get("relations", []):
        h = "P" if r.get("head") == "P" else (ents.get(r.get("head"), (None, None))[1])
        t = ents.get(r.get("tail"), (None, None))[1]
        if h and t:
            R.add((r["type"], h, t))
    return E, R


def loose_match(a, b_set, typ):
    """Tissue/Disease 的包含匹配。"""
    if a in b_set:
        return True
    if typ in ("Tissue", "Disease"):
        return any(a[1] and x[0] == a[0] and (a[1] in x[1] or x[1] in a[1]) for x in b_set)
    return False


def counts(ref, pred, pmids, loose):
    """返回 {(层, 类型): [tp, fp, fn]}，层 = ent / rel。"""
    c = collections.defaultdict(lambda: [0, 0, 0])
    per_paper = {}
    for p in pmids:
        rr, pr = ref[p], pred[p]
        if rr.get("in_scope") == "peripheral":
            per_paper[p] = {}
            continue
        RE, RR = items(rr)
        PE, PR = items(pr)
        pc = collections.defaultdict(lambda: [0, 0, 0])
        for layer, R_, P_ in (("ent", RE, PE), ("rel", RR, PR)):
            for x in P_:
                typ = x[0]
                hit = loose_match(x, R_, typ) if (loose and layer == "ent") else (x in R_)
                pc[(layer, typ)][0 if hit else 1] += 1
            for x in R_:
                typ = x[0]
                hit = loose_match(x, P_, typ) if (loose and layer == "ent") else (x in P_)
                if not hit:
                    pc[(layer, typ)][2] += 1
        per_paper[p] = dict(pc)
        for k, v in pc.items():
            for i in range(3):
                c[k][i] += v[i]
    return c, per_paper


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else float("nan")
    r = tp / (tp + fn) if tp + fn else float("nan")
    f = 2 * p * r / (p + r) if p == p and r == r and p + r else float("nan")
    return p, r, f


def bootstrap(per_paper, keyset, n=1000, seed=0):
    rng = random.Random(seed)
    papers = list(per_paper)
    out = collections.defaultdict(list)
    for _ in range(n):
        smp = [rng.choice(papers) for _ in papers]
        agg = collections.defaultdict(lambda: [0, 0, 0])
        for p in smp:
            for k, v in per_paper[p].items():
                for i in range(3):
                    agg[k][i] += v[i]
                for lay in ("ent", "rel"):
                    if k[0] == lay:
                        for i in range(3):
                            agg[(lay, "ALL")][i] += v[i]
        for k in keyset:
            out[k].append(prf(*agg[k])[2])
    ci = {}
    for k, v in out.items():
        v = sorted(x for x in v if x == x)
        ci[k] = (v[int(0.025 * len(v))], v[int(0.975 * len(v)) - 1]) if v else (float("nan"),) * 2
    return ci


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--loose", action="store_true")
    ap.add_argument("--group-file", help="selection JSONL（pmid, group），分组报告 purposive / random")
    ap.add_argument("--aliases", help="别名表 data/vocab/aliases.tsv；给了就先归一再匹配")
    args = ap.parse_args()
    if args.aliases:
        load_aliases(args.aliases)
    ref, pred = load(args.ref), load(args.pred)
    common = sorted(set(ref) & set(pred))
    groups = {"all": common}
    if args.group_file:
        g = {json.loads(l)["pmid"]: json.loads(l)["group"] for l in open(args.group_file) if l.strip()}
        for name in ("purposive", "random"):
            groups[name] = [p for p in common if g.get(p) == name]

    lines = [f"# 标注对比：{args.name}", "",
             f"- 参考：`{args.ref}`；被评测：`{args.pred}`；共同论文 {len(common)} 篇；匹配：{'宽松' if args.loose else '严格'}{'，先按别名表归一' if args.aliases else ''}", ""]
    result = {}
    for gname, pmids in groups.items():
        if not pmids:
            continue
        c, per = counts(ref, pred, pmids, args.loose)
        for lay in ("ent", "rel"):
            c[(lay, "ALL")] = [sum(v[i] for k, v in c.items() if k[0] == lay and k[1] != "ALL") for i in range(3)]
        ci = bootstrap(per, list(c.keys()))
        rows = []
        for k in sorted(c, key=lambda k: (k[0], k[1] != "ALL", k[1])):
            tp, fp, fn = c[k]
            p, r, f = prf(tp, fp, fn)
            rows.append({"层": "实体" if k[0] == "ent" else "关系", "类型": k[1], "TP": tp, "FP": fp, "FN": fn,
                         "P": round(p, 3), "R": round(r, 3), "F1": round(f, 3),
                         "F1 95% CI": f"[{ci[k][0]:.2f}, {ci[k][1]:.2f}]"})
        df = pd.DataFrame(rows)
        # 论文级字段
        agree = {}
        for fld in ("category", "in_scope", "new_data", "gold_priority"):
            pairs = [(ref[p].get(fld), pred[p].get(fld)) for p in pmids]
            agree[fld] = round(sum(a == b for a, b in pairs) / len(pairs), 3)
        fam = collections.Counter(pred[p].get("familiarity") for p in pmids)
        result[gname] = {"n": len(pmids), "table": rows, "agreement": agree, "pred_familiarity": dict(fam)}
        lines += [f"## 分组：{gname}（{len(pmids)} 篇）", "", df.to_markdown(index=False), "",
                  "论文级字段一致率：" + "，".join(f"{k} {v:.0%}" for k, v in agree.items()), "",
                  f"被评测方的 familiarity 分布：{dict(fam)}", ""]
    out = ROOT / "reports" / f"compare_{args.name}"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".md").write_text("\n".join(lines) + "\n")
    out.with_suffix(".json").write_text(json.dumps(result, ensure_ascii=False, indent=1, default=str))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
