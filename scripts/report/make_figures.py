"""论文图表：读取 reports/ 下已有的实验结果，生成图（reports/figures/*.png）和汇总表 reports/thesis_tables.md。

覆盖：
  表1/图1  三级标注对比（E1：银/DeepSeek 读摘要 vs 金；E3：DeepSeek vs 银）      compare_E1_*.json、compare_E3_*.json
  表2/图2  推理强度对比（none / low / high）+ 每篇成本                              compare_effort_*.json/.md + logs/llm_usage.jsonl
  表3/图3  训练数据泄漏探针（E2）                                                  leakage_E2.md
  表4/图4  银标准覆盖率曲线                                                         coverage_curve.md、silver_selection.md
  表5/图5  E4/E5 前沿预测各基线                                                     forecast_*.csv
  表6/图6  金标准抽检精度                                                           audit_gold*.md
  表7      E6 规模化、E7 LLM 基线、E8 案例、论文级推荐                              E6_scaling_*.json、llm_baseline_*.md、E8_*/case_*.md、recommend_*.md
某个结果文件不存在时跳过对应图，并在表里注明"待跑"。

图中一律用英文标签（模型名、关系名均为英文；中文的基线名映射成英文），避免依赖中文字体。

用法：python scripts/report/make_figures.py [--reports reports] [--main-T 2025]
"""
from __future__ import annotations

import argparse
import glob
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
USAGE_LOG = ROOT / "logs" / "llm_usage.jsonl"
PENDING = "待跑"

# 默认调色板前 6 个槽位（dataviz 参考调色板，已在白底上验证），按固定顺序分配
PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
TEXT2 = "#6b6b6b"

MODEL_EN = {"流行度（优先连接）": "Popularity (PA)", "流行度": "Popularity (PA)", "共同邻居": "Common neighbors",
            "Adamic-Adar": "Adamic-Adar", "TF-IDF 文本相似度": "TF-IDF text", "逻辑回归·无类型共现": "LR untyped",
            "逻辑回归·带类型": "LR typed (KG)", "LLM（DeepSeek）": "LLM (DeepSeek)"}

# 主要的标注对比（其余 compare_*.json 也会列入表格，但不画图）
MAIN_COMPARE = [("E1_silver_vs_gold40", "Claude silver (abstract) vs gold (full text)"),
                ("E1_dsabs_vs_gold40", "DeepSeek abstract vs gold (full text)"),
                ("E3_silver400", "DeepSeek abstract (high) vs Claude silver"),
                ("E3_full_none", "DeepSeek abstract (none, full run) vs Claude silver")]


# ---------------- 工具 ----------------
def setup_mpl():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"figure.dpi": 150, "savefig.dpi": 200, "font.size": 9, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.edgecolor": "#9c9c9c", "axes.labelcolor": "#333333",
                         "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.grid": True, "axes.axisbelow": True,
                         "grid.color": "#e6e6e6", "grid.linewidth": 0.6, "legend.frameon": False,
                         "figure.facecolor": "white", "axes.facecolor": "white"})
    # 有中文字体时作为后备（未映射的中文标签也能显示）
    from matplotlib import font_manager
    cjk = [f.name for f in font_manager.fontManager.ttflist
           if any(k in f.name for k in ("Noto Sans CJK", "WenQuanYi", "Droid Sans Fallback", "SimHei", "AR PL"))]
    if cjk:
        plt.rcParams["font.sans-serif"] = ["DejaVu Sans", cjk[0]]
    plt.rcParams["axes.unicode_minus"] = False
    return plt


def md_tables(path: Path) -> list[tuple[str, pd.DataFrame]]:
    """解析 markdown 文件中的所有管道表格，返回 [(所在标题, DataFrame)]。"""
    out, head, buf = [], "", []
    lines = path.read_text().splitlines() + [""]
    for l in lines:
        s = l.strip()
        if s.startswith("|"):
            buf.append(s)
            continue
        if buf:
            rows = [[c.strip() for c in r.strip("|").split("|")] for r in buf]
            rows = [r for r in rows if not all(re.fullmatch(r":?-+:?", c) for c in r if c)]
            if len(rows) >= 2:
                w = len(rows[0])
                out.append((head, pd.DataFrame([r[:w] + [""] * (w - len(r)) for r in rows[1:]], columns=rows[0])))
            buf = []
        if s.startswith("#"):
            head = s.lstrip("#").strip()
    return out


