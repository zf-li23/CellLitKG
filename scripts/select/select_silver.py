"""银标准选文：按领域知识结构有目的地选 N 篇，另加随机分层对照组（PLAN.md 阶段 2）。

思路
1. 领域框架 = 铜标准（领域级）里的 Method / Platform 名称 + VirtualCell 演化树的模型名
   + tracker 弱标签（technology、tags、biological_topic）。
2. 每篇论文的"覆盖单元" =
     - 标题和摘要里出现的框架实体（按名称做词边界匹配）；
     - tracker 标签两两组合：technology×tag、technology×topic、tag×topic。
3. 有目的选文 = 在类别配额和年份配额约束下做贪心最大覆盖：每一步选新增覆盖权重最大的论文。
   另外按 PLAN.md 的配比富集方法和 benchmark 论文、Data Resource 和 VirtualCell 相关论文。
4. 随机对照组 = 在全部有摘要的论文中按类别分层随机抽样，和有目的选的那部分不重叠，
   用来给出无偏的准确率估计。

输出
  annotations/silver/selection_v1.jsonl      每篇一行：pmid、group、stratum、入选理由、入选顺序
  annotations/silver/silver_input_v1.jsonl   标注输入：pmid、title、abstract、年份、日期、doi、弱标签
  reports/silver_selection.md                分布和覆盖统计

用法：python scripts/select/select_silver.py [--n-purposive 350] [--n-random 50] [--seed 20261228]
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import math
import random
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data" / "corpus" / "spatial_corpus.parquet"
BRONZE_GLOB = str(ROOT / "annotations" / "bronze" / "domain" / "*.jsonl")
VC_TREE = Path("/home/zf-li23/VirtualCell/scripts/evo_tree.json")
OUT_DIR = ROOT / "annotations" / "silver"
REPORT = ROOT / "reports" / "silver_selection.md"

# VirtualCell 模型名里和普通英文词撞车的，不做字符串匹配
VC_AMBIGUOUS = {"STATE", "SCALE", "STORM", "STACK", "GET", "Tabula", "Teddy", "CAPTAIN", "PULSAR",
                "KRONOS", "HEIST", "SCARF", "SQUALL", "X-Cell", "GeneJepa"}
# 框架实体名出现在超过这个比例的摘要里，视为泛化词，不参与覆盖计算
MAX_DOC_FREQ = 0.03
METHOD_CUE = re.compile(r"outperform|state-of-the-art|benchmark|superior to|compared with existing|"
                        r"compared to existing|surpass", re.I)
CUTOFF = "2026-07-01"  # Claude 知识截止（2026-06）之后

# 有目的选文的类别配额（占 N 的比例）。Technology + Benchmark 约 40%，实现"方法和 benchmark 富集约 30%"
CATEGORY_SHARE = {"Research": 0.38, "Technology": 0.30, "Benchmark": 0.10, "Review": 0.07,
                  "Data Resource": 0.09, "Protocol": 0.06}
# 年份配额：按 sqrt(论文数) 分配，让早期论文也有足够代表；另外保证截止之后的论文不少于 MIN_POST_CUTOFF
MIN_POST_CUTOFF_SHARE = 0.20


def load_bronze_names() -> dict[str, str]:
    """返回 {名称: 实体类型}。铜标准还没产出时返回空字典。"""
    names = {}
    for f in sorted(glob.glob(BRONZE_GLOB)):
        for line in open(f):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            for e in rec.get("entities", []):
                if e.get("type") not in ("Method", "Platform"):
                    continue
                cands = [e.get("norm"), e.get("mention")] + list((e.get("attrs") or {}).get("aliases", []) or [])
                for n in cands:
                    if isinstance(n, str) and len(n.strip()) >= 3:
                        names.setdefault(n.strip(), e["type"])
    return names


def load_vc_names() -> list[str]:
    tree = json.loads(VC_TREE.read_text())
    return [n["name"] for n in tree["nodes"] if n["name"] not in VC_AMBIGUOUS]


def compile_matchers(names):
    """名称 → 正则。含大写字母的名称按大小写敏感匹配，全小写的名称不区分大小写。"""
    out = {}
    for n in names:
        pat = r"(?<![A-Za-z0-9])" + re.escape(n) + r"(?![A-Za-z0-9])"
        flags = 0 if any(c.isupper() for c in n) else re.I
        out[n] = re.compile(pat, flags)
    return out


def split_multi(s):
    return [x.strip() for x in s.split(";") if x.strip()] if isinstance(s, str) else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-purposive", type=int, default=350)
    ap.add_argument("--n-random", type=int, default=50)
    ap.add_argument("--seed", type=int, default=20261228)
    ap.add_argument("--exclude", nargs="*", default=[str(ROOT / "annotations/pilot/pilot_v0_sample.jsonl")],
                    help="已经标过的 PMID（JSONL，含 pmid 字段），不再入选")
    args = ap.parse_args()
    rng = random.Random(args.seed)

    df = pd.read_parquet(CORPUS)
    df = df[df["has_abstract"]].copy()
    excluded = set()
    for f in args.exclude:
        if Path(f).exists():
            excluded |= {json.loads(l)["pmid"] for l in open(f) if l.strip()}
    df = df[~df["pmid"].isin(excluded)]
    df["text"] = df["title"].fillna("") + " " + df["abstract"].fillna("")
    print(f"候选论文（有摘要、未标过）：{len(df)}")

    # ---------- 1. 框架实体匹配 ----------
    bronze = load_bronze_names()
    vc = load_vc_names()
    framework = {n: t for n, t in bronze.items()}
    for n in vc:
        framework.setdefault(n, "Method")
    matchers = compile_matchers(framework)
    texts = df["text"].tolist()
    hits = collections.defaultdict(list)
    for n, rx in matchers.items():
        idx = [i for i, t in enumerate(texts) if rx.search(t)]
        if 0 < len(idx) <= MAX_DOC_FREQ * len(texts):
            for i in idx:
                hits[i].append(n)
    vc_set = set(vc)
    print(f"框架实体：铜标准 {len(bronze)} 个名称，VirtualCell {len(vc)} 个；"
          f"在语料中出现（且不是泛化词）的 {len({n for v in hits.values() for n in v})} 个")

    # ---------- 2. 覆盖单元 ----------
    units, unit_w = [], collections.Counter()
    for i, r in enumerate(df.itertuples()):
        tech, tags, topic = split_multi(r.technology), split_multi(r.tags), split_multi(r.biological_topic)
        u = {f"ent:{n}" for n in hits.get(i, [])}
        u |= {f"tt:{a}|{b}" for a in tech for b in tags}
        u |= {f"tp:{a}|{b}" for a in tech for b in topic}
        u |= {f"gp:{a}|{b}" for a in tags for b in topic}
        units.append(u)
        unit_w.update(u)
    # 权重：实体 2 分；标签组合按稀有程度给分（出现越少越值得覆盖），上限 1
    weight = {}
    for u, c in unit_w.items():
        weight[u] = 2.0 if u.startswith("ent:") else min(1.0, 3.0 / math.sqrt(c))

    # ---------- 3. 配额 ----------
    n = args.n_purposive
    df["post_cutoff"] = df["pub_date"].fillna("") >= CUTOFF
    df["year_bin"] = pd.cut(df["pub_year"].astype(float), [0, 2019, 2021, 2023, 2024, 2025, 2027],
                            labels=["≤2019", "2020-21", "2022-23", "2024", "2025", "2026+"]).astype(str)
    cat_quota = {c: round(s * n) for c, s in CATEGORY_SHARE.items()}
    yb_counts = df["year_bin"].value_counts()
    sq = {k: math.sqrt(v) for k, v in yb_counts.items()}
    yb_quota = {k: math.ceil(1.15 * n * v / sum(sq.values())) for k, v in sq.items()}  # 留 15% 余量
    min_post = math.ceil(MIN_POST_CUTOFF_SHARE * n)

    cats = df["category"].fillna("Research").tolist()
    ybs = df["year_bin"].tolist()
    posts = df["post_cutoff"].tolist()
    method_cue = [bool(METHOD_CUE.search(t)) or hc for t, hc in zip(texts, df["has_code"])]
    is_vc = [any(x in vc_set for x in hits.get(i, [])) for i in range(len(df))]
    peripheral = (df["relevance"] == "peripheral").tolist()

    # ---------- 4. 贪心最大覆盖 ----------
    covered, chosen, reasons = set(), [], {}
    cat_cnt, yb_cnt = collections.Counter(), collections.Counter()
    jitter = [rng.random() * 1e-3 for _ in range(len(df))]
    alive = set(i for i in range(len(df)) if not peripheral[i])
    while len(chosen) < n and alive:
        n_post_needed = max(0, min_post - sum(posts[i] for i in chosen))
        slots_left = n - len(chosen)
        must_post = n_post_needed >= slots_left
        best, best_g = None, -1.0
        for i in alive:
            c = cats[i] if cats[i] in cat_quota else "Research"
            if cat_cnt[c] >= cat_quota[c] or yb_cnt[ybs[i]] >= yb_quota.get(ybs[i], 0):
                continue
            if must_post and not posts[i]:
                continue
            g = sum(weight[u] for u in units[i] - covered)
            if c in ("Technology", "Benchmark") and method_cue[i]:
                g *= 1.3  # 富集方法和 benchmark 论文
            if is_vc[i]:
                g *= 1.5  # 富集 VirtualCell 模型相关论文（DERIVED_FROM 的评测）
            g += jitter[i]
            if g > best_g:
                best, best_g = i, g
        if best is None:  # 配额都满了但还没选够：放开年份配额
            yb_quota = {k: v + 5 for k, v in yb_quota.items()}
            continue
        new_units = units[best] - covered
        covered |= units[best]
        chosen.append(best)
        alive.discard(best)
        c = cats[best] if cats[best] in cat_quota else "Research"
        cat_cnt[c] += 1
        yb_cnt[ybs[best]] += 1
        reasons[best] = {
            "gain": round(best_g, 3),
            "new_entities": sorted(u[4:] for u in new_units if u.startswith("ent:"))[:10],
            "n_new_label_combos": sum(1 for u in new_units if not u.startswith("ent:")),
            "method_cue": method_cue[best], "virtualcell": is_vc[best],
        }

    # ---------- 5. 随机分层对照组 ----------
    rest = [i for i in range(len(df)) if i not in set(chosen)]
    by_cat = collections.defaultdict(list)
    for i in rest:
        by_cat[cats[i]].append(i)
    total = len(rest)
    rand = []
    alloc = {c: max(1, round(args.n_random * len(v) / total)) for c, v in by_cat.items()}
    while sum(alloc.values()) > args.n_random:  # 四舍五入后调整到正好 n_random
        c = max(alloc, key=lambda k: alloc[k] - args.n_random * len(by_cat[k]) / total)
        alloc[c] -= 1
    while sum(alloc.values()) < args.n_random:
        c = max(alloc, key=lambda k: args.n_random * len(by_cat[k]) / total - alloc[k])
        alloc[c] += 1
    for c, k in alloc.items():
        rand += rng.sample(by_cat[c], min(k, len(by_cat[c])))

    # ---------- 6. 输出 ----------
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = df.reset_index(drop=True)
    sel, inp = [], []
    for rank, i in enumerate(chosen + rand):
        r = rows.iloc[i]
        group = "purposive" if rank < len(chosen) else "random"
        sel.append({"pmid": r["pmid"], "group": group, "rank": rank, "category_tracker": r["category"],
                    "year_bin": r["year_bin"], "post_cutoff": bool(r["post_cutoff"]),
                    "reason": reasons.get(i)})
        inp.append({"pmid": r["pmid"], "title": r["title"], "abstract": r["abstract"],
                    "pub_year": int(r["pub_year"]) if pd.notna(r["pub_year"]) else None,
                    "pub_date": r.get("pub_date"), "journal": r["journal"], "doi": r["doi"],
                    "domains": r["domains"], "category_tracker": r["category"],
                    "weak_labels": {k: r[k] for k in ["tags", "technology", "biological_topic", "relevance"]},
                    "group": group})
    # 随机打乱标注顺序（不影响 group），避免批次之间系统性差异；有目的组和随机组交错
    order = list(range(len(inp)))
    rng.shuffle(order)
    with open(OUT_DIR / "selection_v1.jsonl", "w") as f:
        for s in sel:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    with open(OUT_DIR / "silver_input_v1.jsonl", "w") as f:
        for k in order:
            f.write(json.dumps(inp[k], ensure_ascii=False, default=str) + "\n")

    # ---------- 7. 报告 ----------
    S = pd.DataFrame(sel)
    all_units_w = sum(weight.values())
    cov_w = sum(weight[u] for u in covered)
    ents_in_corpus = {u for u in unit_w if u.startswith("ent:")}
    ent_cov = len({u for u in covered if u.startswith("ent:")})
    rand_cov = set().union(*(units[i] for i in rand)) if rand else set()
    # 对照：同样篇数的纯随机样本能覆盖多少，体现有目的选文的价值
    base = rng.sample(range(len(df)), n)
    base_cov = set().union(*(units[i] for i in base))
    lines = [
        "# 银标准选文报告（selection_v1）", "",
        f"- 种子 {args.seed}；候选 {len(df)} 篇（有摘要，排除试标的 {len(excluded)} 篇）；有目的选 {len(chosen)} 篇，随机对照组 {len(rand)} 篇。",
        f"- 框架实体：铜标准 {len(bronze)} 个名称 + VirtualCell {len(vc)} 个；在语料中出现的 {len(ents_in_corpus)} 个。",
        f"- 有目的选覆盖：框架实体 {ent_cov}/{len(ents_in_corpus)}，加权覆盖率 {cov_w / all_units_w:.1%}。"
        f"同样篇数的纯随机样本：框架实体 {len({u for u in base_cov if u.startswith('ent:')})}，"
        f"加权覆盖率 {sum(weight[u] for u in base_cov) / all_units_w:.1%}。",
        f"- Claude 知识截止（{CUTOFF}）之后的论文：有目的组 {int(S[S.group=='purposive'].post_cutoff.sum())} 篇，"
        f"随机组 {int(S[S.group=='random'].post_cutoff.sum())} 篇。", "",
        "## 类别分布", "", S.groupby(["group", "category_tracker"]).size().unstack(0).fillna(0).astype(int).to_markdown(), "",
        "## 年份分布", "", S.groupby(["group", "year_bin"]).size().unstack(0).fillna(0).astype(int).to_markdown(), "",
        f"- 有方法类线索（有代码或摘要出现 outperform/benchmark 等）的：{sum(method_cue[i] for i in chosen)} 篇；"
        f"VirtualCell 相关：{sum(is_vc[i] for i in chosen)} 篇。",
    ]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
