"""前沿预测（实验 E4 / E5）：截至 T 年建图，预测 T+1 年第一次出现的实体组合。

任务
  候选 = 截至 T 年已经出现过的实体，按类型两两（pair）或三三（triple，Platform × AnalysisTask × Tissue/Disease/Topic）组合，
         且截至 T 年还没有在非综述论文里共同出现过。
  正例 = T+1 年第一次在非综述论文里共同出现（支持度 ≥ --min-support 篇）。
  综述论文不算首次出现（schema v1），但参与特征计算。
特征（全部只用截至 T 年的数据）
  流行度：两端的论文数、优先连接（乘积）；
  无类型共现：共同邻居数、Adamic-Adar、Jaccard（实体共现网络，不区分邻居类型）；
  带类型：按邻居类型分开的共同邻居数和 Adamic-Adar，近两年增长率，实体首次出现距今的年数；
  文本：两端实体的"文档"（提到它的论文标题和摘要）的 TF-IDF 余弦相似度。
模型
  启发式打分（PA、CN、AA、TF-IDF）不需要训练；逻辑回归用前一个切分（T-1 → T）训练，在 T → T+1 上测试，
  分"无类型"和"带类型"两组特征，对应 RQ1 的对比。
指标：AUROC、AP、Recall@K。

用法：python scripts/forecast/forecast.py --kg kg_tracker_poc --source tracker --name poc_tracker
      [--splits 2024 2025] [--min-support 1] [--mode pair triple]
"""
from __future__ import annotations

import argparse
import collections
import itertools
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data" / "corpus" / "spatial_corpus.parquet"
CONTEXT_TYPES = ("Tissue", "Disease", "Topic")
TYPE_ORDER = ["Platform", "Method", "AnalysisTask", "Dataset", "Tissue", "Disease", "Topic"]


def load(kg, sources, corpus_path=CORPUS):
    pe = pd.read_parquet(ROOT / "data" / "kg" / kg / "paper_entity.parquet")
    if sources:
        pe = pe[pe["source"].isin(sources)]
    pe["node"] = pe["ent_type"] + ":" + pe["ent_key"]
    # 按"工作"聚合：预印本和正式版算同一项工作，年份取组内最早的日期（build_corpus.py 的 work_id）
    cols = pd.read_parquet(corpus_path).columns
    if "work_id" in cols:
        corpus = pd.read_parquet(corpus_path, columns=["pmid", "work_id", "work_date"])
        pe = pe.merge(corpus, on="pmid", how="left")
    else:
        pe["work_id"], pe["work_date"] = pe["pmid"], None
    pe["work_id"] = pe["work_id"].fillna(pe["pmid"])
    pe["wyear"] = pd.to_numeric(pe["work_date"].astype(str).str[:4], errors="coerce").fillna(pe["pub_year"])
    pe = pe[pe["wyear"].notna()]
    papers = pe.groupby("work_id").agg(year=("wyear", "min"), cat=("category", "first"),
                                       nodes=("node", lambda s: sorted(set(s)))).reset_index()
    papers = papers.rename(columns={"work_id": "pmid"})
    papers["year"] = papers["year"].astype(int)
    return papers


def ntype(n):
    return n.split(":", 1)[0]


def combos(nodes, mode):
    by = collections.defaultdict(list)
    for n in nodes:
        by[ntype(n)].append(n)
    if mode == "pair":
        types = sorted(by, key=TYPE_ORDER.index)
        for t1, t2 in itertools.combinations(types, 2):
            for a in by[t1]:
                for b in by[t2]:
                    yield (a, b)
    else:  # triple：平台 × 任务 × 背景
        ctx = [n for t in CONTEXT_TYPES for n in by.get(t, [])]
        for a in by.get("Platform", []):
            for b in by.get("AnalysisTask", []):
                for c in ctx:
                    yield (a, b, c)


