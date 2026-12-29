"""E6 规模化报告：抽取成本/吞吐/错误率 + 图谱实体增长 + 别名冲突 + 扩展领域成本估算。

可以对任意抽取文件和任意图谱运行：
  成本与吞吐  从 logs/llm_usage.jsonl 取 item_id = "<level>:<pmid>" 且 prompt_version 与抽取记录一致的调用
             （缓存命中不记账，所以按"有记账的篇"算每篇成本；同一篇多次调用都计入）。
             吞吐按 ts 计算：相邻两次调用间隔超过 --gap 分钟视为中断，只累计有效运行时间。
  错误率     <extract>.errors.jsonl 的篇数 / 抽取篇数，并按错误类型归类；另报 in_scope 分布、无关系篇占比。
  实体增长   图谱 paper_entity（可用 --source 过滤来源）按发表年份顺序累加论文，记录各类型不同 ent_key 的数量，
             并拟合 Heaps 定律 V = K·N^β（β 越接近 1，说明新论文不断带来新实体，归一化压力越大）。
  别名冲突   (a) 同一 (类型, ent_key) 对应多个表述（ent / 原始 mention 只差大小写、标点）；
             (b) 同类型、ent_key 不同但 rapidfuzz 相似度 ≥ --fuzzy-threshold 的候选对（每类型只比较出现最多的
                 --fuzzy-top 个 key，避免平方级开销），只差数字的对单独标出（多为版本号，不一定是冲突）。
  成本估算   用实测每篇成本（另给按摘要长度校正的值）乘以扩展语料在不同 --since 下的篇数。

用法：
  python scripts/eval/scaling_report.py --extract annotations/deepseek_abstract/spatial_all_extract-v1-none.jsonl \
      --kg kg_spatial_v1 --source "deepseek-flash|extract-v1-effort-none" --name E6_scaling_spatial \
      --estimate-corpus data/corpus/expansion_corpus.parquet
输出：reports/<name>.md、reports/<name>.json、reports/figures/<name>_growth.png（matplotlib 可用时）
"""
from __future__ import annotations

import argparse
import collections
import json
import re
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
USAGE_LOG = ROOT / "logs" / "llm_usage.jsonl"
PRICE_IN_CACHED, PRICE_IN, PRICE_OUT = 0.02, 1.0, 4.0  # 元 / 百万 token（与 scripts/common/llm.py 一致）


def key(s) -> str:
    return re.sub(r"[^a-z0-9]", "", str(s or "").lower())


def err_kind(e: str) -> str:
    e = str(e)
    for pat, k in ((r"mention not in text", "mention 不在原文"), (r"evidence not an exact substring", "evidence 不是原文子串"),
                   (r"duplicate relation", "重复关系"), (r"bad subtype", "非法 subtype"), (r"length|stop", "输出截断"),
                   (r"json|parse", "JSON 解析失败"), (r"unknown|not allowed|invalid|bad ", "非法字段/取值"),
                   (r"missing", "缺字段")):
        if re.search(pat, e, re.I):
            return k
    return "其他"


# ---------------- 抽取文件 ----------------
def load_extract(path: Path):
    recs = [json.loads(l) for l in open(path) if l.strip()]
    recs = [r for r in recs if r.get("record_type") == "paper"]
    errp = path.with_suffix("").with_suffix(".errors.jsonl") if path.suffix == ".jsonl" else None
    errp = Path(str(path)[:-len(".jsonl")] + ".errors.jsonl")
    errs = [json.loads(l) for l in open(errp) if l.strip()] if errp.exists() else []
    return recs, errs


def extract_stats(recs, errs):
    n = len(recs)
    pvs = collections.Counter((r.get("annotator") or {}).get("prompt_version") for r in recs)
    levels = collections.Counter(r.get("evidence_level") for r in recs)
    err_pmids = {str(e["pmid"]) for e in errs}
    kinds = collections.Counter()
    for e in errs:
        for k in {err_kind(x) for x in e.get("errors", [])}:
            kinds[k] += 1
    n_rel = [len(r.get("relations") or []) for r in recs]
    n_ent = [len(r.get("entities") or []) for r in recs]
    return {
        "n_records": n, "prompt_versions": dict(pvs), "evidence_levels": dict(levels),
        "n_error_papers": len(err_pmids), "error_rate": len(err_pmids) / n if n else None,
        "error_kinds": dict(kinds.most_common()),
        "in_scope": dict(collections.Counter(r.get("in_scope") for r in recs)),
        "category": dict(collections.Counter(r.get("category") for r in recs)),
        "empty_relation_rate": float(np.mean([x == 0 for x in n_rel])) if n else None,
        "mean_entities": float(np.mean(n_ent)) if n else None, "mean_relations": float(np.mean(n_rel)) if n else None,
    }


