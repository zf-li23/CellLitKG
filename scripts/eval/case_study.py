"""E8 案例分析（PLAN：案例分析需要"方法比较、方法衍生"）。

三个子命令，各自输出 reports/E8_<name>.md：

1. lineage   —— 从 VirtualCell 笔记（/home/zf-li23/VirtualCell/notes/*.md 的 "## 5. Related work" 段）
                用关键词规则抽取方法衍生关系，作为参考子图，另存 data/vocab/virtualcell_lineage.tsv；
                再与图谱（DeepSeek 摘要全量）、银标准（Claude 摘要）、金标准（DeepSeek 全文）中的
                DERIVED_FROM 边按别名归一后对比：节点覆盖率、边覆盖率、subtype 一致率、命中/遗漏样例。
2. benchmark —— 方法自报 vs 独立评测：
                自报 = 论文 PROPOSES X 且 COMPARES(X, Y) outcome=head_better；
                独立 = category=Benchmark 的论文（且不提出 X、Y）中 X 与 Y 的 COMPARES 结果；
                另列"第三方非 Benchmark 论文"作为次级证据。同一篇论文多来源时按 金标准 > 银标准 > 摘要全量 取一条。
3. timeline  —— 给定实体的年度论文数、首次出现年份、年度共现最多的任务/组织/疾病；
                画小多图 reports/figures/E8_timeline_counts.png。

VirtualCell 是只读的外部项目，本脚本只读取其文件。

用法：
  python scripts/eval/case_study.py lineage
  python scripts/eval/case_study.py benchmark
  python scripts/eval/case_study.py timeline [--entities Visium MERFISH ...]
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
VC = Path("/home/zf-li23/VirtualCell")
KG = ROOT / "data" / "kg" / "kg_spatial_v1"
GOLD = ROOT / "annotations" / "gold" / "gold_extract-v1.jsonl"
SILVER = ROOT / "annotations" / "silver" / "silver_v1.jsonl"
ALIASES = ROOT / "data" / "vocab" / "aliases.tsv"
LINEAGE_TSV = ROOT / "data" / "vocab" / "virtualcell_lineage.tsv"
REPORTS = ROOT / "reports"
FIGS = REPORTS / "figures"
KG_SOURCE = "deepseek-flash|extract-v1-effort-none"
SRC_RANK = {"gold": 0, "silver": 1, "kg": 2}
SRC_NAME = {"gold": "金标准(DeepSeek全文)", "silver": "银标准(Claude摘要)", "kg": "图谱(DeepSeek摘要全量)"}


def key(s) -> str:
    return re.sub(r"[^a-z0-9]", "", str(s or "").lower())


def load_aliases():
    amap = {}
    if ALIASES.exists():
        for row in csv.DictReader(open(ALIASES), delimiter="\t"):
            if row.get("canonical"):
                amap[key(row["name"])] = row["canonical"]
    return amap


AMAP = None


def ckey(name) -> str:
    """别名归一后的 key（Method/Platform 不区分类型）。"""
    global AMAP
    if AMAP is None:
        AMAP = load_aliases()
    return key(AMAP.get(key(name), name))


def read_jsonl(path):
    for l in open(path):
        if l.strip():
            yield json.loads(l)


def md_table(df: pd.DataFrame) -> str:
    if df is None or len(df) == 0:
        return "（无）\n"
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(str(x).replace("|", "/").replace("\n", " ") for x in r) + " |")
    return "\n".join(out) + "\n"


def short(s, n=160):
    s = str(s or "")
    return s if len(s) <= n else s[: n - 1] + "…"


# ---------------------------------------------------------------- 三个来源的实体关系统一读取
def record_relations(path, src):
    """把金/银标准 JSONL 展平为关系表（头/尾为实体规范名，P 表示论文）。"""
    rows = []
    for rec in read_jsonl(path):
        if rec.get("record_type") != "paper":
            continue
        ents = {e["id"]: e for e in rec.get("entities", [])}
        props = {ckey(ents[r["tail"]].get("norm") or ents[r["tail"]].get("mention"))
                 for r in rec.get("relations", []) if r.get("type") == "PROPOSES" and r.get("tail") in ents}
        for r in rec.get("relations", []):
            h, t = ents.get(r.get("head")), ents.get(r.get("tail"))
            if r.get("head") != "P" and not h or not t:
                continue
            hn = "P" if r.get("head") == "P" else (h.get("norm") or h.get("mention"))
            tn = t.get("norm") or t.get("mention")
            rows.append({"src": src, "pmid": str(rec["pmid"]), "rel": r["type"], "head": hn, "head_key": ckey(hn) if hn != "P" else "P",
                         "tail": tn, "tail_key": ckey(tn), "attrs": r.get("attrs") or {}, "evidence": r.get("evidence"),
                         "category": rec.get("category"), "pub_year": rec.get("pub_year"), "proposes": props,
                         "title": rec.get("title")})
    return rows


def kg_relations():
    er = pd.read_parquet(KG / "entity_relation.parquet")
    er = er[er.source == KG_SOURCE]
    pe = pd.read_parquet(KG / "paper_entity.parquet", columns=["pmid", "rel", "ent", "source"])
    pe = pe[(pe.source == KG_SOURCE) & (pe.rel == "PROPOSES")]
    props = pe.groupby("pmid").ent.apply(lambda s: {ckey(x) for x in s}).to_dict()
    rows = []
    for r in er.itertuples():
        rows.append({"src": "kg", "pmid": str(r.pmid), "rel": r.rel, "head": r.head, "head_key": ckey(r.head),
                     "tail": r.tail, "tail_key": ckey(r.tail), "attrs": json.loads(r.attrs or "{}"), "evidence": r.evidence,
                     "category": r.category, "pub_year": r.pub_year, "proposes": props.get(r.pmid, set()), "title": r.title})
    return rows


def all_relations():
    rows = kg_relations() + record_relations(SILVER, "silver") + record_relations(GOLD, "gold")
    return pd.DataFrame(rows)


# ================================================================ 1. lineage
SUBTYPE_RULES = [  # 按优先级，第一个命中的规则决定 subtype
    ("uses_frozen", r"used frozen|used as the frozen|does not retrain|source of the frozen|without retraining"),
    ("continual_pretrain", r"continual pretrain|initial weights|initiali[sz]es|initiali[sz]ation|reuses its architecture, weights"),
    ("reimplements", r"transplant|direct application|reuses the operator and code|reuses its architecture directly"),
    ("extends", r"direct predecessor|direct ancestor|direct extension|parent model|architectural parent|direct lineage|\blineage\b"
                r"|direct template|closest (technical )?ancestor|that [\w.-]+ extends|extends (it|its|this)|builds on"),
    ("adopts_component", r"\badopts?\b|\breuses?\b|\bborrows?\b|\binherits?\b|source of|taken from|provides the|supplies"
                         r"|follows its|comes? directly from|origin of|is the cell encoder|cellular layer|reused"),
]
# 这句话描述的是"被链接模型"在当前模型之后、衍生自当前模型
FLIP = r"\bsuccessor\b|follow-up|later model|builds on rank|a direct extension|as a predecessor"
NEG = r"argues? against|the main contrast|opposite|instead of serialising"
# "沿用"的只是评测方案/基准，不算方法衍生
NOT_DERIV = r"(provides|source of) the (downstream )?(benchmark|drug-response|deepcdr)"
# 人工剔除：规则误抽（同一句里既有沿用词又有对照对象）
MANUAL_DROP = {("CellLM", "MoCo"), ("STPath", "BLEEP"), ("STPath", "TRIPLEX"), ("scMMGPT", "InstructCell")}


def vc_nodes():
    """VirtualCell 节点：笔记文件名 → (规范名, 年份)。年份由 evo_tree.json 的 y 坐标按年轴线性插值得到。"""
    tree = json.load(open(VC / "scripts" / "evo_tree.json"))
    yrs = sorted((v, int(k)) for k, v in tree["axis"]["years"].items())  # y 越小年份越晚

    def y2year(y):
        for (y0, a), (y1, b) in zip(yrs, yrs[1:]):
            if y0 <= y <= y1:
                return b + (a - b) * (y - y0) / (y1 - y0)
        return yrs[0][1] if y < yrs[0][0] else yrs[-1][1]

    year = {key(n["name"]): round(y2year(n["y"]), 2) for n in tree["nodes"]}
    nodes = {}
    for f in sorted((VC / "notes").glob("*.md")):
        if f.name.endswith(".zh.md") or f.name.startswith("_"):
            continue
        txt = f.read_text()
        m = re.search(r"^node:\s*(.+)$", txt, re.M) or re.search(r"^# (.+)$", txt, re.M)
        name = m.group(1).strip()
        nodes[f.stem] = (name, year.get(key(name)))
    return nodes


def related_bullets(path):
    txt = path.read_text()
    m = re.search(r"^## 5\. Related work\s*$(.*?)(^## |\Z)", txt, re.M | re.S)
    if not m:
        return []
    return [l[2:].strip() for l in m.group(1).splitlines() if l.startswith("- ")]


def parse_bullet(b, nodes):
    """返回 (被链接模型列表[(名字, 笔记stem或None, url)], 正文)。只取标签部分（第一个冒号或 is/are 之前）的链接。"""
    links = [(mm.start(), mm.group(1), mm.group(2)) for mm in re.finditer(r"\[([^\]]+)\]\(([^)]+)\)", b)]
    if not links:
        return [], b
    stripped = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda mm: "L" * len(mm.group(0)), b)
    cut = len(b)
    for pat in (r"\*\*:", r":\s", r"\s(is|are|represent|also)\s"):
        mm = re.search(pat, stripped)
        if mm:
            cut = min(cut, mm.start())
    out = []
    for pos, text, url in links:
        if pos > cut:
            continue
        stem = url[:-3] if url.endswith(".md") and "/" not in url else None
        name = nodes[stem][0] if stem in nodes else re.sub(r"\s*\(.*?\)\s*", "", text).strip()
        out.append((name, stem, url))
    return out, b[cut:]


def build_lineage():
    nodes = vc_nodes()
    rows = []
    for stem, (name, yr) in nodes.items():
        for b in related_bullets(VC / "notes" / f"{stem}.md"):
            links, body = parse_bullet(b, nodes)
            low = body.lower()
            sub = next((s for s, p in SUBTYPE_RULES if re.search(p, low)), None)
            if not links or not sub or re.search(NOT_DERIV, low):
                continue
            if re.search(NEG, low) and sub not in ("uses_frozen", "continual_pretrain", "extends"):
                # 有明确"反对/对照"措辞时，只有在组件被明确沿用（source/taken/reuse）时才保留
                if not re.search(r"source of|taken from|reuses?|borrows?|adopts?", low):
                    continue
            flip = bool(re.search(FLIP, low))
            # "Tahoe-x1: ... It reuses STATE's ST module"（写在 STATE 笔记里）：当前模型以所有格出现在沿用动词后 → 被链接模型衍生自当前模型
            if re.search(r"(reuses?|adopts?|borrows?|inherits?) " + re.escape(name.lower()) + r"'s", low) \
                    or re.search(r"(pretraining|version|variant) of " + re.escape(name.lower()) + r"\b", low):
                flip = True
            for lname, lstem, url in links:
                h, t = (lname, name) if flip else (name, lname)
                if (h, t) in MANUAL_DROP:
                    continue
                rows.append({"head": h, "tail": t, "subtype": sub, "method": "rule+flip" if flip else "rule",
                             "note_file": f"notes/{stem}.md", "tail_in_vc": "yes" if (flip or lstem in nodes) else "no",
                             "evidence": short(b, 220)})
    df = pd.DataFrame(rows)
    # 同一 (head, tail) 可能在双方笔记各出现一次：保留 subtype 优先级最高的那条
    prio_order = ["continual_pretrain", "uses_frozen", "reimplements", "extends", "adopts_component"]
    df["_p"] = df.subtype.map(prio_order.index)
    df = df.sort_values(["head", "tail", "_p"]).drop_duplicates(["head", "tail"]).drop(columns="_p")
    df = df[df["head"] != df["tail"]]
    # 人工补充：笔记明确写出的衍生链，规则因句式未抽到（method=manual）
    manual = [
        ("UCE", "SATURN", "extends", "notes/pulsar.md", "SATURN → UCE → PULSAR 谱系（同组）"),
        ("PULSAR", "UCE", "uses_frozen", "notes/pulsar.md", "PULSAR does not retrain UCE"),
        ("Geneformer-V2", "Geneformer", "extends", "notes/geneformer-v2.md", "the direct predecessor"),
    ]
    have = set(zip(df["head"], df["tail"]))
    extra = [{"head": h, "tail": t, "subtype": s, "method": "manual", "note_file": f, "tail_in_vc": "yes", "evidence": e}
             for h, t, s, f, e in manual if (h, t) not in have]
    df = pd.concat([df, pd.DataFrame(extra)], ignore_index=True)
    LINEAGE_TSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(LINEAGE_TSV, sep="\t", index=False)
    return df, nodes


# 同名歧义：语料中的这些写法实际指别的工具/技术（人工核对标题得出），不计入“两端均被提及”
AMBIGUOUS = {"xcell": "语料中为 xCell（免疫浸润反卷积工具）", "stalign": "语料中为 STalign（空间配准工具）",
             "storm": "语料中多为 STORM 超分辨显微或同名空间方法", "stformer": "语料中混有同名的 STFormer 模型"}


def cmd_lineage(args):
    ref, nodes = build_lineage()
    ref["hk"], ref["tk"] = ref["head"].map(ckey), ref["tail"].map(ckey)
    rel = all_relations()
    der = rel[rel.rel == "DERIVED_FROM"].copy()
    der["subtype"] = der["attrs"].map(lambda a: a.get("subtype"))
    # 节点覆盖：参考子图中的模型在各来源中被提及（作为任何实体）的论文数
    pe = pd.read_parquet(KG / "paper_entity.parquet", columns=["pmid", "ent", "source"])
    pe = pe[pe.source == KG_SOURCE]
    pe["k"] = pe.ent.map(ckey)
    ref_nodes = sorted(set(ref["head"]) | set(ref["tail"]))
    ent_rows = rel[rel.head_key != "P"][["src", "pmid", "head_key"]].rename(columns={"head_key": "k"})
    ent_rows = pd.concat([ent_rows, rel[["src", "pmid", "tail_key"]].rename(columns={"tail_key": "k"})])
    node_rows = []
    for n in ref_nodes:
        k = ckey(n)
        node_rows.append({"模型": n, "图谱论文数": pe[pe.k == k].pmid.nunique(),
                          "银标准论文数": ent_rows[(ent_rows.src == "silver") & (ent_rows.k == k)].pmid.nunique(),
                          "金标准论文数": ent_rows[(ent_rows.src == "gold") & (ent_rows.k == k)].pmid.nunique()})
    nd = pd.DataFrame(node_rows)
    nd["备注"] = nd["模型"].map(lambda n: AMBIGUOUS.get(ckey(n), ""))
    nd["任一"] = nd[["图谱论文数", "银标准论文数", "金标准论文数"]].sum(axis=1)
    mentioned = nd[nd["任一"] > 0].sort_values("任一", ascending=False)
    seen = (set(pe.k) | set(ent_rows.k)) - set(AMBIGUOUS)
    kp = pd.concat([pe[["pmid", "k"]], ent_rows[["pmid", "k"]]]).drop_duplicates().groupby("k").pmid.apply(set).to_dict()
    co = lambda a, b: len(kp.get(a, set()) & kp.get(b, set())) if a in seen and b in seen else 0

    # 边对比
    def match(src=None):
        d = der if src is None else der[der.src == src]
        fwd = {(a, b): g for (a, b), g in d.groupby(["head_key", "tail_key"])}
        res = []
        for r in ref.itertuples():
            g = fwd.get((r.hk, r.tk))
            rv = fwd.get((r.tk, r.hk))
            st = "命中" if g is not None else ("方向相反" if rv is not None else "遗漏")
            sub_kg = None if g is None else g.subtype.mode().iat[0] if g.subtype.notna().any() else None
            res.append({"head": r.head, "tail": r.tail, "ref_subtype": r.subtype, "状态": st, "抽取subtype": sub_kg,
                        "both_mentioned": r.hk in seen and r.tk in seen, "同篇共现": co(r.hk, r.tk),
                        "pmid": "" if g is None else ",".join(sorted(set(g.pmid))[:3]),
                        "evidence": "" if g is None else short(g.evidence.iat[0], 140), "src": "" if g is None else ",".join(sorted(set(g.src)))})
        return pd.DataFrame(res)

    allm = match()
    summ = []
    for src in (None, "kg", "silver", "gold"):
        m = allm if src is None else match(src)
        hit = m[m["状态"] == "命中"]
        agree = (hit["抽取subtype"] == hit["ref_subtype"]).sum()
        summ.append({"来源": "合并" if src is None else SRC_NAME[src], "参考边数": len(m), "命中": len(hit),
                     "方向相反": (m["状态"] == "方向相反").sum(),
                     "边覆盖率": f"{len(hit) / len(m):.1%}",
                     "两端均被提及的参考边": int(m.both_mentioned.sum()),
                     "条件覆盖率(两端均被提及)": f"{len(hit) / max(1, m.both_mentioned.sum()):.1%}",
                     "同篇共现的参考边": int((m["同篇共现"] > 0).sum()),
                     "条件覆盖率(同篇共现)": f"{len(hit[hit['同篇共现'] > 0]) / max(1, (m['同篇共现'] > 0).sum()):.1%}",
                     "subtype一致": f"{agree}/{len(hit)}"})
    # 抽取侧：两端都在参考节点集合中的 DERIVED_FROM 边（可能是笔记没写的衍生关系）
    vk = {ckey(n) for n in ref_nodes} | {ckey(v[0]) for v in nodes.values()}
    refpairs = set(zip(ref.hk, ref.tk))
    extra = der[der.head_key.isin(vk) & der.tail_key.isin(vk)].copy()
    extra["在参考中"] = [(a, b) in refpairs for a, b in zip(extra.head_key, extra.tail_key)]
    # 抽取侧：任一端是 VirtualCell 模型的衍生边
    touch = der[der.head_key.isin(vk) | der.tail_key.isin(vk)]

    by_method = ref.method.value_counts().to_dict()
    by_sub = ref.subtype.value_counts().to_dict()
    L = ["# E8-1 方法衍生谱系：VirtualCell 参考子图 vs 抽取的 DERIVED_FROM 边\n",
         "命令：`python scripts/eval/case_study.py lineage`\n",
         "## 1. 参考子图的构建\n",
         f"- 来源：VirtualCell {len(nodes)} 篇模型笔记（英文版）的 “## 5. Related work” 段；`evo_tree.json` 只有节点和年份坐标，没有父子边。",
         "- 抽取规则（脚本 `build_lineage()`）：取每条要点开头被链接的模型名，对要点正文按优先级匹配关键词决定 subtype："
         "`uses_frozen`(frozen / does not retrain) > `continual_pretrain`(initial weights / initialises / continual pretraining) > "
         "`reimplements`(transplants / direct application) > `extends`(direct predecessor / parent / lineage / builds on) > "
         "`adopts_component`(adopts / reuses / borrows / inherits / source of …)；没有任何关键词的要点（只是对照、baseline、同期工作）不收。",
         "- 方向：默认“当前笔记的模型 DERIVED_FROM 被链接模型”；句中出现 successor / follow-up / a direct extension / as a predecessor，"
         "或“reuses <当前模型>'s …”时反向（method=`rule+flip`）。只沿用评测方案/基准（provides the benchmark、DeepCDR 协议）的不收；"
         f"另有 {len(MANUAL_DROP)} 条规则误抽经人工剔除（见脚本 `MANUAL_DROP`）。",
         f"- 结果存于 `data/vocab/virtualcell_lineage.tsv`，共 {len(ref)} 条边、{len(ref_nodes)} 个模型（含笔记外的模型如 BERT、scVI、CLIP）。"
         f"`method` 列标明来源：{by_method}（`manual` 为人工补充，其余均为脚本规则抽取，未逐条人工核对）。",
         f"- subtype 分布：{by_sub}\n",
         "## 2. 节点覆盖：参考子图中的模型在空间组学语料中出现了多少\n",
         f"{len(ref_nodes)} 个模型中，有 {len(mentioned)} 个至少在一个来源中被提及为实体（图谱为 1.9 万篇空间组学摘要；银/金标准为子集），"
         f"其中 {int((mentioned['备注'] != '').sum())} 个是同名歧义（见备注），实际出现的只有 {int((mentioned['备注'] == '').sum())} 个。\n",
         md_table(mentioned),
         "\n## 3. 边对比\n",
         "匹配方式：两端都按 `data/vocab/aliases.tsv` 归一后取 key（小写、仅字母数字），要求方向一致才算命中。"
         "“条件覆盖率”只以两端模型都在语料中出现过的参考边为分母，衡量“有机会被抽到”时的召回。\n",
         md_table(pd.DataFrame(summ)),
         "\n### 3.1 命中的参考边\n",
         md_table(allm[allm["状态"] == "命中"][["head", "tail", "ref_subtype", "抽取subtype", "src", "pmid", "evidence"]]),
         "\n### 3.2 方向相反\n",
         md_table(allm[allm["状态"] == "方向相反"][["head", "tail", "ref_subtype"]]),
         "\n### 3.3 遗漏的参考边（两端均在语料中被提及，但没有抽到 DERIVED_FROM）\n",
         md_table(allm[(allm["状态"] == "遗漏") & allm.both_mentioned][["head", "tail", "ref_subtype", "同篇共现"]]
                 .sort_values("同篇共现", ascending=False)),
         "（同篇共现 = 两端在同一篇论文中都被抽为实体的论文数；为 0 说明两者从未在同一篇论文里同时出现，抽不到边是预期内的。）\n",
         f"\n其余 {int(((allm['状态'] == '遗漏') & ~allm.both_mentioned).sum())} 条遗漏边至少有一端从未在语料中出现，属于语料覆盖问题而非抽取问题。\n",
         "\n### 3.4 抽取侧：涉及 VirtualCell 模型的 DERIVED_FROM 边\n",
         f"所有来源中共 {len(der)} 条 DERIVED_FROM 边，其中任一端是参考子图/VirtualCell 模型的有 {len(touch)} 条；两端都是的有 {len(extra)} 条。\n",
         md_table(touch.assign(evidence=touch.evidence.map(lambda s: short(s, 140)))[["src", "pmid", "head", "tail", "subtype", "evidence"]]),
         "\n## 4. 结论与局限\n",
         "- 空间组学语料（以平台和应用研究为主）中单细胞基础模型出现得很少，参考子图的大部分节点在语料中没有出现，"
         "因此边覆盖率主要受语料限制；条件覆盖率更能反映抽取本身的召回。",
         "- 同篇共现的参考边多来自第三方论文（如把 scGPT、Geneformer 同时作为基线），衍生关系通常只在衍生方自己的论文中陈述；"
         "衍生方论文本身（scGPT、UCE、scBERT 等）大多不在空间组学语料中，这是遗漏的主因。命中的两条都来自金标准全文，摘要级来源为 0。",
         "- 抽取侧另有若干参考子图之外、但与参考节点相连的合理衍生边（如 Cell2location ← scVI、TissueNarrator ← Cell2Sentence、Loki ← OmiCLIP），"
         "说明全文抽取可以补充 VirtualCell 笔记未覆盖的空间组学方向谱系。",
         "- 参考子图由关键词规则抽取，subtype 判定和方向翻转都可能出错（尤其是一句话同时描述“沿用”和“对照”的要点），"
         "正式使用前需要人工核对 `virtualcell_lineage.tsv`。",
         "- 抽取侧的 DERIVED_FROM 绝大多数是平台/技术之间的衍生（如 seqFISH+ ← seqFISH、Slide-seqV2 ← Slide-seq），"
         "与 VirtualCell 的基础模型谱系几乎不重叠；若要正式评测方法谱系抽取，需要在扩展领域（单细胞 + 空间）语料上重做。",
         ]
    out = REPORTS / "E8_lineage.md"
    out.write_text("\n".join(L) + "\n")
    print(out, "| ref edges", len(ref), "| summary:", summ[0])


# ================================================================ 2. benchmark
def orient(outcome, x_is_head):
    """把 outcome 转成以 X 为视角：X_better / Y_better / comparable / mixed / unclear。"""
    o = outcome or "unclear"
    if o == "head_better":
        return "X_better" if x_is_head else "Y_better"
    if o == "tail_better":
        return "Y_better" if x_is_head else "X_better"
    return o


def cmd_benchmark(args):
    rel = all_relations()
    cmp_ = rel[(rel.rel == "COMPARES") & (rel.head_key != rel.tail_key)].copy()
    cmp_["outcome"] = cmp_["attrs"].map(lambda a: a.get("outcome"))
    cmp_["metric"] = cmp_["attrs"].map(lambda a: a.get("metric"))
    # 同一篇论文的同一方法对，只取最高优先级来源（金 > 银 > 摘要全量）的记录
    cmp_["pair"] = [tuple(sorted((a, b))) for a, b in zip(cmp_.head_key, cmp_.tail_key)]
    cmp_["rank"] = cmp_.src.map(SRC_RANK)
    best = cmp_.groupby(["pmid", "pair"])["rank"].transform("min")
    cmp_ = cmp_[cmp_["rank"] == best]
    # 每篇论文的 category：优先用金/银标准记录中的
    cat = cmp_.sort_values("rank").groupby("pmid").category.first().to_dict()
    cmp_["category"] = cmp_.pmid.map(cat)
    props = cmp_.groupby("pmid").proposes.apply(lambda s: set().union(*s)).to_dict()

    # 自报：提出 X 的论文中 COMPARES(X, Y) head_better（或 X 在尾且 tail_better）
    claims = []
    for r in cmp_.itertuples():
        pp = props.get(r.pmid, set())
        for x, y, xh in ((r.head_key, r.tail_key, True), (r.tail_key, r.head_key, False)):
            if x in pp and y not in pp and orient(r.outcome, xh) == "X_better":
                claims.append({"X": x, "Y": y, "Xn": r.head if xh else r.tail, "Yn": r.tail if xh else r.head,
                               "pmid": r.pmid, "src": r.src, "metric": r.metric, "evidence": r.evidence, "year": r.pub_year})
    claims = pd.DataFrame(claims)
    # 独立证据
    ind = []
    for r in cmp_.itertuples():
        pp = props.get(r.pmid, set())
        ind.append({"pair": r.pair, "pmid": r.pmid, "src": r.src, "head_key": r.head_key, "tail_key": r.tail_key, "outcome": r.outcome, "metric": r.metric,
                    "evidence": r.evidence, "category": r.category, "pp": pp, "head": r.head, "tail": r.tail})
    ind = pd.DataFrame(ind)
    by_pair = {p: g for p, g in ind.groupby("pair")}

    rows, samples = [], []
    for (x, y), g in claims.groupby(["X", "Y"]):
        ev = by_pair.get(tuple(sorted((x, y))))
        bench, third = [], []
        if ev is not None:
            for e in ev.itertuples():
                if e.pmid in set(g.pmid) or x in e.pp or y in e.pp:
                    continue
                v = orient(e.outcome, e.head_key == x)
                (bench if e.category == "Benchmark" else third).append((v, e))

        def verdict(lst):
            if not lst:
                return "无独立证据"
            c = collections.Counter(v for v, _ in lst)
            if c["X_better"] and not c["Y_better"] and c["X_better"] >= c["comparable"] + c["mixed"]:
                return "一致"
            if c["Y_better"] and not c["X_better"]:
                return "不一致"
            if c["comparable"] + c["mixed"] and not c["X_better"] and not c["Y_better"]:
                return "部分一致(持平/互有胜负)"
            if c["unclear"] == len(lst):
                return "独立结果不明确"
            return "部分一致(证据冲突)"

        vb, vt = verdict(bench), verdict(third)
        rows.append({"X": g.Xn.iat[0], "Y": g.Yn.iat[0], "自报论文数": g.pmid.nunique(), "Benchmark证据数": len(bench),
                     "Benchmark判定": vb, "第三方非Benchmark证据数": len(third), "第三方判定": vt})
        if bench or third:
            for v, e in bench + third:
                samples.append({"X(提出方)": g.Xn.iat[0], "Y": g.Yn.iat[0], "自报PMID": ",".join(sorted(set(g.pmid))[:3]),
                                "自报evidence": short(g.evidence.iat[0], 120), "独立PMID": e.pmid,
                                "独立论文类型": e.category, "独立来源": e.src, "独立结果(以X为视角)": v,
                                "独立evidence": short(e.evidence, 140)})
    res = pd.DataFrame(rows)
    samp = pd.DataFrame(samples)
    tier = lambda col: res[col].value_counts().to_dict() if len(res) else {}

    # 只看 Benchmark 论文本身：其中出现最多的方法对与结论
    bm = ind[ind.category == "Benchmark"]
    disp = {}  # key → 最常见写法
    for n, k in list(zip(cmp_["head"], cmp_.head_key)) + list(zip(cmp_["tail"], cmp_.tail_key)):
        disp.setdefault(k, collections.Counter())[n] += 1
    disp = {k: c.most_common(1)[0][0] for k, c in disp.items()}
    bm_top = (bm.assign(pn=[" vs ".join(disp[k] for k in p) for p in bm["pair"]])
              .groupby("pn").agg(论文数=("pmid", "nunique"), PMID=("pmid", lambda s: ",".join(sorted(set(s))[:4])))
              .sort_values("论文数", ascending=False).head(15).reset_index().rename(columns={"pn": "方法对"}))

    # 方法级：自报胜率（提出 X 的论文中 X 的比较结果）vs Benchmark 胜率（不提出 X 的 Benchmark 论文中 X 的比较结果）
    def outcomes(df, own):
        acc = collections.defaultdict(collections.Counter)
        for r in df.itertuples():
            for x, xh in ((r.head_key, True), (r.tail_key, False)):
                if (x in r.pp) == own:
                    acc[x][orient(r.outcome, xh)] += 1
        return acc
    own_acc = outcomes(ind, True)
    bm_acc = outcomes(bm, False)
    mrows = []
    for x, c in bm_acc.items():
        n = sum(c.values())
        if x not in own_acc or n < args.min_bench:
            continue
        o = own_acc[x]
        no = sum(o.values())
        rate_o = o["X_better"] / no
        decided = c["X_better"] + c["Y_better"]
        rate_b = c["X_better"] / n
        lab = ("一致(Benchmark中多数占优)" if c["X_better"] > c["Y_better"] else
               "不一致(Benchmark中多数落后)" if c["Y_better"] > c["X_better"] else "部分一致(持平/不明确)")
        mrows.append({"方法": disp.get(x, x), "自报比较数": no, "自报占优率": f"{rate_o:.0%}",
                      "Benchmark比较数": n, "Benchmark占优": c["X_better"], "Benchmark落后": c["Y_better"],
                      "持平/互有胜负/不明确": c["comparable"] + c["mixed"] + c["unclear"], "Benchmark占优率": f"{rate_b:.0%}",
                      "判定": lab, "Benchmark PMID": ",".join(sorted(set(bm[(bm.head_key == x) | (bm.tail_key == x)].pmid))[:4])})
    brows = []
    for x, c in bm_acc.items():
        n = sum(c.values())
        if n >= 4:
            brows.append({"方法/平台": disp.get(x, x), "Benchmark比较数": n, "占优": c["X_better"], "落后": c["Y_better"],
                          "持平/互有胜负/不明确": n - c["X_better"] - c["Y_better"],
                          "Benchmark论文数": bm[(bm.head_key == x) | (bm.tail_key == x)].pmid.nunique(),
                          "语料中有自报": "是" if x in own_acc else "否"})
    bres = pd.DataFrame(brows).sort_values("Benchmark比较数", ascending=False).head(25) if brows else pd.DataFrame()
    mres = pd.DataFrame(mrows).sort_values("Benchmark比较数", ascending=False) if mrows else pd.DataFrame()
    n_bench_papers = bm.pmid.nunique()
    src_cnt = cmp_.groupby("src").size().rename(index=SRC_NAME).to_dict()

    L = ["# E8-2 方法自报结果 vs 独立评测结果\n",
         "命令：`python scripts/eval/case_study.py benchmark`\n",
         "## 1. 定义\n",
         "- **自报**：论文 PROPOSES 方法 X，且同篇 COMPARES(X, Y) 的结果为 X 更好（X 在头且 head_better，或 X 在尾且 tail_better），Y 不是本文提出的。",
         "- **独立（Benchmark）**：category = Benchmark 的另一篇论文中 X 与 Y 的 COMPARES 结果，且该论文不提出 X 或 Y；结果统一转成以 X 为视角。",
         "- **第三方（非 Benchmark）**：其他类型、且不提出 X/Y 的论文中的 X–Y 比较，作为次级证据单独列出。",
         "- 来源合并：同一论文同一方法对，按 金标准(DeepSeek 全文) > 银标准(Claude 摘要) > 图谱(DeepSeek 摘要全量) 只取一条。",
         "- 判定：独立结果全部或多数为 X 更好 → 一致；全部为 Y 更好 → 不一致；只有持平/互有胜负 → 部分一致；正反都有 → 证据冲突。\n",
         "## 2. 数据规模\n",
         f"- 去重后的 COMPARES 边按来源：{src_cnt}；category=Benchmark 的论文中有 COMPARES 的共 {n_bench_papers} 篇。",
         f"- 自报“X 优于 Y”的方法对：{len(res)} 对（来自 {claims.pmid.nunique() if len(claims) else 0} 篇论文）。",
         f"- Benchmark 判定分布：{tier('Benchmark判定')}",
         f"- 第三方判定分布：{tier('第三方判定')}\n",
         "## 3. 有独立证据的方法对\n",
         md_table(res[(res["Benchmark证据数"] > 0) | (res["第三方非Benchmark证据数"] > 0)]),
         "\n## 4. 样例（带 PMID 和 evidence）\n",
         md_table(samp),
         f"\n## 5. 方法级汇总：自报占优率 vs Benchmark 占优率（Benchmark 中至少 {args.min_bench} 次比较）\n",
         "方法对级别几乎没有可配对的独立证据，因此再按方法汇总：自报占优率 = 提出 X 的论文中 X 的比较里“X 更好”的比例；"
         "Benchmark 占优率 = 不提出 X 的 Benchmark 论文中同一比例（对手不要求相同）。\n",
         f"判定分布：{mres['判定'].value_counts().to_dict() if len(mres) else {}}\n",
         md_table(mres),
         "\n### 5.1 Benchmark 中比较次数最多的方法/平台（≥ 4 次，不要求有自报）\n",
         "多数常被评测的方法，其提出论文不在空间组学语料中（或摘要没有写出比较结果），所以无法与自报配对。\n",
         md_table(bres),
         "\n## 6. Benchmark 论文中最常被比较的方法对\n",
         "（不要求有自报对应；用于看独立评测集中在哪些方法上。）\n",
         md_table(bm_top),
         "\n## 7. 结论与局限\n",
         "- 绝大多数自报的方法对在语料中找不到独立评测：Benchmark 论文数量少，而且摘要里通常只写总体结论，不列出两两比较。"
         "反过来，Benchmark 中被评测最多的方法（cell2location、RCTD、Tangram 等）其提出论文多不在空间组学语料中或没有被抽到 PROPOSES，"
         "因此自报与独立评测的交集很小；这是语料与抽取覆盖的结构性限制，不能据此推断自报结果整体是否得到复现。",
         "- 金标准（全文）给出的 COMPARES 远多于摘要，但只覆盖 355 篇；独立证据主要来自全文抽取，扩大全文覆盖（尤其是 Benchmark 论文的全文）是提高这一案例可用性的关键。",
         "- outcome 是 LLM 对原文措辞的归纳，指标、数据集未对齐；“一致/不一致”只表示两篇论文在同一方法对上的结论方向是否相同，不代表任何一方的结果更可信。",
         "- 方法名靠别名表归一，变体（如 Seurat v3 / Seurat）未合并时会漏配。",
         ]
    out = REPORTS / "E8_benchmark.md"
    out.write_text("\n".join(L) + "\n")
    print(out, "| pairs", len(res), tier("Benchmark判定"), tier("第三方判定"))


# ================================================================ 3. timeline
DEFAULT_ENTS = ["Visium", "MERFISH", "Xenium", "CODEX", "cell2location", "Tangram", "SpaGCN"]


def tl_key(name):
    """时间线用的匹配 key：别名归一后再去掉厂商前缀 10x / 10x Genomics / Vizgen。"""
    k = ckey(name)
    if "+" in str(name):  # MERFISH+ / seqFISH+ 是不同技术
        k += "plus"
    for p in ("10xgenomics", "10x", "vizgen", "akoya"):
        if k.startswith(p) and len(k) > len(p):
            k = k[len(p):]
    return k


def cmd_timeline(args):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator

    pe = pd.read_parquet(KG / "paper_entity.parquet",
                         columns=["pmid", "rel", "ent_type", "ent", "source", "pub_year", "category"])
    pe = pe[pe.pub_year.notna()]
    pe["pub_year"] = pe.pub_year.astype(int)
    pe = pe[pe.pub_year <= args.max_year]
    uniq = pe.ent.drop_duplicates()
    kmap = dict(zip(uniq, uniq.map(tl_key)))
    pe["k"] = pe.ent.map(kmap)
    years = list(range(int(pe.pub_year.min()), args.max_year + 1))
    ctx_types = {"AnalysisTask": "任务", "Tissue": "组织", "Disease": "疾病"}
    L = ["# E8-3 实体时间线\n",
         f"命令：`python scripts/eval/case_study.py timeline --entities {' '.join(args.entities)}`\n",
         "- 数据：`kg_spatial_v1`（tracker 弱标签 + DeepSeek 摘要全量抽取），实体按别名表归一，并去掉 10x / Vizgen / Akoya 厂商前缀；"
         "带后缀的变体（Visium HD、Xenium Prime）是不同实体，不计入。",
         "- 论文数 = 与该实体有任一论文级关系（USES_PLATFORM / USES_METHOD / PROPOSES / …）的不同 PMID 数。",
         "- 首次出现年份按 schema §5.4 排除 Review；同时给出含 Review 的年份作对照。",
         "- 共现：同一篇论文中出现的任务 / 组织 / 疾病，按年统计论文数前 3（任务合并了 tracker tags 与 DeepSeek 抽取的 PERFORMS_TASK；"
         "组织、疾病只来自 DeepSeek）。语料年份由 tracker 给出，2016 年之前的论文归在 2016。\n"]
    n_head = len(L)
    summary, counts = [], {}
    for name in args.entities:
        k = tl_key(name)
        sub = pe[pe.k == k]
        if sub.empty:
            summary.append({"实体": name, "论文数": 0, "首次出现(非Review)": "-", "首次出现(含Review)": "-",
                            "首次出现PMID": "-", "匹配到的写法": "-"})
            continue
        paps = sub.drop_duplicates("pmid")
        nr = paps[paps.category != "Review"]
        fy = int(nr.pub_year.min()) if len(nr) else None
        first_p = ",".join(nr[nr.pub_year == fy].pmid.head(3)) if fy else "-"
        per_year = paps.groupby("pub_year").pmid.nunique().reindex(years, fill_value=0)
        counts[name] = per_year
        summary.append({"实体": name, "论文数": len(paps), "首次出现(非Review)": fy or "-",
                        "首次出现(含Review)": int(paps.pub_year.min()), "首次出现PMID": first_p,
                        "匹配到的写法": "; ".join(sub.ent.value_counts().head(4).index)})
        # 年度共现
        ctx = pe[pe.pmid.isin(set(paps.pmid)) & pe.ent_type.isin(ctx_types)].drop_duplicates(["pmid", "ent_type", "k"])
        ctx = ctx[~ctx.ent.str.contains(r"^OTHER", na=False)]
        trows = []
        for y in years:
            n = int(per_year.get(y, 0))
            if n == 0:
                continue
            row = {"年份": y, "论文数": n}
            cy = ctx[ctx.pub_year == y]
            for t, zh in ctx_types.items():
                top = cy[cy.ent_type == t].groupby("ent").pmid.nunique().sort_values(ascending=False).head(3)
                row[f"{zh} top3"] = "; ".join(f"{e}({c})" for e, c in top.items()) or "-"
            trows.append(row)
        L += [f"## {name}\n", md_table(pd.DataFrame(trows)), ""]
        # 全期共现最多（相对于全语料的富集）
        tot = pe.groupby("k").pmid.nunique()
        N = pe.pmid.nunique()
        rows = []
        for t, zh in ctx_types.items():
            c = ctx[ctx.ent_type == t].groupby(["ent", "k"]).pmid.nunique().reset_index()
            if c.empty:
                continue
            c["pmid"] = c.pmid.astype(int)
            c = c[c.pmid >= 5]
            c["lift"] = (c.pmid.astype(float) / len(paps)) / (c.k.map(tot.to_dict()).astype(float) / N)
            for r in c.sort_values("lift", ascending=False).head(3).itertuples():
                rows.append({"类型": zh, "实体": r.ent, "共现论文数": r.pmid, "富集倍数(lift)": f"{r.lift:.1f}"})
        L += [f"全期富集最高的共现实体（共现论文数 ≥ 5，lift = 共现比例 / 全语料比例）：\n", md_table(pd.DataFrame(rows)), ""]
    head = ["## 汇总\n", md_table(pd.DataFrame(summary)), "",
            "### 每年论文数\n",
            md_table(pd.DataFrame(counts).T.reset_index().rename(columns={"index": "实体"})) if counts else "（无）\n", ""]
    L = L[:n_head] + head + L[n_head:]
    # 小多图：每个实体一个面板、单一颜色，共享横轴，纵轴各自缩放（数量级差异大）
    if counts:
        FIGS.mkdir(parents=True, exist_ok=True)
        n = len(counts)
        ncol = min(4, n)
        nrow = (n + ncol - 1) // ncol
        fig, axes = plt.subplots(nrow, ncol, figsize=(3.2 * ncol, 2.4 * nrow), sharex=True, squeeze=False)
        for ax, (name, s) in zip(axes.flat, counts.items()):
            ax.bar(s.index, s.values, color="#257de0", width=0.7)
            ax.set_title(f"{name} (n={int(s.sum())})", fontsize=10, color="#191919", loc="left")
            for side in ("top", "right"):
                ax.spines[side].set_visible(False)
            ax.spines["left"].set_color("#999999")
            ax.spines["bottom"].set_color("#999999")
            ax.tick_params(colors="#666666", labelsize=8)
            ax.grid(axis="y", color="#e5e5e5", linewidth=0.6)
            ax.set_axisbelow(True)
            ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        for ax in list(axes.flat)[n:]:
            ax.set_visible(False)
        fig.suptitle("Papers per year mentioning each entity (kg_spatial_v1)", fontsize=11, color="#191919", x=0.01, ha="left")
        fig.tight_layout()
        p = FIGS / "E8_timeline_counts.png"
        fig.savefig(p, dpi=150)
        L.append(f"\n![每年论文数](figures/{p.name})\n")
    L += ["\n## 局限\n",
          "- 年份来自 tracker（不是 PubMed 电子出版日期），语料的起点年份之前的论文被归入起点年，因此早期平台（如 MERFISH、CODEX）的“首次出现”受语料截断影响，只代表语料内的首次出现。",
          "- tracker 把 2016 年的 Spatial Transcriptomics（Ståhl et al., Visium 的前身）等论文标成 Visium，所以 Visium 的“首次出现”早于其 2019 年商业化，这是弱标签口径问题；"
          "MERFISH、CODEX 的早期年份同理受 tracker 标签与语料起点影响。",
          "- 计算方法（cell2location、Tangram、SpaGCN）只能来自 DeepSeek 摘要抽取，摘要中常不写所用软件，论文数显著低估；平台还有 tracker 弱标签补充，两类实体的绝对数不可直接比较。",
          f"- {args.max_year} 年之后的少量记录（语料中年份异常的论文）已排除。"]
    out = REPORTS / "E8_timeline.md"
    out.write_text("\n".join(L) + "\n")
    print(out, pd.DataFrame(summary).to_string())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("lineage")
    b = sp.add_parser("benchmark")
    b.add_argument("--min-bench", type=int, default=2, help="方法级汇总中 Benchmark 比较数下限")
    t = sp.add_parser("timeline")
    t.add_argument("--entities", nargs="+", default=DEFAULT_ENTS)
    t.add_argument("--max-year", type=int, default=2026)
    args = ap.parse_args()
    {"lineage": cmd_lineage, "benchmark": cmd_benchmark, "timeline": cmd_timeline}[args.cmd](args)


if __name__ == "__main__":
    main()