class Snapshot:
    """截至 T 年（含）的图。"""

    def __init__(self, papers, T, texts):
        P = papers[papers.year <= T]
        self.T = T
        self.deg = collections.Counter()
        self.recent = collections.Counter()
        self.first = {}
        self.nbr = collections.defaultdict(collections.Counter)
        self.seen = {"pair": set(), "triple": set()}
        docs = collections.defaultdict(list)
        for r in P.itertuples():
            for n in r.nodes:
                self.deg[n] += 1
                self.recent[n] += r.year >= T - 1
                self.first[n] = min(self.first.get(n, 9999), r.year)
                docs[n].append(texts.get(r.pmid, ""))
            for a, b in itertools.combinations(r.nodes, 2):
                self.nbr[a][b] += 1
                self.nbr[b][a] += 1
            if r.cat != "Review":
                for m in ("pair", "triple"):
                    self.seen[m].update(combos(r.nodes, m))
        self.nodes = sorted(self.deg)
        # TF-IDF：每个实体一个文档（最多取 200 篇论文的文本）
        vec = TfidfVectorizer(max_features=20000, stop_words="english", sublinear_tf=True, min_df=2)
        mat = vec.fit_transform([" ".join(docs[n][:200]) for n in self.nodes])
        self.tfidf = {n: mat[i] for i, n in enumerate(self.nodes)}

    def candidates(self, mode):
        allc = set(combos(self.nodes, mode))
        return sorted(allc - self.seen[mode])

    def pair_feats(self, a, b):
        da, db = self.deg[a], self.deg[b]
        na, nb = set(self.nbr[a]), set(self.nbr[b])
        cn = na & nb
        aa = sum(1 / math.log(1 + self.deg[z]) for z in cn)
        f = {"deg_min": math.log1p(min(da, db)), "deg_max": math.log1p(max(da, db)),
             "pa": math.log1p(da * db), "cn": math.log1p(len(cn)), "aa": aa,
             "jac": len(cn) / max(1, len(na | nb))}
        typed = {}
        for t in TYPE_ORDER:
            ct = [z for z in cn if ntype(z) == t]
            typed[f"cn_{t}"] = math.log1p(len(ct))
            typed[f"aa_{t}"] = sum(1 / math.log(1 + self.deg[z]) for z in ct)
        typed["growth_min"] = min(self.recent[a] / da, self.recent[b] / db)
        typed["age_max"] = self.T - min(self.first[a], self.first[b])
        typed["age_min"] = self.T - max(self.first[a], self.first[b])
        typed["tfidf"] = float((self.tfidf[a] @ self.tfidf[b].T).toarray()[0, 0])
        return f, typed

    def feats(self, c):
        if len(c) == 2:
            f, t = self.pair_feats(*c)
            return {**f, **{f"t_{k}": v for k, v in t.items()}}
        parts = [self.pair_feats(x, y) for x, y in itertools.combinations(c, 2)]
        out = {}
        for k in parts[0][0]:
            out[f"{k}_min"] = min(p[0][k] for p in parts)
            out[f"{k}_mean"] = sum(p[0][k] for p in parts) / 3
        for k in parts[0][1]:
            out[f"t_{k}_min"] = min(p[1][k] for p in parts)
            out[f"t_{k}_mean"] = sum(p[1][k] for p in parts) / 3
        out["pa3"] = sum(math.log1p(self.deg[x]) for x in c)
        return out


def labels(papers, T, mode, cands, min_support):
    nxt = papers[(papers.year == T + 1) & (papers.cat != "Review")]
    cnt = collections.Counter()
    for r in nxt.itertuples():
        cnt.update(set(combos(r.nodes, mode)))
    cs = set(cands)
    return np.array([cnt[c] >= min_support for c in cands]), sum(1 for c, v in cnt.items() if c not in cs and v >= min_support)


def metrics(y, s, ks):
    out = {"AUROC": roc_auc_score(y, s) if 0 < y.sum() < len(y) else float("nan"),
           "AP": average_precision_score(y, s) if y.sum() else float("nan"), "base_rate": float(y.mean())}
    order = np.argsort(-s)
    for k in ks:
        out[f"R@{k}"] = float(y[order[:k]].sum() / max(1, y.sum()))
        out[f"P@{k}"] = float(y[order[:k]].mean())
    return out


