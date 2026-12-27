"""实验 E2：训练数据泄漏探针。

比较"只给标题"的铜标准和银标准（读摘要）。逐篇计算实体和关系的 F1，再按两个维度分组：
  - familiarity（模型自报 0 / 1 / 2）；
  - 发表日期在 Claude 知识截止（默认 2026-07-01）之前还是之后。
如果模型"认得"的论文、或截止之前的论文，只看标题就能推断得明显更准，说明模型的知识里含有这些论文，
用 LLM 直接做前沿预测（E7）时必须把测试窗口放在截止之后。

用法：python scripts/eval/leakage.py --title annotations/bronze/title_probe/title_part*.jsonl \
          --silver annotations/silver/silver_v1.jsonl [--cutoff 2026-07-01]
输出 reports/leakage_E2.md、.csv
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "eval"))
from compare_tiers import items, prf  # noqa: E402

CORPUS = ROOT / "data" / "corpus" / "spatial_corpus.parquet"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", nargs="+", required=True)
    ap.add_argument("--silver", required=True)
    ap.add_argument("--cutoff", default="2026-07-01")
    args = ap.parse_args()
    title = {}
    for f in args.title:
        for l in open(f):
            if l.strip():
                r = json.loads(l)
                title[r["pmid"]] = r
    silver = {json.loads(l)["pmid"]: json.loads(l) for l in open(args.silver) if l.strip()}
    dates = pd.read_parquet(CORPUS, columns=["pmid", "pub_date"]).set_index("pmid")["pub_date"].to_dict()
    rows = []
    for p in sorted(set(title) & set(silver)):
        s, t = silver[p], title[p]
        if s.get("in_scope") == "peripheral":
            continue
        SE, SR = items(s)
        TE, TR = items(t)
        row = {"pmid": p, "familiarity_title": t.get("familiarity"), "familiarity_silver": s.get("familiarity"),
               "post_cutoff": (dates.get(p) or "") >= args.cutoff}
        for nm, a, b in (("ent", TE, SE), ("rel", TR, SR)):
            tp = len(a & b)
            P, R, F = prf(tp, len(a - b), len(b - a))
            row.update({f"{nm}_P": P, f"{nm}_R": R, f"{nm}_F1": F if F == F else 0.0, f"{nm}_n_ref": len(b)})
        # 只看"非平凡"实体：Method / Platform / Dataset（标题里最难猜、最依赖记忆的部分）
        hard = lambda E: {x for x in E if x[0] in ("Method", "Platform", "Dataset")}
        a, b = hard(TE), hard(SE)
        row["hard_R"] = len(a & b) / len(b) if b else None
        rows.append(row)
    D = pd.DataFrame(rows)
    lines = ["# E2 训练数据泄漏探针", "",
             f"- 共同论文 {len(D)} 篇（剔除 peripheral）；知识截止 {args.cutoff}。",
             "- 指标：只给标题的推断 vs 银标准（读摘要）。hard_R = Method/Platform/Dataset 实体的召回率。", ""]
    for g in ("familiarity_title", "post_cutoff"):
        t = D.groupby(g).agg(n=("pmid", "count"), ent_F1=("ent_F1", "mean"), rel_F1=("rel_F1", "mean"),
                             hard_R=("hard_R", "mean")).round(3)
        lines += [f"## 按 {g} 分组", "", t.to_markdown(), ""]
    t = D.groupby(["post_cutoff", "familiarity_title"]).agg(n=("pmid", "count"), ent_F1=("ent_F1", "mean"),
                                                             hard_R=("hard_R", "mean")).round(3)
    lines += ["## 交叉", "", t.to_markdown(), "",
              f"- 自报 familiarity 的一致性（标题探针 vs 读摘要后）：{(D.familiarity_title == D.familiarity_silver).mean():.1%}"]
    out = ROOT / "reports" / "leakage_E2"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".md").write_text("\n".join(lines) + "\n")
    D.to_csv(out.with_suffix(".csv"), index=False)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
