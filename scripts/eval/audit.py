"""金标准抽检（PLAN.md 4.4）：Claude 逐条核对 DeepSeek 全文抽取的关系，给出金标准的准确率锚点。

prep：从金标准里随机抽 N 篇，把每条关系展开成一行待判条目，写到 annotations/audit/audit_sheet.jsonl。
      每行：audit_id、pmid、fulltext_path、relation（类型、头、尾、evidence）。
      判定由 Claude 子智能体完成：阅读 fulltext_path 对应的全文节选，给每行填
        verdict ∈ {correct, wrong, unsupported}：
          correct      全文支持这条关系，实体识别和类型都对
          wrong        关系类型、实体或方向错了
          unsupported  全文找不到依据（包括 evidence 不在原文中）
        以及 note（≤ 20 词）。另外每篇填一条 missed：明显漏掉的重要关系（最多 3 条），用于粗估召回。
score：读取判定结果，按关系类型统计准确率和 95% 置信区间（Wilson），写 reports/audit_gold.md。

用法：
  python scripts/eval/audit.py prep --gold annotations/gold/gold_extract-v1.jsonl --inputs annotations/gold/fulltext_input_top.jsonl --n 20
  python scripts/eval/audit.py score --judged annotations/audit/audit_judged.jsonl
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUD = ROOT / "annotations" / "audit"


def wilson(k, n, z=1.96):
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def prep(a):
    gold = [json.loads(l) for l in open(a.gold) if l.strip()]
    paths = {json.loads(l)["pmid"]: json.loads(l).get("fulltext_path") for l in open(a.inputs) if l.strip()}
    gold = [g for g in gold if paths.get(g["pmid"]) and g.get("relations")]
    excl = set()
    for fp in a.exclude_judged or []:
        excl |= {json.loads(l)["pmid"] for l in open(fp) if l.strip()}
    if excl:
        gold = [g for g in gold if g["pmid"] not in excl]
        print(f"排除已抽检 PMID {len(excl)} 篇，剩余候选 {len(gold)} 篇")
    random.Random(a.seed).shuffle(gold)
    AUD.mkdir(parents=True, exist_ok=True)
    n_rel = 0
    rng = random.Random(a.seed)
    out = Path(a.out) if a.out else AUD / "audit_sheet.jsonl"
    with open(out, "w") as f:
        for g in gold[: a.n]:
            ents = {e["id"]: e for e in g.get("entities", [])}
            name = lambda i: "PAPER" if i == "P" else f"{ents.get(i, {}).get('type')}:{ents.get(i, {}).get('norm')}"
            text = re.sub(r"\s+", " ", Path(paths[g["pmid"]]).read_text())
            # 每篇最多 max_per_paper 条：按关系类型轮流抽，保证各类型都有
            by_type = collections.defaultdict(list)
            for k, r in enumerate(g["relations"]):
                by_type[r["type"]].append((k, r))
            for v in by_type.values():
                rng.shuffle(v)
            picked = []
            while len(picked) < a.max_per_paper and any(by_type.values()):
                for t in sorted(by_type):
                    if by_type[t] and len(picked) < a.max_per_paper:
                        picked.append(by_type[t].pop())
            for k, r in sorted(picked):
                ev = re.sub(r"\s+", " ", r.get("evidence") or "")
                i = text.find(ev) if ev else -1
                ctx = text[max(0, i - 300): i + len(ev) + 300] if i >= 0 else None
                f.write(json.dumps({"audit_id": f"{g['pmid']}-{k}", "pmid": g["pmid"], "fulltext_path": paths[g["pmid"]],
                                    "type": r["type"], "head": name(r["head"]), "tail": name(r["tail"]),
                                    "evidence": r.get("evidence"), "attrs": r.get("attrs"),
                                    "evidence_found": i >= 0, "context": ctx,
                                    "verdict": None, "error_type": None, "note": None}, ensure_ascii=False) + "\n")
                n_rel += 1
    print(f"抽检 {min(a.n, len(gold))} 篇，{n_rel} 条关系 → {out}")


def score(a):
    raw = [json.loads(l) for fp in a.judged for l in open(fp) if l.strip()]
    rows = raw
    rows = [r for r in rows if r.get("verdict") in ("correct", "wrong", "unsupported")]
    by = collections.defaultdict(collections.Counter)
    for r in rows:
        by[r["type"]][r["verdict"]] += 1
        by["ALL"][r["verdict"]] += 1
    lines = ["# 金标准抽检（Claude 核对 DeepSeek 全文抽取）", "",
             f"- 判定条目 {len(rows)} 条，来自 {len({r['pmid'] for r in rows})} 篇论文。", "",
             "| 关系类型 | n | correct | wrong | unsupported | 准确率 | 95% CI |", "|---|---|---|---|---|---|---|"]
    for t in ["ALL"] + sorted(k for k in by if k != "ALL"):
        c = by[t]
        n = sum(c.values())
        lo, hi = wilson(c["correct"], n)
        lines.append(f"| {t} | {n} | {c['correct']} | {c['wrong']} | {c['unsupported']} | "
                     f"{c['correct'] / n:.1%} | [{lo:.1%}, {hi:.1%}] |")
    errs = collections.Counter(r.get("error_type") or "(未分类)" for r in rows if r["verdict"] != "correct")
    if errs:
        lines += ["", "| 错误类型 | 条数 |", "|---|---|"] + [f"| {e} | {n} |" for e, n in errs.most_common()]
    missed = [r for r in raw if r.get("missed")]
    if missed:
        n_m = sum(len(m["missed"]) for m in missed)
        lines += ["", f"- 抽检者列出的明显漏标：{n_m} 条（每篇最多 3 条，只用于粗估召回）。"]
    out = Path(a.out) if a.out else ROOT / "reports" / "audit_gold.md"
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prep")
    p.add_argument("--gold", required=True)
    p.add_argument("--inputs", required=True)
    p.add_argument("--n", type=int, default=20)
    p.add_argument("--max-per-paper", type=int, default=12)
    p.add_argument("--seed", type=int, default=20261228)
    p.add_argument("--exclude-judged", nargs="*", default=None, help="已抽检的 judged 文件，其中的 PMID 不再抽")
    p.add_argument("--out", default=None, help="抽检表输出路径（默认 annotations/audit/audit_sheet.jsonl）")
    s = sub.add_parser("score")
    s.add_argument("--judged", required=True, nargs="+", help="可给多个文件，合并统计")
    s.add_argument("--out", default=None, help="报告输出路径（默认 reports/audit_gold.md）")
    a = ap.parse_args()
    prep(a) if a.cmd == "prep" else score(a)


if __name__ == "__main__":
    main()
