"""银标准覆盖率曲线：不设篇数上限，把贪心最大覆盖一直跑到 100%，回答"按知识结构应该覆盖多少篇"。

覆盖单元和权重与 select_silver.py 完全相同（框架实体 + tracker 标签两两组合）。
用 lazy greedy（覆盖函数是次模函数，边际增益只会变小），比逐步全量重算快得多；不设类别和年份配额。
已经入选银标准的 400 篇作为起点，曲线从它们的覆盖率开始。

输出
  reports/coverage_curve.md                      达到 85% / 90% / 95% / 99% / 100% 覆盖各需要多少篇
  annotations/silver/expansion_order_v1.jsonl    银标准以外的论文按边际增益排序（继续标注时按这个顺序）
用法：python scripts/select/coverage_curve.py
"""
from __future__ import annotations

import heapq
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "select"))
import select_silver as S  # noqa: E402


def main():
    df = pd.read_parquet(S.CORPUS)
    df = df[df["has_abstract"]].reset_index(drop=True)
    df["text"] = df["title"].fillna("") + " " + df["abstract"].fillna("")
    framework = dict(S.load_bronze_names())
    for n in S.load_vc_names():
        framework.setdefault(n, "Method")
    texts = df["text"].tolist()
    hits = {}
    for n, rx in S.compile_matchers(framework).items():
        idx = [i for i, t in enumerate(texts) if rx.search(t)]
        if 0 < len(idx) <= S.MAX_DOC_FREQ * len(texts):
            for i in idx:
                hits.setdefault(i, []).append(n)
    units, cnt = [], {}
    for i, r in enumerate(df.itertuples()):
        tech, tags, topic = S.split_multi(r.technology), S.split_multi(r.tags), S.split_multi(r.biological_topic)
        u = {f"ent:{n}" for n in hits.get(i, [])}
        u |= {f"tt:{a}|{b}" for a in tech for b in tags}
        u |= {f"tp:{a}|{b}" for a in tech for b in topic}
        u |= {f"gp:{a}|{b}" for a in tags for b in topic}
        units.append(u)
        for x in u:
            cnt[x] = cnt.get(x, 0) + 1
    w = {u: (2.0 if u.startswith("ent:") else min(1.0, 3.0 / c ** 0.5)) for u, c in cnt.items()}
    total = sum(w.values())
    peripheral = (df["relevance"] == "peripheral").tolist()

    sel = {json.loads(l)["pmid"] for l in open(ROOT / "annotations/silver/selection_v1.jsonl") if l.strip()}
    covered = set()
    for i, p in enumerate(df["pmid"]):
        if p in sel:
            covered |= units[i]
    start = sum(w[u] for u in covered) / total
    heap = [(-sum(w[u] for u in units[i] - covered), i) for i in range(len(df))
            if df["pmid"][i] not in sel and not peripheral[i]]
    heapq.heapify(heap)
    order, curve = [], []
    cov_w = start * total
    while heap:
        g, i = heapq.heappop(heap)
        real = sum(w[u] for u in units[i] - covered)
        if heap and real < -heap[0][0] - 1e-12:  # 增益变小了，放回去重新排
            heapq.heappush(heap, (-real, i))
            continue
        if real <= 1e-12:
            break  # 剩下的论文不再带来新覆盖
        covered |= units[i]
        cov_w += real
        order.append((i, real))
        curve.append(cov_w / total)
    lines = ["# 银标准覆盖率曲线", "",
             f"- 候选（有摘要、非 peripheral）{len(df)} 篇；覆盖单元 {len(w)} 个（框架实体 {sum(1 for u in w if u.startswith('ent:'))} 个）。",
             f"- 已有银标准 {len(sel)} 篇的加权覆盖率：{start:.1%}。",
             f"- 继续贪心直到不再有新增覆盖：再需要 {len(order)} 篇，覆盖率达到 {curve[-1] if curve else start:.1%}。", "",
             "| 目标覆盖率 | 银标准总篇数（含已有 400） | 需要新增 |", "|---|---|---|"]
    for target in (0.85, 0.90, 0.95, 0.99, 1.0):
        k = next((j + 1 for j, c in enumerate(curve) if c >= target - 1e-9), None)
        lines.append(f"| {target:.0%} | {len(sel) + k if k else '—'} | {k if k else '达不到'} |")
    lines += ["", "说明：覆盖单元只来自摘要文本和 tracker 弱标签，所以这里的\"100%\"是\"摘要层面能看到的知识结构\"全部覆盖。"]
    (ROOT / "reports" / "coverage_curve.md").write_text("\n".join(lines) + "\n")
    with open(ROOT / "annotations/silver/expansion_order_v1.jsonl", "w") as f:
        for rank, (i, g) in enumerate(order):
            f.write(json.dumps({"pmid": df["pmid"][i], "rank": rank, "gain": round(g, 4),
                                "cum_coverage": round(curve[rank], 4), "category_tracker": df["category"][i]},
                               ensure_ascii=False) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