def build_xy(snap, papers, mode, min_support, max_cands, rng):
    cands = snap.candidates(mode)
    if max_cands and len(cands) > max_cands:  # 三元组候选太多时随机下采样负例，但保留全部正例
        y_all, _ = labels(papers, snap.T, mode, cands, min_support)
        pos = [c for c, y in zip(cands, y_all) if y]
        neg = [c for c, y in zip(cands, y_all) if not y]
        neg = [neg[i] for i in rng.choice(len(neg), max_cands - len(pos), replace=False)]
        cands = sorted(pos + neg)
    y, n_unseen = labels(papers, snap.T, mode, cands, min_support)
    X = pd.DataFrame([snap.feats(c) for c in cands])
    return cands, X, y, n_unseen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kg", required=True)
    ap.add_argument("--source", nargs="*", default=None, help="只用这些来源的边（默认全部）")
    ap.add_argument("--name", required=True)
    ap.add_argument("--splits", nargs="+", type=int, default=[2024, 2025], help="T 的取值（预测 T+1）")
    ap.add_argument("--mode", nargs="+", default=["pair", "triple"])
    ap.add_argument("--min-support", type=int, default=1)
    ap.add_argument("--max-cands", type=int, default=60000)
    ap.add_argument("--corpus", default=str(CORPUS))
    args = ap.parse_args()
    rng = np.random.default_rng(0)
    papers = load(args.kg, args.source, args.corpus)
    corpus = pd.read_parquet(args.corpus, columns=["pmid", "title", "abstract"])
    texts = dict(zip(corpus.pmid, corpus.title.fillna("") + " " + corpus.abstract.fillna("")))
    print(f"论文 {len(papers)} 篇；年份 {papers.year.min()}–{papers.year.max()}")

    results, lines = [], [f"# 前沿预测：{args.name}", "",
                          f"- 图谱 `{args.kg}`，来源 {args.source or '全部'}；最小支持度 {args.min_support}；"
                          f"逻辑回归用 T-1 → T 训练，在 T → T+1 上测试。", ""]
    snaps = {}
    for T in sorted(set(args.splits) | {t - 1 for t in args.splits}):
        snaps[T] = Snapshot(papers, T, texts)
    for mode in args.mode:
        ks = [50, 100, 500] if mode == "pair" else [100, 500, 2000]
        for T in args.splits:
            ctr, Xtr, ytr, _ = build_xy(snaps[T - 1], papers, mode, args.min_support, args.max_cands, rng)
            cte, Xte, yte, n_unseen = build_xy(snaps[T], papers, mode, args.min_support, args.max_cands, rng)
            untyped = [c for c in Xte.columns if not c.startswith("t_") and c != "pa3"] + (["pa3"] if mode == "triple" else [])
            typed = list(Xte.columns)
            scorers = {
                "流行度（优先连接）": Xte["pa"] if mode == "pair" else Xte["pa3"],
                "共同邻居": Xte["cn"] if mode == "pair" else Xte["cn_min"],
                "Adamic-Adar": Xte["aa"] if mode == "pair" else Xte["aa_min"],
                "TF-IDF 文本相似度": Xte["t_tfidf"] if mode == "pair" else Xte["t_tfidf_mean"],
            }
            for nm, cols in (("逻辑回归·无类型共现", untyped), ("逻辑回归·带类型", typed)):
                if ytr.sum() == 0:
                    continue
                m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=0.5, class_weight="balanced"))
                m.fit(Xtr[cols].values, ytr)
                scorers[nm] = m.predict_proba(Xte[cols].values)[:, 1]
            for nm, s in scorers.items():
                r = {"mode": mode, "T": T, "model": nm, "n_cands": len(cte), "n_pos": int(yte.sum()),
                     **metrics(yte, np.asarray(s, dtype=float), ks)}
                results.append(r)
            print(f"{mode} T={T}: 候选 {len(cte)}，正例 {int(yte.sum())}（另有 {n_unseen} 个组合含 T 年后才出现的新实体，不在候选里）")
    R = pd.DataFrame(results)
    for (mode, T), g in R.groupby(["mode", "T"]):
        cols = ["model", "AUROC", "AP"] + [c for c in g.columns if c.startswith("R@") or c.startswith("P@")]
        g2 = g[cols].dropna(axis=1, how="all").round(3)
        lines += [f"## {mode}：截至 {T} 年 → 预测 {T + 1} 年（候选 {g.n_cands.iloc[0]}，正例 {g.n_pos.iloc[0]}，"
                  f"基线正例率 {g.base_rate.iloc[0]:.3f}）", "", g2.to_markdown(index=False), ""]
    out = ROOT / "reports" / f"forecast_{args.name}"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".md").write_text("\n".join(lines) + "\n")
    R.to_csv(out.with_suffix(".csv"), index=False)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