def num(x):
    try:
        return float(str(x).replace("%", "").replace("¥", "").replace("$", "").strip())
    except ValueError:
        return np.nan


def f3(x):
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.3f}"


def row(tab, layer, typ):
    for r in tab:
        if r.get("层") == layer and r.get("类型") == typ:
            return r
    return {}


def bar_group(ax, labels, series: dict, ylabel, ylim=None, fmt="{:.2f}", label_vals=True):
    """分组柱状图：series = {系列名: [值...]}，按固定顺序着色。"""
    n = len(series)
    w = 0.8 / max(1, n)
    x = np.arange(len(labels))
    for i, (nm, vals) in enumerate(series.items()):
        vals = np.asarray(vals, dtype=float)
        b = ax.bar(x + (i - (n - 1) / 2) * w, np.nan_to_num(vals), w * 0.92, label=nm, color=PALETTE[i % len(PALETTE)],
                   edgecolor="white", linewidth=1)
        if label_vals and len(labels) * n <= 24:
            for rect, v in zip(b, vals):
                if not np.isnan(v):
                    ax.text(rect.get_x() + rect.get_width() / 2, rect.get_height(), fmt.format(v), ha="center",
                            va="bottom", fontsize=6.5, color=TEXT2)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=30 if max(len(str(l)) for l in labels) > 8 else 0, ha="right" if
                       max(len(str(l)) for l in labels) > 8 else "center")
    ax.set_ylabel(ylabel)
    if ylim:
        ax.set_ylim(*ylim)
    ax.grid(axis="x", visible=False)
    if n > 1:
        ax.legend(fontsize=7, loc="best")


class Ctx:
    def __init__(self, reports: Path, figdir: Path, main_T: int):
        self.R, self.F, self.T = reports, figdir, main_T
        self.lines = ["# 论文汇总表", "", f"> 由 `scripts/report/make_figures.py` 自动生成；图在 `reports/figures/`。"
                      f"标注\"{PENDING}\"的表示结果文件尚不存在。", ""]
        self.figs = []
        self.plt = setup_mpl()

    def save(self, fig, name, caption):
        p = self.F / name
        if not fig.legends:
            fig.tight_layout()
        fig.savefig(p, bbox_inches="tight")
        self.plt.close(fig)
        self.figs.append(name)
        self.lines += [f"![{caption}](figures/{name})", ""]