# ---------------- 成本与吞吐 ----------------
def usage_stats(pmids: set[str], prompt_versions: set[str], level: str, gap_min: float):
    rows = []
    with open(USAGE_LOG) as f:
        for l in f:
            try:
                r = json.loads(l)
            except json.JSONDecodeError:
                continue
            if r.get("prompt_version") not in prompt_versions:
                continue
            it = str(r.get("item_id", ""))
            lv, _, pm = it.partition(":")
            if lv != level or pm not in pmids:
                continue
            u = r.get("usage") or {}
            hit = u.get("prompt_cache_hit_tokens", 0)
            miss = u.get("prompt_cache_miss_tokens", u.get("prompt_tokens", 0) - hit)
            out_t = u.get("completion_tokens", 0)
            cost = r.get("cost_cny")  # 早期记录没有 cost_cny（只有口径不同的 cost_usd），按夜间价重算
            if cost is None:
                cost = (hit * PRICE_IN_CACHED + miss * PRICE_IN + out_t * PRICE_OUT) / 1e6
            rows.append({"pmid": pm, "cost": cost, "hit": hit, "miss": miss,
                         "out": u.get("completion_tokens", 0),
                         "reason": (u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0),
                         "seconds": r.get("seconds"), "ts": r.get("ts")})
    if not rows:
        return None
    U = pd.DataFrame(rows)
    U["ts"] = pd.to_datetime(U["ts"], errors="coerce")
    U = U.sort_values("ts")
    d = U["ts"].diff().dt.total_seconds().fillna(0)
    active = float(d[d <= gap_min * 60].sum())
    n_items = U["pmid"].nunique()
    off = (U["hit"] * PRICE_IN_CACHED + U["miss"] * PRICE_IN + U["out"] * PRICE_OUT) / 1e6
    return {
        "n_calls": len(U), "n_items_billed": int(n_items), "calls_per_item": len(U) / n_items,
        "total_cost_cny": float(U["cost"].sum()), "total_cost_offpeak_cny": float(off.sum()),
        "cost_per_item_cny": float(U["cost"].sum() / n_items), "cost_per_item_offpeak_cny": float(off.sum() / n_items),
        "cost_parts_per_item_cny": {"cache_hit": float((U["hit"] * PRICE_IN_CACHED).sum() / 1e6 / n_items),
                                    "cache_miss": float((U["miss"] * PRICE_IN).sum() / 1e6 / n_items),
                                    "output": float((U["out"] * PRICE_OUT).sum() / 1e6 / n_items)},
        "tokens_per_item": {"cache_hit": float(U["hit"].sum() / n_items), "cache_miss": float(U["miss"].sum() / n_items),
                            "output": float(U["out"].sum() / n_items), "reasoning": float(U["reason"].sum() / n_items)},
        "cache_hit_ratio": float(U["hit"].sum() / max(1, (U["hit"] + U["miss"]).sum())),
        "latency_s": {"median": float(U["seconds"].median()), "p90": float(U["seconds"].quantile(0.9))},
        "first_ts": str(U["ts"].min()), "last_ts": str(U["ts"].max()),
        "active_hours": active / 3600, "items_per_min": n_items / (active / 60) if active > 0 else None,
    }


# ---------------- 图谱：实体增长与别名冲突 ----------------
def load_pe(kg: str | None, sources, recs):
    if kg:
        pe = pd.read_parquet(ROOT / "data" / "kg" / kg / "paper_entity.parquet",
                             columns=["pmid", "ent_type", "ent", "ent_key", "source", "pub_year"])
        if sources:
            pe = pe[pe["source"].isin(sources)]
        return pe
    rows = []  # 没有图谱时直接用抽取记录（不经别名表）
    for r in recs:
        ents = {e["id"]: e for e in r.get("entities", [])}
        for rel in r.get("relations", []):
            t = ents.get(rel.get("tail"))
            if t and rel.get("head") == "P":
                nm = t.get("norm") or t.get("mention")
                rows.append({"pmid": str(r["pmid"]), "ent_type": t["type"], "ent": nm, "ent_key": key(nm),
                             "source": "extract", "pub_year": r.get("pub_year")})
    return pd.DataFrame(rows)


