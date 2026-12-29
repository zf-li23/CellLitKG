"""论文级推荐（主任务的第二部分）：给定一篇 T+1 年的新论文的"研究背景"，推荐它会用到的已有方法 / 数据集。

任务
  查询 = T+1 年一篇非综述论文的背景实体：Platform、AnalysisTask、Tissue、Disease（推荐 Dataset 时也包括 Method），
         外加它的标题+摘要（只给文本基线用）。
  真值 = 这篇论文实际使用的已有实体：USES_METHOD / USES_DATASET，以及 COMPARES 中涉及的方法（schema v1：被比较即视为使用）；
         去掉本文 PROPOSES 的实体；只保留截至 T 年已出现在 ≥ --min-deg 篇论文里的实体（冷启动实体无法推荐）。
  候选 = 截至 T 年出现在 ≥ --min-deg 篇论文里的全部同类实体。
  真值来源可以换成金标准（DeepSeek 读全文）：--truth-jsonl annotations/gold/gold_extract-v1.jsonl，
  这时只评测金标准覆盖到的 T+1 年论文（摘要里方法和数据集严重缺失，E1 召回只有 0.2 左右）。
基线（全部只用截至 T 年的图）
  流行度：候选在 ≤T 年被使用的论文数；
  近期流行度：T-1、T 两年的使用数；
  共现（无类型）：Σ_c count(c, m) / deg(c)，c 取查询的全部背景实体，不分类型；
  带类型共现：按背景实体类型分别算上面的分数，作为特征，用逻辑回归（T-1 → T 训练）学习各类型权重；
  文本：查询论文标题+摘要与候选实体"文档"（≤T 年提到它的论文文本）的 TF-IDF 余弦相似度；
  组合：带类型共现 + 流行度 + 文本，一起进逻辑回归。
指标：Hit@K、Recall@K、MRR、nDCG@10（按查询平均）。

用法：python scripts/forecast/recommend.py --kg kg_spatial_v1 --source "deepseek-flash|extract-v1-effort-none" \
          --target Method --T 2025 --name R_method_2025 [--truth-jsonl annotations/gold/gold_extract-v1.jsonl]
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "kg"))
from build_kg import canon, load_aliases  # noqa: E402

CORPUS = ROOT / "data" / "corpus" / "spatial_corpus.parquet"
USE_REL = {"Method": "USES_METHOD", "Dataset": "USES_DATASET"}
CONTEXT = {"Method": ("Platform", "AnalysisTask", "Tissue", "Disease"),
           "Dataset": ("Platform", "AnalysisTask", "Tissue", "Disease", "Method")}
KS = (1, 5, 10, 20)


def load(kg, sources, target):
    d = ROOT / "data" / "kg" / kg
    pe = pd.read_parquet(d / "paper_entity.parquet")
    er = pd.read_parquet(d / "entity_relation.parquet")
    if sources:
        pe, er = pe[pe.source.isin(sources)], er[er.source.isin(sources)]
    pe = pe[pe.pub_year.notna()].copy()
    pe["node"] = pe.ent_type + ":" + pe.ent_key
    years = pe.groupby("pmid").pub_year.min().astype(int)
    cats = pe.groupby("pmid").category.first()
    ctx = pe[pe.ent_type.isin(CONTEXT[target])].groupby("pmid").node.agg(lambda s: sorted(set(s)))
    use = pe[(pe.rel == USE_REL[target]) & (pe.ent_type == target)].groupby("pmid").ent_key.agg(set)
    prop = pe[(pe.rel == "PROPOSES") & (pe.ent_type == target)].groupby("pmid").ent_key.agg(set)
    if target == "Method":  # 被比较的方法视为被使用（schema v1 USES_METHOD 说明）
        cmp_ = er[(er.rel == "COMPARES") & (er.head_type == "Method")]
        extra = pd.concat([cmp_[["pmid", "head_key"]].rename(columns={"head_key": "k"}),
                           cmp_[["pmid", "tail_key"]].rename(columns={"tail_key": "k"})]).groupby("pmid").k.agg(set)
        use = use.combine(extra, lambda a, b: (a if isinstance(a, set) else set()) | (b if isinstance(b, set) else set()),
                          fill_value=set())
    names = pe[pe.ent_type == target].groupby("ent_key").ent.first().to_dict()
    papers = pd.DataFrame({"year": years, "cat": cats}).join(ctx.rename("ctx")).join(use.rename("use")).join(prop.rename("prop"))
    for c in ("ctx",):
        papers[c] = papers[c].apply(lambda x: x if isinstance(x, list) else [])
    for c in ("use", "prop"):
        papers[c] = papers[c].apply(lambda x: x if isinstance(x, set) else set())
    papers["use"] = [u - p for u, p in zip(papers.use, papers.prop)]  # 本文提出的不算"使用已有"
    return papers, names


def load_truth(path, target):
    """金标准作为真值：pmid → 使用的目标实体 key 集合（去掉 PROPOSES）。"""
    amap = load_aliases()
    out = {}
    for l in open(path):
        if not l.strip():
            continue
        rec = json.loads(l)
        ents = {e["id"]: e for e in rec.get("entities", [])}
        use, prop = set(), set()
        for r in rec.get("relations", []):
            for side in ("tail", "head"):
                e = ents.get(r.get(side))
                if not e or e["type"] != target:
                    continue
                k = canon(amap, target, e.get("norm") or e.get("mention"))[1]
                if r["type"] == "PROPOSES":
                    prop.add(k)
                elif r["type"] == USE_REL[target] or r["type"] == "COMPARES":
                    use.add(k)
        out[str(rec["pmid"])] = use - prop
    return out


class Snapshot:
    def __init__(self, papers, T, target, texts, min_deg):
        P = papers[papers.year <= T]
        self.T = T
        self.pop = collections.Counter()
        self.recent = collections.Counter()
        self.ctx_deg = collections.Counter()
        self.co = collections.defaultdict(collections.Counter)  # 背景节点 → 目标实体计数
        docs = collections.defaultdict(list)
        for pmid, r in P.iterrows():
            items = r.use | r.prop
            for m in items:
                self.pop[m] += 1
                self.recent[m] += r.year >= T - 1
                if len(docs[m]) < 200:
                    docs[m].append(texts.get(pmid, ""))
            for c in r.ctx:
                self.ctx_deg[c] += 1
                for m in items:
                    self.co[c][m] += 1
        self.cands = sorted(m for m, v in self.pop.items() if v >= min_deg)
        self.idx = {m: i for i, m in enumerate(self.cands)}
        self.vec = TfidfVectorizer(max_features=30000, stop_words="english", sublinear_tf=True, min_df=2)
        self.cmat = self.vec.fit_transform([" ".join(docs[m]) for m in self.cands])

    def features(self, ctx, text, target):
        n = len(self.cands)
        F = {"pop": np.log1p([self.pop[m] for m in self.cands]),
             "recent": np.log1p([self.recent[m] for m in self.cands])}
        untyped = np.zeros(n)
        for t in CONTEXT[target]:
            F[f"co_{t}"] = np.zeros(n)
        for c in ctx:
            if not self.ctx_deg[c]:
                continue
            t = c.split(":", 1)[0]
            for m, v in self.co[c].items():
                i = self.idx.get(m)
                if i is not None:
                    w = v / self.ctx_deg[c]
                    untyped[i] += w
                    F[f"co_{t}"][i] += w
        F["co_all"] = untyped
        q = self.vec.transform([text])
        F["tfidf"] = (self.cmat @ q.T).toarray().ravel()
        return pd.DataFrame(F)


def queries(papers, T, truth=None, cand_set=None):
    Q = papers[(papers.year == T + 1) & (papers.cat != "Review")]
    out = []
    for pmid, r in Q.iterrows():
        gold = truth.get(str(pmid)) if truth is not None else r.use
        if gold is None:
            continue
        gold = {m for m in gold if m in cand_set}
        if gold:
            out.append((pmid, r.ctx, gold))
    return out


def make_masker(names):
    """查询论文的摘要里往往直接写着它用的方法名，会把答案泄露给文本基线；把所有候选实体的名称（及括号内缩写）遮掉。"""
    import re
    forms = set()
    for n in names.values():
        n = str(n)
        forms.add(n)
        forms.update(x.strip() for x in re.findall(r"\(([^)]{2,40})\)", n))
        forms.add(re.sub(r"\s*\(.*?\)", "", n).strip())
    forms = sorted((f for f in forms if len(f) >= 3), key=len, reverse=True)
    pats = [re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(re.escape(f) for f in forms[i:i + 500]) + r")(?![A-Za-z0-9])", re.I)
            for i in range(0, len(forms), 500)]

    def mask(t):
        for p in pats:
            t = p.sub(" ", t)
        return t
    return mask


def rank_metrics(scores, gold_idx):
    order = np.argsort(-scores, kind="stable")
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    rs = sorted(rank[i] + 1 for i in gold_idx)
    m = {f"Hit@{k}": float(rs[0] <= k) for k in KS}
    m.update({f"R@{k}": sum(r <= k for r in rs) / len(rs) for k in KS})
    m["MRR"] = 1 / rs[0]
    dcg = sum(1 / math.log2(r + 1) for r in rs if r <= 10)
    idcg = sum(1 / math.log2(i + 2) for i in range(min(10, len(rs))))
    m["nDCG@10"] = dcg / idcg
    return m


SINGLE = {"流行度": "pop", "近期流行度": "recent", "共现（无类型）": "co_all", "TF-IDF 文本（遮蔽候选名）": "tfidf"}


def train_lr(snap, qs, qtext, target, cols, rng, neg_per_q=50):
    X, y = [], []
    for pmid, ctx, gold in qs:
        F = snap.features(ctx, qtext(pmid), target)[cols].to_numpy()
        gi = [snap.idx[m] for m in gold]
        neg = np.setdiff1d(rng.choice(len(snap.cands), min(neg_per_q, len(snap.cands)), replace=False), gi)
        X.append(F[gi]); y += [1] * len(gi)
        X.append(F[neg]); y += [0] * len(neg)
    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced"))
    clf.fit(np.vstack(X), np.array(y))
    return clf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kg", required=True)
    ap.add_argument("--source", nargs="*", default=None)
    ap.add_argument("--target", choices=["Method", "Dataset"], default="Method")
    ap.add_argument("--T", type=int, nargs="+", default=[2024, 2025], help="截至 T 年建图，测试 T+1 年的论文")
    ap.add_argument("--min-deg", type=int, default=2)
    ap.add_argument("--truth-jsonl", default=None, help="用这个标注文件（如金标准）作为 T+1 年论文的真值")
    ap.add_argument("--name", required=True)
    ap.add_argument("--seed", type=int, default=20261229)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)

    papers, names = load(args.kg, args.source, args.target)
    corpus = pd.read_parquet(CORPUS, columns=["pmid", "title", "abstract"])
    texts = dict(zip(corpus.pmid, (corpus.title.fillna("") + " " + corpus.abstract.fillna(""))))
    truth = load_truth(args.truth_jsonl, args.target) if args.truth_jsonl else None
    mask = make_masker(names)
    qtexts = {}  # 查询文本（遮蔽候选名）；实体"文档"仍用原文

    def qtext(pmid):
        if pmid not in qtexts:
            qtexts[pmid] = mask(texts.get(pmid, ""))
        return qtexts[pmid]
    typed_cols = ["pop", "recent", "co_all"] + [f"co_{t}" for t in CONTEXT[args.target]]
    lines = [f"# 论文级推荐：{args.target}（{args.name}）", "",
             f"- 图谱 `{args.kg}`，来源 {args.source or '全部'}；候选 = 截至 T 年出现在 ≥{args.min_deg} 篇论文里的 {args.target}；"
             f"真值来源 {'`' + args.truth_jsonl + '`' if truth else '同一图谱（摘要级）'}。",
             "- 逻辑回归用 T-1 → T 的查询训练（每个查询采 50 个负例），在 T → T+1 上测试。",
             "- 文本基线的查询文本遮蔽了全部候选实体名（否则摘要直接写出所用方法，等于泄露答案）。", ""]
    rows = []
    for T in args.T:
        snap_tr, snap = Snapshot(papers, T - 1, args.target, texts, args.min_deg), Snapshot(papers, T, args.target, texts, args.min_deg)
        q_tr = queries(papers, T - 1, None, set(snap_tr.cands))  # 训练始终用图谱自身的标签
        q_te = queries(papers, T, truth, set(snap.cands))
        if not q_te or not q_tr:
            lines.append(f"## T={T}：查询不足（训练 {len(q_tr)}，测试 {len(q_te)}），跳过\n")
            continue
        models = {"带类型共现·LR": train_lr(snap_tr, q_tr, qtext, args.target, typed_cols, rng),
                  "带类型共现+文本·LR": train_lr(snap_tr, q_tr, qtext, args.target, typed_cols + ["tfidf"], rng)}
        res = collections.defaultdict(list)
        for pmid, ctx, gold in q_te:
            F = snap.features(ctx, qtext(pmid), args.target)
            gi = [snap.idx[m] for m in gold]
            for name, col in SINGLE.items():
                res[name].append(rank_metrics(F[col].to_numpy() + 1e-9 * F["pop"].to_numpy(), gi))
            res["随机"].append(rank_metrics(rng.random(len(snap.cands)), gi))
            for name, clf in models.items():
                cols = typed_cols + (["tfidf"] if "文本" in name else [])
                res[name].append(rank_metrics(clf.decision_function(F[cols].to_numpy()), gi))
        tab = pd.DataFrame({k: pd.DataFrame(v).mean() for k, v in res.items()}).T
        tab = tab[[f"Hit@{k}" for k in KS] + ["R@10", "R@20", "MRR", "nDCG@10"]].round(3)
        lines += [f"## 截至 {T} 年 → 推荐 {T + 1} 年论文的 {args.target}",
                  f"候选 {len(snap.cands)} 个；测试查询 {len(q_te)} 篇（平均真值 {np.mean([len(g) for _, _, g in q_te]):.2f} 个）；训练查询 {len(q_tr)} 篇。", "",
                  tab.to_markdown(), ""]
        coef = models["带类型共现·LR"][-1].coef_[0]
        lines += ["带类型 LR 的标准化系数：" + "，".join(f"{c} {w:+.2f}" for c, w in zip(typed_cols, coef)), ""]
        tab = tab.reset_index().rename(columns={"index": "model"})
        tab.insert(0, "T", T)
        rows.append(tab)
        # 示例：给出前 3 个查询的推荐，便于人工检查
        lines.append("示例（带类型共现+文本·LR 的前 5 推荐，★ = 真值）：")
        for pmid, ctx, gold in q_te[:3]:
            F = snap.features(ctx, qtext(pmid), args.target)
            s = models["带类型共现+文本·LR"].decision_function(F[typed_cols + ["tfidf"]].to_numpy())
            top = [snap.cands[i] for i in np.argsort(-s)[:5]]
            lines.append(f"- PMID {pmid}：背景 {', '.join(c.split(':', 1)[1] for c in ctx[:6])} → "
                         + "；".join(("★" if m in gold else "") + names.get(m, m) for m in top))
        lines.append("")
    out = ROOT / "reports" / f"recommend_{args.name}.md"
    out.write_text("\n".join(lines))
    if rows:
        pd.concat(rows).to_csv(out.with_suffix(".csv"), index=False)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