# ---------------- 表1/图1：三级标注对比 ----------------
def sec_tiers(c: Ctx):
    c.lines += ["## 表1 三级标注对比（E1 证据级别 / E3 模型）", "",
                "宽松匹配 + 别名归一；P/R/F1 为 micro 平均，random 列为随机对照组（若有）的关系 F1。", ""]
    files = sorted(glob.glob(str(c.R / "compare_E1_*.json")) + glob.glob(str(c.R / "compare_E3_*.json")))
    if not files:
        c.lines += [f"- E1/E3：{PENDING}", ""]
        return
    rows, per = [], {}
    for f in files:
        name = Path(f).stem.replace("compare_", "")
        d = json.load(open(f))
        a = d.get("all", {})
        tab = a.get("table", [])
        e, r = row(tab, "实体", "ALL"), row(tab, "关系", "ALL")
        rnd = row(d.get("random", {}).get("table", []), "关系", "ALL")
        md = Path(f).with_suffix(".md")
        ref = pred = ""
        if md.exists():
            m = re.search(r"参考：`([^`]+)`.*?被评测：`([^`]+)`", md.read_text())
            if m:
                ref, pred = Path(m.group(1)).name, Path(m.group(2)).name
        rows.append({"对比": name, "参考": ref, "被评测": pred, "篇数": a.get("n"),
                     "实体 P": e.get("P"), "实体 R": e.get("R"), "实体 F1": e.get("F1"),
                     "关系 P": r.get("P"), "关系 R": r.get("R"), "关系 F1": r.get("F1"),
                     "关系 F1 95% CI": r.get("F1 95% CI"), "random 关系 F1": rnd.get("F1")})
        per[name] = {x["类型"]: x.get("F1") for x in tab if x.get("层") == "关系" and x["类型"] != "ALL"}
    T = pd.DataFrame(rows)
    c.lines += [T.to_markdown(index=False, floatfmt=".3f"), ""]
    main = [(k, lab) for k, lab in MAIN_COMPARE if k in per]
    for k, _ in MAIN_COMPARE:
        if k not in per:
            c.lines.append(f"- {k}：{PENDING}")
    if main:
        rels = sorted({t for k, _ in main for t in per[k]})
        P = pd.DataFrame({k: [per[k].get(t) for t in rels] for k, _ in main}, index=rels)
        c.lines += ["", "按关系类型的 F1：", "", P.to_markdown(floatfmt=".3f"), ""]
        fig, ax = c.plt.subplots(1, 2, figsize=(11, 3.8), gridspec_kw={"width_ratios": [1, 2.6]})
        sub = T.set_index("对比").loc[[k for k, _ in main]]
        bar_group(ax[0], ["Entity F1", "Relation F1"],
                  {lab: [sub.loc[k, "实体 F1"], sub.loc[k, "关系 F1"]] for k, lab in main}, "F1", (0, 1))
        ax[0].get_legend().remove() if ax[0].get_legend() else None
        ax[0].set_title("Overall (micro)")
        bar_group(ax[1], rels, {lab: P[k].values for k, lab in main}, "F1", (0, 1.05), label_vals=False)
        ax[1].set_title("Relation F1 by type")
        ax[1].legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.45), ncol=2)
        c.save(fig, "fig1_tiers.png", "三级标注对比")


# ---------------- 表2/图2：推理强度 ----------------
def item_cost(pred_path: Path) -> float | None:
    """被评测文件中各篇在 llm_usage.jsonl 里的平均每篇费用（同篇多次调用取平均）。"""
    if not pred_path.exists() or not USAGE_LOG.exists():
        return None
    recs = [json.loads(l) for l in open(pred_path) if l.strip()]
    pv = {(r.get("annotator") or {}).get("prompt_version") for r in recs}
    pm = {f"{r.get('evidence_level', 'abstract')}:{r['pmid']}" for r in recs}
    costs = {}
    for l in open(USAGE_LOG):
        try:
            u = json.loads(l)
        except json.JSONDecodeError:
            continue
        if u.get("prompt_version") in pv and u.get("item_id") in pm:
            # 统一按 token 用当前夜间价重算（早期记录只有 cost_usd 字段，口径不同）
            g = u.get("usage") or {}
            hit = g.get("prompt_cache_hit_tokens", 0)
            miss = g.get("prompt_cache_miss_tokens", g.get("prompt_tokens", 0) - hit)
            costs.setdefault(u["item_id"], []).append((hit * 0.02 + miss * 1.0 + g.get("completion_tokens", 0) * 4.0) / 1e6)
    return float(np.mean([np.mean(v) for v in costs.values()])) if costs else None