def growth(pe: pd.DataFrame, n_points=25):
    first = pe.groupby("pmid")["pub_year"].min().sort_values(kind="stable")
    order = {p: i for i, p in enumerate(first.index)}
    pe = pe.assign(rank=pe["pmid"].map(order))
    out, fits = [], {}
    total = len(order)
    ckpts = sorted(set(np.unique(np.geomspace(50, total, n_points).astype(int))) | {total})
    for typ, g in [("ALL", pe)] + list(pe.groupby("ent_type")):
        nodes = g["ent_type"] + ":" + g["ent_key"] if typ == "ALL" else g["ent_key"]
        fr = pd.Series(g["rank"].values, index=nodes.values).groupby(level=0).min().sort_values().values
        vs = np.searchsorted(fr, np.array(ckpts) - 1, side="right")
        for c, v in zip(ckpts, vs):
            out.append({"type": typ, "n_papers": int(c), "n_entities": int(v)})
        x, y = np.log(np.array(ckpts, float)), np.log(np.maximum(vs, 1).astype(float))
        m = np.array(ckpts) >= 500
        if m.sum() >= 3:
            beta, logk = np.polyfit(x[m], y[m], 1)
            fits[typ] = {"beta": float(beta), "K": float(np.exp(logk)), "final": int(vs[-1])}
    # 按年份：每年新增论文和新增实体
    yrs = []
    seen = set()
    for y, g in pe.groupby("pub_year"):
        nodes = set(g["ent_type"] + ":" + g["ent_key"])
        new = nodes - seen
        seen |= nodes
        yrs.append({"year": int(y), "papers": int(g["pmid"].nunique()), "entities_seen": len(nodes), "new_entities": len(new),
                    "new_per_paper": len(new) / max(1, g["pmid"].nunique())})
    return pd.DataFrame(out), fits, pd.DataFrame(yrs)


def alias_conflicts(pe: pd.DataFrame, recs, threshold: float, top: int, max_examples=15):
    from rapidfuzz import fuzz, process

    res = {}
    # (a) 同一 key 多个表述：图谱里的 ent（别名表之后）和抽取记录里的原始 mention
    surf = pe.groupby(["ent_type", "ent_key"])["ent"].nunique()
    res["kg_keys"] = int(len(surf))
    res["kg_keys_multi_surface"] = int((surf > 1).sum())
    ex = (pe[pe.set_index(["ent_type", "ent_key"]).index.isin(surf[surf > 1].index)]
          .groupby(["ent_type", "ent_key"])["ent"].agg(lambda s: sorted(set(s))[:5]))
    cnt = pe.groupby(["ent_type", "ent_key"]).size()
    ex = ex.to_frame("forms").assign(n=cnt).sort_values("n", ascending=False).head(max_examples)
    res["kg_multi_surface_examples"] = [{"type": t, "key": k, "forms": r.forms, "n": int(r.n)} for (t, k), r in ex.iterrows()]
    if recs:
        mm = collections.defaultdict(set)
        for r in recs:
            for e in r.get("entities", []):
                m = e.get("mention")
                if m:
                    mm[(e["type"], key(e.get("norm") or m))].add(m.strip())
        res["mention_keys"] = len(mm)
        res["mention_keys_multi_surface"] = sum(len(v) > 1 for v in mm.values())
        res["mention_surface_per_key"] = float(np.mean([len(v) for v in mm.values()])) if mm else None
    # (b) rapidfuzz：同类型、key 不同但相似
    pairs = []
    per_type = {}
    for typ, g in pe.groupby("ent_type"):
        vc = g.groupby("ent_key").size().sort_values(ascending=False)
        keys = [k for k in vc.index if len(k) >= 5][:top]
        if len(keys) < 2:
            continue
        n_pair = n_digit = 0
        for i0 in range(0, len(keys), 1000):  # 分块，控制内存
            M = process.cdist(keys[i0:i0 + 1000], keys, scorer=fuzz.ratio, score_cutoff=threshold, dtype=np.uint8, workers=1)
            ii, jj = np.nonzero(M)
            for i, j in zip(ii + i0, jj):
                if j <= i:
                    continue
                a, b = keys[i], keys[j]
                digit_only = re.sub(r"\d", "", a) == re.sub(r"\d", "", b)
                n_pair += 1
                n_digit += digit_only
                pairs.append({"type": typ, "a": a, "b": b, "score": int(M[i - i0, j]), "n_a": int(vc[a]), "n_b": int(vc[b]),
                              "digit_only": bool(digit_only)})
        per_type[typ] = {"keys_compared": len(keys), "pairs": n_pair, "digit_only_pairs": n_digit}
    res["fuzzy_threshold"] = threshold
    res["fuzzy_per_type"] = per_type
    P = pd.DataFrame(pairs)
    if len(P):
        P["min_n"] = P[["n_a", "n_b"]].min(axis=1)
        P = P.sort_values(["digit_only", "min_n"], ascending=[True, False])
    return res, P


