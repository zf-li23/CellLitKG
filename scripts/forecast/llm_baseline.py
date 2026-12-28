"""实验 E7：LLM 直接预测基线。

从 forecast.py 的候选集中抽样（默认 50 个正例 + 150 个负例），让 DeepSeek 只凭自身知识判断
"截至 T 年还没有出现过的这个组合，会不会在 T+1 年的文献中出现"，输出 0–100 的概率。
和知识图谱模型在同一批候选上比较 AUROC / AP。

泄漏说明：DeepSeek 的知识截止时间 [待核实]。如果截止时间晚于 T+1 年，LLM 可能"记得"答案，
结果只能作为上界；E2 的结论决定这个基线该怎样解读。

用法：python scripts/forecast/llm_baseline.py --kg kg_tracker_poc --source tracker --T 2025 --mode triple
      [--n-pos 50 --n-neg 150] [--budget 1]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "forecast"))
from common.llm import chat_json, cost_cny as cost_usd  # noqa: E402
from forecast import CORPUS, Snapshot, labels, load  # noqa: E402

PROMPT_VERSION = "forecast-llm-v1"
SYSTEM = """You are an expert in spatial omics (spatial transcriptomics / proteomics / metabolomics) research trends.
You will be given a combination of research entities (technology platform, analysis task, tissue/disease/biological area)
that, as of the end of year {T}, had NOT yet appeared together in any primary research paper indexed in PubMed.
Estimate the probability (0-100) that at least one primary research paper published in year {T1} will combine them.
Use only your general knowledge of the field's trajectory. Answer with a JSON object: {{"probability": <int 0-100>, "reason": "<= 20 words"}}"""


def describe(c):
    return "; ".join(f"{n.split(':', 1)[0]} = {n.split(':', 1)[1]}" for n in c)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kg", required=True)
    ap.add_argument("--source", nargs="*", default=None)
    ap.add_argument("--T", type=int, default=2025)
    ap.add_argument("--mode", default="triple")
    ap.add_argument("--n-pos", type=int, default=50)
    ap.add_argument("--n-neg", type=int, default=150)
    ap.add_argument("--budget", type=float, default=1.0)
    ap.add_argument("--name", default="poc_tracker")
    a = ap.parse_args()
    rng = np.random.default_rng(0)
    papers = load(a.kg, a.source)
    corpus = pd.read_parquet(CORPUS, columns=["pmid", "title", "abstract"])
    texts = dict(zip(corpus.pmid, corpus.title.fillna("")))
    snap = Snapshot(papers, a.T, texts)
    cands = snap.candidates(a.mode)
    y, _ = labels(papers, a.T, a.mode, cands, 1)
    pos = [c for c, v in zip(cands, y) if v]
    neg = [c for c, v in zip(cands, y) if not v]
    smp = [pos[i] for i in rng.choice(len(pos), min(a.n_pos, len(pos)), replace=False)] + \
          [neg[i] for i in rng.choice(len(neg), min(a.n_neg, len(neg)), replace=False)]
    ys = np.array([1] * min(a.n_pos, len(pos)) + [0] * min(a.n_neg, len(neg)))
    # 显示名：把 ent_key 还原成可读名称
    pe = pd.read_parquet(ROOT / "data" / "kg" / a.kg / "paper_entity.parquet", columns=["ent_type", "ent_key", "ent"])
    disp = {f"{r.ent_type}:{r.ent_key}": f"{r.ent_type}:{r.ent}" for r in pe.drop_duplicates(["ent_type", "ent_key"]).itertuples()}
    sys_p = SYSTEM.format(T=a.T, T1=a.T + 1)
    probs, spent, rows = [], 0.0, []
    for c, lab in zip(smp, ys):
        d = describe([disp.get(n, n) for n in c])
        res = chat_json(sys_p, d, item_id=f"{a.T}:{'|'.join(c)}", prompt_version=PROMPT_VERSION, max_tokens=2048)
        spent += 0 if res.get("cached") else cost_usd(res["usage"])
        p = (res["parsed"] or {}).get("probability")
        probs.append(float(p) if isinstance(p, (int, float)) else 50.0)
        rows.append({"combo": d, "label": int(lab), "llm_prob": probs[-1], "reason": (res["parsed"] or {}).get("reason")})
        if spent > a.budget:
            print(f"达到费用上限 ${spent:.3f}")
            ys = ys[:len(probs)]
            break
    probs = np.array(probs)
    feats = pd.DataFrame([snap.feats(c) for c in smp[:len(probs)]])
    out = {"LLM（DeepSeek）": probs, "流行度": feats["pa3" if a.mode == "triple" else "pa"].values,
           "Adamic-Adar": feats["aa_min" if a.mode == "triple" else "aa"].values}
    lines = [f"# E7 LLM 直接预测基线（{a.mode}，截至 {a.T} → {a.T + 1}）", "",
             f"- 抽样 {len(probs)} 个候选（正例 {int(ys.sum())}）；费用 ${spent:.3f}；DeepSeek 知识截止 [待核实]。", "",
             "| 打分 | AUROC | AP |", "|---|---|---|"]
    for k, s in out.items():
        lines.append(f"| {k} | {roc_auc_score(ys, s):.3f} | {average_precision_score(ys, s):.3f} |")
    rep = ROOT / "reports" / f"llm_baseline_{a.name}_{a.T}"
    rep.with_suffix(".md").write_text("\n".join(lines) + "\n")
    pd.DataFrame(rows).to_csv(rep.with_suffix(".csv"), index=False)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