def sec_effort(c: Ctx):
    c.lines += ["## 表2 推理强度对比（DeepSeek 读摘要 vs Claude 银标准，100 篇）", ""]
    rows = []
    for eff in ("none", "low", "high"):
        f = c.R / f"compare_effort_{eff}.json"
        if not f.exists():
            rows.append({"effort": eff, "实体 F1": None, "关系 F1": None, "random 关系 F1": None, "每篇费用 ¥（夜间价）": None,
                         "备注": PENDING})
            continue
        d = json.load(open(f))
        tab = d["all"]["table"]
        cost = None
        md = f.with_suffix(".md")
        if md.exists():
            m = re.search(r"被评测：`([^`]+)`", md.read_text())
            if m:
                cost = item_cost(ROOT / m.group(1))
        rows.append({"effort": eff, "篇数": d["all"].get("n"), "实体 F1": row(tab, "实体", "ALL").get("F1"),
                     "关系 F1": row(tab, "关系", "ALL").get("F1"),
                     "random 关系 F1": row(d.get("random", {}).get("table", []), "关系", "ALL").get("F1"),
                     "每篇费用 ¥（夜间价）": cost, "备注": "" if cost else "费用无记账（可能来自缓存）"})
    T = pd.DataFrame(rows)
    c.lines += [T.to_markdown(index=False, floatfmt=".4f"), ""]
    ok = T[T["关系 F1"].notna()]
    if len(ok):
        fig, ax = c.plt.subplots(1, 2, figsize=(8, 3.2))
        bar_group(ax[0], list(ok.effort), {"Relation F1 (all)": ok["关系 F1"].values,
                                           "Relation F1 (random)": ok["random 关系 F1"].values}, "F1", (0, 1))
        ax[0].set_xlabel("reasoning effort")
        ax[0].set_title("Quality vs Claude silver")
        cst = ok["每篇费用 ¥（夜间价）"].astype(float).values
        bar_group(ax[1], list(ok.effort), {"cost": cst}, "CNY per paper", fmt="{:.4f}")
        ax[1].set_xlabel("reasoning effort")
        ax[1].set_title("Cost per paper")
        c.save(fig, "fig2_effort.png", "推理强度对比")


# ---------------- 表3/图3：泄漏 ----------------
def sec_leakage(c: Ctx):
    c.lines += ["## 表3 训练数据泄漏探针（E2）", ""]
    f = c.R / "leakage_E2.md"
    if not f.exists():
        c.lines += [f"- E2：{PENDING}", ""]
        return
    tabs = md_tables(f)
    for h, t in tabs:
        c.lines += [f"**{h}**", "", t.to_markdown(index=False), ""]
    fam = next((t for h, t in tabs if "familiarity" in h), None)
    cut = next((t for h, t in tabs if "post_cutoff" in h), None)
    if fam is not None and cut is not None:
        fig, ax = c.plt.subplots(1, 2, figsize=(8, 3.2), sharey=True)
        lab = [f"fam={x}\n(n={n})" for x, n in zip(fam.iloc[:, 0], fam["n"])]
        bar_group(ax[0], lab, {"Entity F1": fam["ent_F1"].map(num), "Hard-entity recall": fam["hard_R"].map(num)},
                  "title-only vs abstract", (0, 0.8))
        ax[0].set_title("By self-reported familiarity")
        lab = [("after cutoff" if str(x) == "True" else "before cutoff") + f"\n(n={n})" for x, n in zip(cut.iloc[:, 0], cut["n"])]
        bar_group(ax[1], lab, {"Entity F1": cut["ent_F1"].map(num), "Hard-entity recall": cut["hard_R"].map(num)}, "", (0, 0.8))
        ax[1].set_title("By Claude knowledge cutoff")
        c.save(fig, "fig3_leakage.png", "泄漏探针")