# ---------------- 成本估算 ----------------
def estimate(corpus_path: Path, us: dict, ref_chars: float | None, sinces):
    df = pd.read_parquet(corpus_path, columns=["pmid", "title", "abstract", "pub_year"])
    df["chars"] = df["title"].fillna("").str.len() + df["abstract"].fillna("").str.len()
    parts = us["cost_parts_per_item_cny"]
    rows = []
    for s in sinces:
        d = df if s is None else df[df["pub_year"] >= s]
        n = len(d)
        ratio = float(d["chars"].mean() / ref_chars) if ref_chars and n else 1.0
        per_adj = parts["cache_hit"] + parts["cache_miss"] * ratio + parts["output"]
        rows.append({"since": "全部" if s is None else f"≥{s}", "papers": n,
                     "cost_offpeak_cny": n * us["cost_per_item_offpeak_cny"], "cost_peak_cny": n * us["cost_per_item_offpeak_cny"] * 2,
                     "cost_len_adj_cny": n * per_adj, "abstract_len_ratio": ratio,
                     "hours_at_measured_rate": n / us["items_per_min"] / 60 if us.get("items_per_min") else None})
    return pd.DataFrame(rows)


def fmt(x, d=3):
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else (f"{x:.{d}f}" if isinstance(x, float) else str(x))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--extract", nargs="*", default=[], help="抽取输出 JSONL（可多个，同名 .errors.jsonl 自动读取）")
    ap.add_argument("--kg", default=None, help="图谱名（data/kg/<kg>）；不给则直接用抽取记录统计实体")
    ap.add_argument("--source", nargs="*", default=None, help="只统计图谱中这些来源的边")
    ap.add_argument("--name", required=True)
    ap.add_argument("--corpus", default=str(ROOT / "data" / "corpus" / "spatial_corpus.parquet"),
                    help="抽取所用语料（用于摘要平均长度，做长度校正）")
    ap.add_argument("--estimate-corpus", default=None, help="要估算成本的语料 parquet（如 data/corpus/expansion_corpus.parquet）")
    ap.add_argument("--since", nargs="*", type=int, default=[2018, 2020, 2022, 2023, 2024, 2025, 2026])
    ap.add_argument("--gap", type=float, default=5.0, help="调用间隔超过多少分钟视为中断")
    ap.add_argument("--fuzzy-threshold", type=float, default=92)
    ap.add_argument("--fuzzy-top", type=int, default=4000)
    args = ap.parse_args()

    report = {"name": args.name, "generated": datetime.now().isoformat(timespec="seconds"),
              "extract": args.extract, "kg": args.kg, "source": args.source}
    L = [f"# E6 规模化报告：{args.name}", "", f"- 生成时间 {report['generated']}；抽取文件 {args.extract or '无'}；"
         f"图谱 `{args.kg or '无'}`，来源 {args.source or '全部'}", ""]

    recs, errs = [], []
    for p in args.extract:
        a, b = load_extract(ROOT / p if not Path(p).is_absolute() else Path(p))
        recs += a
        errs += b
    us = None
    if recs:
        es = extract_stats(recs, errs)
        report["extraction"] = es
        L += ["## 1. 抽取质量（自动校验）", "",
              f"- 记录 {es['n_records']} 篇；prompt 版本 {es['prompt_versions']}",
              f"- 校验未通过 {es['n_error_papers']} 篇，错误率 **{es['error_rate']:.2%}**（记录仍保留在输出中，错误详见 .errors.jsonl）",
              f"- 无任何关系的论文占 {es['empty_relation_rate']:.1%}；平均每篇实体 {es['mean_entities']:.2f}、关系 {es['mean_relations']:.2f}",
              f"- in_scope 分布：{es['in_scope']}", "",
              "| 错误类型 | 篇数 | 占全部 |", "|---|---|---|"]
        L += [f"| {k} | {v} | {v / es['n_records']:.2%} |" for k, v in es["error_kinds"].items()]
        L.append("")
        pvs = set(es["prompt_versions"]) - {None}
        level = next(iter(es["evidence_levels"]), "abstract")
        us = usage_stats({str(r["pmid"]) for r in recs}, pvs, level, args.gap)
        report["usage"] = us
        if us:
            tp = us["tokens_per_item"]
            cp = us["cost_parts_per_item_cny"]
            L += ["## 2. 成本与吞吐（logs/llm_usage.jsonl）", "",
                  "| 指标 | 值 |", "|---|---|",
                  f"| 有记账的篇数 / 调用次数 | {us['n_items_billed']} / {us['n_calls']}（每篇 {us['calls_per_item']:.3f} 次） |",
                  f"| 总费用（实际记账，含高峰加价） | ¥{us['total_cost_cny']:.2f} |",
                  f"| 总费用（按夜间价重算） | ¥{us['total_cost_offpeak_cny']:.2f} |",
                  f"| 每篇费用（实际 / 夜间价） | ¥{us['cost_per_item_cny']:.5f} / ¥{us['cost_per_item_offpeak_cny']:.5f} |",
                  f"| 每篇费用构成（缓存命中 / 未命中 / 输出） | ¥{cp['cache_hit']:.5f} / ¥{cp['cache_miss']:.5f} / ¥{cp['output']:.5f} |",
                  f"| 每篇 token（缓存命中 / 未命中 / 输出 / 其中推理） | {tp['cache_hit']:.0f} / {tp['cache_miss']:.0f} / {tp['output']:.0f} / {tp['reasoning']:.0f} |",
                  f"| 输入缓存命中率 | {us['cache_hit_ratio']:.1%} |",
                  f"| 单次延迟（中位 / P90） | {us['latency_s']['median']:.2f}s / {us['latency_s']['p90']:.2f}s |",
                  f"| 运行时段 | {us['first_ts']} → {us['last_ts']} |",
                  f"| 有效运行时间（间隔 >{args.gap:g} 分钟视为中断） | {us['active_hours']:.2f} 小时 |",
                  f"| 吞吐 | {fmt(us['items_per_min'], 1)} 篇/分钟 |", ""]
        else:
            L += ["## 2. 成本与吞吐", "", "- logs/llm_usage.jsonl 中没有匹配的调用记录（可能全部来自缓存）。", ""]

    pe = load_pe(args.kg, args.source, recs)
    if len(pe):
        G, fits, Y = growth(pe)
        report["growth_fit"] = fits
        report["growth"] = G.to_dict("records")
        report["by_year"] = Y.to_dict("records")
        L += ["## 3. 实体数随论文数的增长", "",
              f"- 论文按发表年份排序后累加（共 {pe.pmid.nunique()} 篇有边），不同实体按 (类型, ent_key) 计。",
              "- Heaps 定律拟合 V = K·N^β（只用 N ≥ 500 的点）；β 接近 1 表示实体数近似线性增长、词表不收敛。", "",
              "| 类型 | 最终实体数 | β | K |", "|---|---|---|---|"]
        L += [f"| {t} | {f['final']} | {f['beta']:.3f} | {f['K']:.2f} |" for t, f in sorted(fits.items(), key=lambda x: -x[1]["final"])]
        piv = G[G.type == "ALL"].set_index("n_papers")["n_entities"]
        idx = [i for i in piv.index if i in set(piv.index[::max(1, len(piv) // 8)]) or i == piv.index[-1]]
        L += ["", "| 论文数 | 实体数（全部类型） |", "|---|---|"] + [f"| {i} | {piv[i]} |" for i in idx]
        L += ["", "按年份（每年新增实体 / 新增论文）：", "", Y.round(3).to_markdown(index=False), ""]
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            fig, ax = plt.subplots(1, 2, figsize=(10, 4))
            for t, g in G.groupby("type"):
                ax[0].plot(g.n_papers, g.n_entities, marker="." if t != "ALL" else "o", lw=2.5 if t == "ALL" else 1.2, label=t)
            ax[0].set_xscale("log"); ax[0].set_yscale("log")
            ax[0].set_xlabel("papers (cumulative, by year)"); ax[0].set_ylabel("distinct entities"); ax[0].legend(fontsize=7)
            ax[0].set_title("Entity growth (Heaps)")
            ax[1].bar(Y.year.astype(str), Y.new_per_paper, color="#4C78A8")
            ax[1].set_xlabel("year"); ax[1].set_ylabel("new entities per paper"); ax[1].tick_params(axis="x", rotation=60)
            ax[1].set_title("Novelty per paper")
            fig.tight_layout()
            figp = ROOT / "reports" / "figures" / f"{args.name}_growth.png"
            figp.parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(figp, dpi=150); plt.close(fig)
            L += [f"![growth](figures/{figp.name})", ""]
        except ImportError:
            pass

        ac, P = alias_conflicts(pe, recs, args.fuzzy_threshold, args.fuzzy_top)
        report["alias"] = ac
        L += ["## 4. 别名冲突", "",
              f"- (a) 图谱中 {ac['kg_keys']} 个 (类型, ent_key)，其中 **{ac['kg_keys_multi_surface']}** 个对应多个表述"
              f"（{ac['kg_keys_multi_surface'] / max(1, ac['kg_keys']):.1%}；只差大小写/标点/空格，key 归一已合并）。"]
        if "mention_keys" in ac:
            L.append(f"- 抽取记录原始 mention：{ac['mention_keys']} 个 key，{ac['mention_keys_multi_surface']} 个有多种写法，"
                     f"平均每个 key {ac['mention_surface_per_key']:.2f} 种写法。")
        L += [f"- (b) rapidfuzz 相似度 ≥ {ac['fuzzy_threshold']:g} 但 key 不同的候选对（每类型比较出现最多的 {args.fuzzy_top} 个 key，长度 ≥ 5）：", "",
              "| 类型 | 比较的 key | 候选对 | 其中只差数字 |", "|---|---|---|---|"]
        L += [f"| {t} | {v['keys_compared']} | {v['pairs']} | {v['digit_only_pairs']} |" for t, v in ac["fuzzy_per_type"].items()]
        tot = sum(v["pairs"] for v in ac["fuzzy_per_type"].values())
        report["alias"]["fuzzy_pairs_total"] = tot
        L += ["", f"共 {tot} 对。多表述示例（按出现次数）：", ""]
        L += [f"- {e['type']} `{e['key']}`：{' / '.join(e['forms'])}（{e['n']} 条边）" for e in ac["kg_multi_surface_examples"][:10]]
        if len(P):
            L += ["", "相似但 key 不同的候选对（排除只差数字，按较少一方的出现次数排序，前 25）：", "",
                  P[~P.digit_only].head(25)[["type", "a", "b", "score", "n_a", "n_b"]].to_markdown(index=False), ""]
            pp = ROOT / "reports" / f"{args.name}_alias_candidates.csv"
            P.to_csv(pp, index=False)
            L += [f"全部候选对见 `reports/{pp.name}`（可人工确认后追加到 data/vocab/aliases.tsv）。", ""]

    if args.estimate_corpus and us:
        ref_chars = None
        try:
            c = pd.read_parquet(args.corpus, columns=["pmid", "title", "abstract"])
            c = c[c.pmid.astype(str).isin({str(r["pmid"]) for r in recs})]
            ref_chars = float((c.title.fillna("").str.len() + c.abstract.fillna("").str.len()).mean())
        except Exception:
            pass
        E = estimate(Path(args.estimate_corpus), us, ref_chars, [None] + sorted(args.since))
        report["estimate"] = E.to_dict("records")
        E2 = E.copy()
        for c in ("cost_offpeak_cny", "cost_peak_cny", "cost_len_adj_cny"):
            E2[c] = E2[c].map(lambda x: f"¥{x:.1f}")
        E2["abstract_len_ratio"] = E2["abstract_len_ratio"].map(lambda x: f"{x:.2f}")
        E2["hours_at_measured_rate"] = E2["hours_at_measured_rate"].map(lambda x: fmt(x, 1))
        E2.columns = ["--since", "篇数", "夜间价", "高峰价（×2）", "按摘要长度校正（夜间）", "摘要长度比", "耗时（小时，按实测吞吐）"]
        L += ["## 5. 扩展领域成本估算", "",
              f"- 语料 `{args.estimate_corpus}`；按本报告实测每篇夜间价 ¥{us['cost_per_item_offpeak_cny']:.5f}"
              f"（同一 prompt 版本、同一推理强度）。换 schema v2 / 换推理强度后 prompt 长度和输出长度会变，需用新的小样本重测。",
              "- 长度校正：缓存未命中部分（摘要正文）按扩展语料与本语料的平均标题+摘要长度之比缩放。", "",
              E2.to_markdown(index=False), ""]

    out = ROOT / "reports" / args.name
    out.with_suffix(".md").write_text("\n".join(L) + "\n")
    out.with_suffix(".json").write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str))
    print("\n".join(L))
    print(f"→ {out.with_suffix('.md')}")


if __name__ == "__main__":
    main()
