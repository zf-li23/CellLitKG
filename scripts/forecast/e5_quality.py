"""实验 E5「质量传导」：抽取质量（输入图谱的精度/召回）如何传导到前沿预测效果。

做法
  1. 噪声注入：从 DeepSeek 来源的论文-实体边（按 work 聚合后的"论文 → 实体"集合）出发，只对 ≤T 年的论文加噪：
     (a) drop：每条边以概率 drop 删除（模拟召回下降）；
     (b) swap：每条边以概率 swap 换成同类型的另一个实体（按 ≤T 年度数分布抽，模拟精度下降；被换掉的边同时损失召回）；
     (c) 实测噪声：按 reports/compare_E3_full_none.json 中各实体类型的实测 P/R，
         每条边以 1-R 删除，再按每条保留边平均 (1-P)/P 个的速率插入同类型的假实体（按度数抽），
         使加噪图相对原图的精度≈P、召回≈R。相当于在现有图谱上"再叠加一层与实测同量级的抽取误差"。
  2. 关键设计：**标签和候选集始终来自未加噪的原图**。
     - 候选 = 原图截至 T 年已出现（≥ --min-node-deg 篇）的实体组成、且原图截至 T 年未共现过的组合；
     - 正例 = 原图 T+1 年首次共现；训练用的 T-1 → T 切分同样用原图定义候选和标签；
     - 负例采样只依赖原图和随机种子，所以同一种子下所有噪声设置面对完全相同的候选和标签；
     - 只有特征（度数、共现、TF-IDF 等，全部来自截至 T 年的图）用加噪后的图计算。
     因此指标差异只反映"输入质量 → 预测效果"的传导，而不是评测目标本身变了。
  3. 来源对比：tracker / deepseek / tracker+deepseek 合并三种图分别算特征，在同一组标签（DeepSeek 原图）上比较。
     tracker 的实体词表和 DeepSeek 只部分重合（背景类型是 Topic 而不是 Tissue/Disease），
     不在该图里的实体特征按 0 处理——这正是"换一种输入图"的真实代价。

模型和指标沿用 forecast.py：启发式（PA、CN、AA、TF-IDF）+ 逻辑回归（无类型 / 带类型），AUROC、AP、R@K；
多个随机种子（噪声和负例采样都随种子变）取均值 ± 标准差。

用法（小网格冒烟）：
  python scripts/forecast/e5_quality.py --seeds 1 --drop 0 0.4 --swap 0 --measured --no-sources --name E5_smoke
完整网格：
  python scripts/forecast/e5_quality.py --name E5_quality
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import resource
import sys
import time
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forecast as F  # noqa: E402

ROOT = F.ROOT
DS_SOURCE = "deepseek-flash|extract-v1-effort-none"
MAIN_MODEL = "逻辑回归·带类型"


# ---------------------------------------------------------------- 快照
class CleanSnap(F.Snapshot):
    """只用于定义候选和标签的原图快照：不建 TF-IDF，不算特征。"""

    def __init__(self, papers, T):
        P = papers[papers.year <= T]
        self.T = T
        self.deg = collections.Counter()
        self.seen = {"pair": set(), "triple": set()}
        for r in P.itertuples():
            self.deg.update(r.nodes)
            if r.cat != "Review":
                for m in ("pair", "triple"):
                    self.seen[m].update(F.combos(r.nodes, m))
        self.nodes = sorted(self.deg)

    def feats(self, c):
        return {}


class SafeSnap(F.Snapshot):
    """特征快照：候选里的实体可能不在这张（加噪的 / 其他来源的）图里，缺失实体按度数 0 处理。"""

    def pair_feats(self, a, b):
        if a in self.tfidf and b in self.tfidf:
            return super().pair_feats(a, b)
        da, db = self.deg.get(a, 0), self.deg.get(b, 0)
        na, nb = set(self.nbr.get(a, ())), set(self.nbr.get(b, ()))
        cn = na & nb
        aa = sum(1 / math.log(1 + self.deg[z]) for z in cn)
        f = {"deg_min": math.log1p(min(da, db)), "deg_max": math.log1p(max(da, db)),
             "pa": math.log1p(da * db), "cn": math.log1p(len(cn)), "aa": aa,
             "jac": len(cn) / max(1, len(na | nb))}
        typed = {}
        for t in F.TYPE_ORDER:
            ct = [z for z in cn if F.ntype(z) == t]
            typed[f"cn_{t}"] = math.log1p(len(ct))
            typed[f"aa_{t}"] = sum(1 / math.log(1 + self.deg[z]) for z in ct)
        gr = [self.recent[x] / self.deg[x] if self.deg.get(x, 0) else 0.0 for x in (a, b)]
        ages = [self.T - self.first[x] if x in self.first else 0 for x in (a, b)]
        typed["growth_min"] = min(gr)
        typed["age_max"] = max(ages)
        typed["age_min"] = min(ages)
        typed["tfidf"] = 0.0
        return f, typed


# ---------------------------------------------------------------- 噪声
class Noiser:
    """对 ≤T 年论文的实体集合加噪。度数分布取自原图 ≤T 年。"""

    def __init__(self, papers, T, rng):
        self.T, self.rng = T, rng
        deg = collections.Counter(n for ns in papers[papers.year <= T].nodes for n in ns)
        self.pool = {}
        by = collections.defaultdict(list)
        for n, d in deg.items():
            by[F.ntype(n)].append((n, d))
        for t, lst in by.items():
            names = np.array([n for n, _ in lst], dtype=object)
            w = np.array([d for _, d in lst], float)
            self.pool[t] = (names, np.cumsum(w) / w.sum())  # 累积分布，抽样用 searchsorted

    def sample(self, t, exclude, tries=5):
        names, cdf = self.pool[t]
        if len(names) <= 1:
            return None
        for _ in range(tries):
            n = names[min(int(np.searchsorted(cdf, self.rng.random(), side="right")), len(names) - 1)]
            if n not in exclude:
                return n
        return None

    def apply(self, papers, drop=0.0, swap=0.0, pr=None):
        """pr = {类型: (P, R)} 时按实测噪声注入；否则按 drop / swap。返回新的 papers（> T 年不动）。"""
        rng = self.rng
        out = []
        for yr, ns in zip(papers.year, papers.nodes):
            if yr > self.T:
                out.append(ns)
                continue
            cur = set(ns)
            new = set()
            for n in ns:
                t = F.ntype(n)
                if pr is not None:
                    P, R = pr.get(t, (1.0, 1.0))
                    if rng.random() < R:
                        new.add(n)
                    for _ in range(rng.poisson((1 - P) / P) if P < 1 else 0):
                        m = self.sample(t, cur | new)
                        if m is not None:
                            new.add(m)
                    continue
                u = rng.random()
                if u < drop:
                    continue
                if u < drop + swap * (1 - drop):  # 未被删的边中以概率 swap 替换
                    m = self.sample(t, cur | new)
                    if m is not None:
                        new.add(m)
                    continue
                new.add(n)
            out.append(sorted(new))
        P2 = papers.copy()
        P2["nodes"] = out
        return P2


def edge_pr(clean, noisy, T):
    """加噪图相对原图（≤T 年）的边级精度/召回和边数比。"""
    c = clean[clean.year <= T].set_index("pmid").nodes
    n = noisy[noisy.year <= T].set_index("pmid").nodes.reindex(c.index)
    tp = fp = fn = 0
    for a, b in zip(c, n):
        a, b = set(a), set(b if isinstance(b, list) else [])
        tp += len(a & b)
        fp += len(b - a)
        fn += len(a - b)
    return tp / max(1, tp + fp), tp / max(1, tp + fn), (tp + fp) / max(1, tp + fn)


def measured_pr(group):
    d = json.loads((ROOT / "reports" / "compare_E3_full_none.json").read_text())
    return {r["类型"]: (float(r["P"]), float(r["R"])) for r in d[group]["table"]
            if r["层"] == "实体" and r["类型"] != "ALL"}


# ---------------------------------------------------------------- 评测
def score_all(Xtr, ytr, Xte, mode):
    untyped = [c for c in Xte.columns if not c.startswith("t_") and c != "pa3"] + (["pa3"] if mode == "triple" else [])
    scorers = {
        "流行度（优先连接）": Xte["pa"] if mode == "pair" else Xte["pa3"],
        "共同邻居": Xte["cn"] if mode == "pair" else Xte["cn_min"],
        "Adamic-Adar": Xte["aa"] if mode == "pair" else Xte["aa_min"],
        "TF-IDF 文本相似度": Xte["t_tfidf"] if mode == "pair" else Xte["t_tfidf_mean"],
    }
    for nm, cols in (("逻辑回归·无类型共现", untyped), ("逻辑回归·带类型", list(Xte.columns))):
        if ytr.sum() == 0:
            continue
        m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=0.5, class_weight="balanced"))
        m.fit(Xtr[cols].values, ytr)
        scorers[nm] = m.predict_proba(Xte[cols].values)[:, 1]
    return scorers


def peak_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def run_setting(papers_feat, texts, targets, args):
    """papers_feat：用来算特征的图（可能加噪 / 换来源）；targets：原图定义的 {(mode, T): (训练, 测试)} 候选和标签。"""
    snaps = {T: SafeSnap(papers_feat, T, texts) for T in sorted({t for s in args.splits for t in (s - 1, s)})}
    rows = []
    for (mode, T), ((ctr, ytr), (cte, yte)) in targets.items():
        ks = [50, 100, 500] if mode == "pair" else [100, 500, 2000]
        Xtr = pd.DataFrame([snaps[T - 1].feats(c) for c in ctr])
        Xte = pd.DataFrame([snaps[T].feats(c) for c in cte])
        for nm, s in score_all(Xtr, ytr, Xte, mode).items():
            rows.append({"mode": mode, "T": T, "model": nm, "n_cands": len(cte), "n_pos": int(yte.sum()),
                         **F.metrics(yte, np.asarray(s, dtype=float), ks)})
    return rows


def build_targets(clean, seed, args):
    """原图上的候选和标签（同一种子下所有设置共用）。"""
    rng = np.random.default_rng(1000 + seed)
    out = {}
    csnaps = {T: CleanSnap(clean, T) for T in sorted({t for s in args.splits for t in (s - 1, s)})}
    for mode in args.mode:
        for T in args.splits:
            tr = F.build_xy(csnaps[T - 1], clean, mode, args.min_support, args.max_cands, rng, args.min_node_deg, args.neg_sampling)
            te = F.build_xy(csnaps[T], clean, mode, args.min_support, args.max_cands, rng, args.min_node_deg, args.neg_sampling)
            out[(mode, T)] = ((tr[0], tr[2]), (te[0], te[2]))
    return out


def merge_sources(a, b):
    m = a.merge(b, on="pmid", how="outer", suffixes=("_a", "_b"))
    m["year"] = m[["year_a", "year_b"]].min(axis=1).astype(int)
    m["cat"] = m["cat_b"].fillna(m["cat_a"])  # 论文类型以 DeepSeek 为准（与标签一致）
    m["nodes"] = [sorted(set(x if isinstance(x, list) else []) | set(y if isinstance(y, list) else []))
                  for x, y in zip(m.nodes_a, m.nodes_b)]
    return m[["pmid", "year", "cat", "nodes"]]


# ---------------------------------------------------------------- 报告
def rk_cols(g):
    return sorted([c for c in g.columns if c.startswith("R@") and g[c].notna().any()], key=lambda c: int(c[2:]))


def fmt(g, col):
    v = g[col].dropna()
    if not len(v):
        return "–"
    return f"{v.mean():.3f}" if len(v) == 1 else f"{v.mean():.3f}±{v.std(ddof=1):.3f}"


def write_report(R, S, args, path):
    lines = [f"# E5 质量传导：{args.name}", "",
             f"- 图谱 `{args.kg}`；噪声基于 DeepSeek 来源 `{args.ds_source}`；实体最小出现篇数 {args.min_node_deg}；"
             f"最小支持度 {args.min_support}；候选上限 {args.max_cands}（超出时正例全留、负例抽样，抽法 {args.neg_sampling}）；切分 T={args.splits}；种子 {args.seeds} 个（均值±标准差）。",
             "- **标签和候选集始终来自未加噪的 DeepSeek 原图**（训练切分 T-1→T 和测试切分 T→T+1 都是），"
             "同一种子下所有设置共用同一批候选和标签（负例采样只依赖原图和种子）；"
             "噪声只加在 ≤T 年的建图数据上，只影响特征。因此各行差异衡量的是\"输入质量 → 预测效果\"的传导。",
             "- drop = 每条论文-实体边被删除的概率（召回↓）；swap = 未删的边被换成同类型其他实体的概率（按度数抽，精度↓）；"
             "measured_* = 按 compare_E3_full_none 各实体类型实测 P/R 再叠加一层噪声（all = 684 篇全体，random = 50 篇随机组）。",
             "- 边级 P/R：加噪图相对原图（≤T 年）的实际精度/召回；边数比 = 加噪后边数 / 原边数。",
             "- 表中主模型为逻辑回归·带类型（训练特征同样来自加噪图，训练标签来自原图）；AA = Adamic-Adar 启发式（不训练）。", ""]
    if args.seeds < 3 or len(args.drop) < 4 or len(args.swap) < 3:
        lines += [f"> 本次只跑了小网格（种子 {args.seeds}，drop={args.drop}，swap={args.swap}，实测档={args.measured}）。"
                  "完整网格（3 种子 × drop{0,0.2,0.4,0.6} × swap{0,0.2,0.4} + 实测 all/random + 来源对比）"
                  "单进程约 2.5 小时、峰值约 1 GB，命令：", "",
                  "```bash", "(ulimit -v 9000000; python -u -W ignore scripts/forecast/e5_quality.py --name E5_quality) > logs/E5_quality.log 2>&1", "```", ""]
    if len(S):
        st = S.groupby("setting", sort=False)[["edge_P", "edge_R", "edge_ratio"]].mean().round(3)
    for (mode, T), g in R[R.group == "noise"].groupby(["mode", "T"]):
        kcol = rk_cols(g)
        lines += [f"## 噪声注入 · {mode}：截至 {T} 年 → 预测 {T + 1} 年"
                  f"（候选 {int(g.n_cands.iloc[0])}，正例 {int(g.n_pos.iloc[0])}，基线正例率 {g.base_rate.iloc[0]:.3f}）", ""]
        tab = []
        for st_name, h in g.groupby("setting", sort=False):
            m = h[h.model == MAIN_MODEL]
            aa = h[h.model == "Adamic-Adar"]
            row = {"设置": st_name}
            if len(S) and st_name in st.index:
                row.update({"边级P": st.loc[st_name, "edge_P"], "边级R": st.loc[st_name, "edge_R"],
                            "边数比": st.loc[st_name, "edge_ratio"]})
            row.update({"AUROC（LR带类型）": fmt(m, "AUROC"), "AP（LR带类型）": fmt(m, "AP")})
            row.update({f"{k}（LR带类型）": fmt(m, k) for k in kcol})
            row["AUROC（AA）"] = fmt(aa, "AUROC")
            tab.append(row)
        lines += [pd.DataFrame(tab).to_markdown(index=False), ""]
    src = R[R.group == "source"]
    for (mode, T), g in src.groupby(["mode", "T"]):
        kcol = rk_cols(g)
        lines += [f"## 来源对比 · {mode}：截至 {T} 年 → 预测 {T + 1} 年（同一组标签：DeepSeek 原图首次出现）", ""]
        tab = []
        for st_name, h in g.groupby("setting", sort=False):
            for model in ("逻辑回归·带类型", "逻辑回归·无类型共现", "Adamic-Adar", "流行度（优先连接）"):
                m = h[h.model == model]
                if len(m):
                    tab.append({"特征来源": st_name, "模型": model, "AUROC": fmt(m, "AUROC"), "AP": fmt(m, "AP"),
                                **{k: fmt(m, k) for k in kcol}})
        lines += [pd.DataFrame(tab).to_markdown(index=False), ""]
    lines += ["## 结论", "", conclusion(R), ""]
    path.with_suffix(".md").write_text("\n".join(lines) + "\n")


def conclusion(R):
    g = R[(R.group == "noise") & (R.model == MAIN_MODEL)]
    if g.empty:
        return "（无噪声注入结果）"
    parts = []
    for (mode, T), h in g.groupby(["mode", "T"]):
        a = h.groupby("setting", sort=False).AUROC.mean()
        base = a.get("drop=0,swap=0", np.nan)
        worst = a.idxmin()
        s = f"{mode}/T={T}：原图 AUROC {base:.3f}，最差设置 {worst} 为 {a[worst]:.3f}（Δ{a[worst] - base:+.3f}）"
        for k in [x for x in a.index if x.startswith("measured") and x != worst]:
            s += f"，{k} 为 {a[k]:.3f}（Δ{a[k] - base:+.3f}）"
        parts.append(s)
    src = R[(R.group == "source") & (R.model == MAIN_MODEL)]
    for (mode, T), h in src.groupby(["mode", "T"]):
        a = h.groupby("setting", sort=False).AUROC.mean()
        parts.append(f"来源对比 {mode}/T={T}：" + "，".join(f"{k} {v:.3f}" for k, v in a.items()))
    return "；".join(parts) + "。"


# ---------------------------------------------------------------- 主流程
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kg", default="kg_spatial_v1")
    ap.add_argument("--ds-source", default=DS_SOURCE)
    ap.add_argument("--tracker-source", default="tracker")
    ap.add_argument("--name", default="E5_quality")
    ap.add_argument("--splits", nargs="+", type=int, default=[2025])
    ap.add_argument("--mode", nargs="+", default=["triple", "pair"])
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--drop", nargs="+", type=float, default=[0, 0.2, 0.4, 0.6])
    ap.add_argument("--swap", nargs="+", type=float, default=[0, 0.2, 0.4])
    ap.add_argument("--measured", nargs="*", default=["all", "random"],
                    help="实测噪声档用 compare_E3_full_none 的哪些分组；给空列表则不跑")
    ap.add_argument("--no-sources", action="store_true", help="不跑来源对比")
    ap.add_argument("--min-support", type=int, default=1)
    ap.add_argument("--max-cands", type=int, default=60000)
    ap.add_argument("--min-node-deg", type=int, default=5)
    ap.add_argument("--neg-sampling", choices=["degree", "uniform"], default="degree",
                    help="候选空间过大时负例的抽法（同 forecast.py；默认按实体度数加权）")
    ap.add_argument("--corpus", default=str(F.CORPUS))
    ap.add_argument("--report-only", action="store_true", help="不重跑，只用已有的 reports/<name>.csv 重写报告")
    args = ap.parse_args()
    out = ROOT / "reports" / args.name
    if args.report_only:
        st = out.parent / f"{args.name}_edge_stats.csv"
        write_report(pd.read_csv(out.with_suffix(".csv")), pd.read_csv(st) if st.exists() else pd.DataFrame(), args, out)
        print(out.with_suffix(".md").read_text())
        return

    t0 = time.time()
    clean = F.load(args.kg, [args.ds_source], args.corpus)
    tracker = None if args.no_sources else F.load(args.kg, [args.tracker_source], args.corpus)
    corpus = pd.read_parquet(args.corpus, columns=["pmid", "title", "abstract"])
    texts = dict(zip(corpus.pmid, corpus.title.fillna("") + " " + corpus.abstract.fillna("")))
    del corpus
    print(f"DeepSeek 论文 {len(clean)} 篇；载入 {time.time() - t0:.0f}s，峰值 {peak_mb():.0f} MB", flush=True)

    Tmax = max(args.splits)
    settings = [(f"drop={d:g},swap={s:g}", "noise", {"drop": d, "swap": s}) for d in args.drop for s in args.swap]
    settings += [(f"measured_{g}", "noise", {"pr": measured_pr(g)}) for g in args.measured]
    if not args.no_sources:
        settings += [("tracker", "source", None), ("deepseek", "source", None), ("tracker+deepseek", "source", None)]

    out.parent.mkdir(parents=True, exist_ok=True)
    rows, stats = [], []
    for seed in range(args.seeds):
        targets = build_targets(clean, seed, args)
        print(f"[seed {seed}] 候选/标签：" + "；".join(f"{m} T={T} 训练 {len(a[0])}/{int(a[1].sum())} 测试 {len(b[0])}/{int(b[1].sum())}"
                                                for (m, T), (a, b) in targets.items()), flush=True)
        clean_rows = None
        for name, group, spec in settings:
            t1 = time.time()
            rng = np.random.default_rng(seed * 7919 + zlib.crc32(name.encode()) % 7919)
            if group == "noise":
                if spec.get("pr") is None and spec["drop"] == 0 and spec["swap"] == 0:
                    feat = clean
                else:
                    feat = Noiser(clean, Tmax, rng).apply(clean, **spec)
                p, r, ratio = edge_pr(clean, feat, Tmax)
                stats.append({"seed": seed, "setting": name, "edge_P": p, "edge_R": r, "edge_ratio": ratio})
            else:
                feat = {"tracker": tracker, "deepseek": clean,
                        "tracker+deepseek": merge_sources(tracker, clean) if tracker is not None else None}[name]
            if group == "source" and name == "deepseek" and clean_rows is not None:
                res = [dict(r) for r in clean_rows]  # 与 drop=0,swap=0 完全相同的计算，直接复用
            else:
                res = run_setting(feat, texts, targets, args)
            if group == "noise" and feat is clean:
                clean_rows = res
            for r in res:
                r.update({"seed": seed, "setting": name, "group": group})
            rows += res
            main_auc = {(r["mode"]): round(r["AUROC"], 3) for r in res if r["model"] == MAIN_MODEL}
            print(f"[seed {seed}] {name}: {time.time() - t1:.0f}s，LR带类型 AUROC {main_auc}，"
                  f"峰值 {peak_mb():.0f} MB，累计 {(time.time() - t0) / 60:.1f} min", flush=True)
            del feat
            pd.DataFrame(rows).to_csv(out.with_suffix(".csv"), index=False)  # 边跑边存
    R, S = pd.DataFrame(rows), pd.DataFrame(stats)
    R.to_csv(out.with_suffix(".csv"), index=False)
    if len(S):
        S.to_csv(out.parent / f"{args.name}_edge_stats.csv", index=False)
    write_report(R, S, args, out)
    print((out.with_suffix(".md")).read_text())
    print(f"总耗时 {(time.time() - t0) / 60:.1f} min，峰值 {peak_mb():.0f} MB")


if __name__ == "__main__":
    main()