# ---------------- 表4/图4：覆盖曲线 ----------------
def sec_coverage(c: Ctx):
    c.lines += ["## 表4 银标准覆盖率", ""]
    f = c.R / "coverage_curve.md"
    if not f.exists():
        c.lines += [f"- 覆盖曲线：{PENDING}", ""]
        return
    txt = f.read_text()
    tabs = md_tables(f)
    t = tabs[0][1] if tabs else None
    cur = re.search(r"已有银标准 (\d+) 篇的加权覆盖率：([\d.]+)%", txt)
    sel = (c.R / "silver_selection.md")
    rnd = re.search(r"纯随机样本：框架实体 (\d+)，加权覆盖率 ([\d.]+)%", sel.read_text()) if sel.exists() else None
    pur = re.search(r"框架实体 (\d+)/(\d+)，加权覆盖率 ([\d.]+)%", sel.read_text()) if sel.exists() else None
    info = []
    if pur:
        info.append(f"- 有目的选 400 篇：框架实体 {pur.group(1)}/{pur.group(2)}，加权覆盖率 {pur.group(3)}%")
    if rnd:
        info.append(f"- 同样篇数纯随机：框架实体 {rnd.group(1)}，加权覆盖率 {rnd.group(2)}%")
    m99 = re.search(r"再需要 (\d+) 篇，覆盖率达到 ([\d.]+)%", txt)
    if m99:
        info.append(f"- 贪心继续到饱和：再 {m99.group(1)} 篇，覆盖率 {m99.group(2)}%")
    c.lines += info + [""]
    if t is not None:
        c.lines += [t.to_markdown(index=False), ""]
        xs, ys = [], []
        if cur:
            xs.append(int(cur.group(1))); ys.append(float(cur.group(2)))
        for _, r in t.iterrows():
            v = num(r.iloc[1])
            if not np.isnan(v):
                xs.append(v); ys.append(num(r.iloc[0]))
        if m99:
            xs.append(int(cur.group(1)) + int(m99.group(1)) if cur else np.nan); ys.append(float(m99.group(2)))
        fig, ax = c.plt.subplots(figsize=(5, 3.2))
        o = np.argsort(xs)
        ax.plot(np.array(xs)[o], np.array(ys)[o], marker="o", ms=5, lw=2, color=PALETTE[0], label="purposive (greedy)")
        if rnd and cur:
            ax.scatter([int(cur.group(1))], [float(rnd.group(2))], s=50, color=PALETTE[1], zorder=3, label="random sample")
            ax.annotate(f"random {rnd.group(2)}%", (int(cur.group(1)), float(rnd.group(2))), xytext=(8, 4),
                        textcoords="offset points", fontsize=7, color=TEXT2)
        if cur:
            ax.annotate(f"current {cur.group(2)}%", (int(cur.group(1)), float(cur.group(2))), xytext=(8, -12),
                        textcoords="offset points", fontsize=7, color=TEXT2)
        ax.set_xlabel("silver papers"); ax.set_ylabel("weighted coverage (%)"); ax.set_ylim(0, 102)
        ax.legend(fontsize=7, loc="lower right")
        ax.set_title("Silver-standard coverage curve")
        c.save(fig, "fig4_coverage.png", "覆盖曲线")


# ---------------- 表5/图5：前沿预测 ----------------
def sec_forecast(c: Ctx):
    c.lines += ["## 表5 前沿预测（E4 主实验 / E5 质量传导）", ""]
    files = sorted(f for f in glob.glob(str(c.R / "forecast_*.csv")))
    exps = {Path(f).stem.replace("forecast_", ""): pd.read_csv(f) for f in files}
    for need in ("E4_tracker", "E4_deepseek"):
        if need not in exps:
            c.lines.append(f"- {need}：{PENDING}")
    if not exps:
        c.lines.append("")
        return
    allr = []
    for k, df in exps.items():
        df = df.copy()
        df["exp"] = k
        df["model_en"] = df["model"].map(lambda m: MODEL_EN.get(m, m))
        allr.append(df)
    A = pd.concat(allr, ignore_index=True)
    for (mode, T), g in A.groupby(["mode", "T"]):
        pcol = "P@100" if "P@100" in g else None
        cols = ["exp", "model_en", "n_cands", "n_pos", "AUROC", "AP"] + ([pcol] if pcol else [])
        c.lines += [f"**{mode}：截至 {T} → 预测 {T + 1}**", "", g[cols].rename(columns={"model_en": "model"})
                    .to_markdown(index=False, floatfmt=".3f"), ""]
    main = [k for k in exps if not k.startswith("poc")]
    if not main:
        return
    modes = sorted(A["mode"].unique())
    fig, axes = c.plt.subplots(len(modes), 2, figsize=(11, 3.4 * len(modes)), squeeze=False)
    for i, mode in enumerate(modes):
        g = A[(A["mode"] == mode) & (A["T"] == c.T) & A["exp"].isin(main)]
        if g.empty:
            continue
        models = list(dict.fromkeys(g["model_en"]))
        for j, met in enumerate(("AUROC", "AP")):
            ser = {e: [g[(g.exp == e) & (g.model_en == m)][met].mean() for m in models] for e in main if e in set(g.exp)}
            bar_group(axes[i, j], models, ser, met, (0.4, 1.0) if met == "AUROC" else None, label_vals=False)
            br = g.groupby("exp")["base_rate"].first() if "base_rate" in g else None
            if met == "AP" and br is not None:
                for k2, (e, v) in enumerate(br.items()):
                    axes[i, j].axhline(v, ls=":", lw=1, color=PALETTE[list(ser).index(e) % len(PALETTE)] if e in ser else TEXT2)
            axes[i, j].set_title(f"{mode}: <= {c.T} -> {c.T + 1}  ({met}{'; dotted = base rate' if met == 'AP' else ''})")
    h, l = axes[0, 0].get_legend_handles_labels()
    for a in axes.flat:
        if a.get_legend():
            a.get_legend().remove()
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.legend(h, l, loc="upper center", ncol=len(l), fontsize=8)
    c.save(fig, "fig5_forecast.png", "前沿预测")


# ---------------- 表6/图6：抽检 ----------------
def sec_audit(c: Ctx):
    c.lines += ["## 表6 金标准抽检精度（Claude 核对 DeepSeek 全文抽取）", ""]
    files = sorted(glob.glob(str(c.R / "audit_gold*.md")))
    if not files:
        c.lines += [f"- 抽检：{PENDING}", ""]
        return
    rounds = {}
    for f in files:
        txt = Path(f).read_text()
        m = re.search(r"判定条目 (\d+) 条，来自 (\d+) 篇", txt)
        stem = Path(f).stem.replace("audit_gold", "").strip("_")
        nm = "round1" if not stem else re.sub(r"^r(\d+)$", r"round\1", stem)
        tabs = md_tables(Path(f))
        if not tabs:
            continue
        t = tabs[0][1]
        rounds[nm] = t
        c.lines += [f"**{nm}**（{Path(f).name}；" + (f"{m.group(1)} 条 / {m.group(2)} 篇" if m else "") + "）", "",
                    t.to_markdown(index=False), ""]
    if not rounds:
        return
    fig, ax = c.plt.subplots(figsize=(9, 3.4))
    rels = list(dict.fromkeys(r for t in rounds.values() for r in t.iloc[:, 0]))
    n = len(rounds)
    w = 0.8 / n
    for i, (nm, t) in enumerate(rounds.items()):
        t = t.set_index(t.columns[0])
        acc = np.array([num(t.loc[r, "准确率"]) if r in t.index else np.nan for r in rels])
        lo, hi = [], []
        for r in rels:
            ci = re.findall(r"[\d.]+", str(t.loc[r, "95% CI"])) if r in t.index else []
            lo.append(float(ci[0]) if len(ci) == 2 else np.nan); hi.append(float(ci[1]) if len(ci) == 2 else np.nan)
        x = np.arange(len(rels)) + (i - (n - 1) / 2) * w
        ax.bar(x, np.nan_to_num(acc), w * 0.92, color=PALETTE[i], label=nm, edgecolor="white")
        ax.errorbar(x, acc, yerr=[acc - np.array(lo), np.array(hi) - acc], fmt="none", ecolor="#555555", lw=0.8, capsize=2)
    ax.set_xticks(np.arange(len(rels))); ax.set_xticklabels(rels, rotation=30, ha="right")
    ax.set_ylim(0, 105); ax.set_ylabel("precision (%) with 95% CI"); ax.grid(axis="x", visible=False)
    ax.legend(fontsize=7, loc="lower left")
    ax.set_title("Audit of DeepSeek full-text extraction (Claude as judge)")
    c.save(fig, "fig6_audit.png", "抽检精度")


# ---------------- 表7：其余实验状态 ----------------
def sec_others(c: Ctx):
    c.lines += ["## 表7 其余实验", ""]
    # E6
    e6 = sorted(glob.glob(str(c.R / "E6_scaling_*.json")))
    if e6:
        rows = []
        for f in e6:
            d = json.load(open(f))
            u, ex, al = d.get("usage") or {}, d.get("extraction") or {}, d.get("alias") or {}
            rows.append({"报告": Path(f).stem, "篇数": ex.get("n_records"), "每篇 ¥": u.get("cost_per_item_offpeak_cny"),
                         "篇/分钟": u.get("items_per_min"), "校验错误率": ex.get("error_rate"),
                         "实体数": (d.get("growth_fit") or {}).get("ALL", {}).get("final"),
                         "Heaps β": (d.get("growth_fit") or {}).get("ALL", {}).get("beta"),
                         "多表述 key": al.get("kg_keys_multi_surface"), "相似 key 对": al.get("fuzzy_pairs_total")})
        c.lines += ["**E6 规模化**", "", pd.DataFrame(rows).to_markdown(index=False, floatfmt=".4g"), ""]
        for f in e6:
            png = c.F / f"{Path(f).stem}_growth.png"
            if png.exists():
                c.lines += [f"![{Path(f).stem}](figures/{png.name})", ""]
        if not any("expansion" in Path(f).stem or "sc_" in Path(f).stem for f in e6):
            c.lines += [f"- E6 扩展领域（单细胞+空间+ATAC）抽取与对比：{PENDING}", ""]
    else:
        c.lines += [f"- E6 规模化：{PENDING}", ""]
    # E5（e5_quality.py 输出 reports/E5_<name>.md/.csv；冒烟测试 E5_smoke 不算正式结果）
    e5 = [f for f in sorted(glob.glob(str(c.R / "E5_*.md"))) if "smoke" not in Path(f).stem]
    if e5:
        c.lines += ["**E5 质量传导**", ""]
        for f in e5:
            for h, t in md_tables(Path(f))[:4]:
                c.lines += [f"*{Path(f).name}* — {h}", "", t.to_markdown(index=False), ""]
    else:
        smoke = " （已有冒烟结果 E5_smoke.csv）" if (c.R / "E5_smoke.csv").exists() else ""
        c.lines += [f"- E5 质量传导（scripts/forecast/e5_quality.py）：{PENDING}{smoke}", ""]
    # E7
    e7 = sorted(glob.glob(str(c.R / "llm_baseline_*.md")) + glob.glob(str(c.R / "E7*.md")))
    if e7:
        c.lines += ["**E7 LLM 直接预测基线**", ""]
        for f in e7:
            tabs = md_tables(Path(f))
            head = Path(f).read_text().splitlines()[0].lstrip("# ")
            note = next((l for l in Path(f).read_text().splitlines() if l.startswith("- ")), "")
            c.lines += [f"*{Path(f).name}*：{head}", "", note, ""]
            if tabs:
                c.lines += [tabs[0][1].to_markdown(index=False), ""]
        if not any("E7" in Path(f).name for f in e7):
            c.lines += [f"- E7 全量（kg_spatial_v1，DeepSeek 来源）：{PENDING}", ""]
    else:
        c.lines += [f"- E7：{PENDING}", ""]
    # 推荐
    rec = sorted(glob.glob(str(c.R / "recommend_*.md")))
    if rec:
        c.lines += ["**论文级推荐（方法 / 数据集）**", ""]
        for f in rec:
            tabs = md_tables(Path(f))
            if tabs:
                h, t = tabs[0]
                c.lines += [f"*{Path(f).name}* — {h}", "", t.to_markdown(index=False), ""]
    # E8
    e8 = sorted(glob.glob(str(c.R / "E8*.md")) + glob.glob(str(c.R / "case_*.md")))
    c.lines += (["**E8 案例分析**", ""] + [f"- `{Path(f).name}`" for f in e8] + [""]) if e8 else [f"- E8 案例分析：{PENDING}", ""]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reports", default=str(ROOT / "reports"))
    ap.add_argument("--main-T", type=int, default=2025, help="预测图使用的截止年 T（预测 T+1）")
    args = ap.parse_args()
    R = Path(args.reports)
    F = R / "figures"
    F.mkdir(parents=True, exist_ok=True)
    c = Ctx(R, F, args.main_T)
    for sec in (sec_tiers, sec_effort, sec_leakage, sec_coverage, sec_forecast, sec_audit, sec_others):
        try:
            sec(c)
        except Exception as e:  # 单节出错不影响其余各节
            c.lines += [f"- {sec.__name__} 生成失败：{type(e).__name__}: {e}", ""]
            print(f"[警告] {sec.__name__}: {type(e).__name__}: {e}")
    (R / "thesis_tables.md").write_text("\n".join(c.lines) + "\n")
    print(f"图 {len(c.figs)} 张：{', '.join(c.figs)}\n→ {R / 'thesis_tables.md'}")


if __name__ == "__main__":
    main()
