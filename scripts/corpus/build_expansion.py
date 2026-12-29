"""扩展领域（单细胞 + 空间 + ATAC，E6 规模化）的语料整理和 DeepSeek 抽取输入。

输入：data/corpus/sc_spatial_atac_raw.parquet（fetch_pubmed.py 产出；列 pmid, doi, title, abstract, pub_year,
      journal, mesh_terms, keywords, pubtypes）和空间组学语料 data/corpus/spatial_corpus.parquet。

处理：
  1. 去掉没有摘要的论文、勘误/撤稿声明/社论/评论/信件等非研究类条目（--keep-commentary 保留）；
  2. 去掉与空间组学语料重复的论文（PMID、DOI 或归一化标题相同），保证两个领域不重叠；
  3. 用 pubtypes（辅以期刊名和标题关键词）推出粗类别，取值与 tracker 的 category 对齐：
     Research / Technology / Review / Benchmark / Data Resource / Protocol；无法判断的写 Research。
     category_source 字段标明来源：pubtype / journal / title / default（均为规则推断），
     抽取完成后可用 --refine-from 把 default 的类别替换成模型判定的类别（来源记为 llm）；
  4. 预印本和正式版合并：与 build_corpus.py 相同的规则（归一化标题或 DOI 相同）生成 work_id / work_date；
  5. --since YEAR 只保留 pub_year >= YEAR 的论文（负责人只跑子集时用）。

输出（<prefix> 默认 expansion，带 --since 时为 expansion_since<YEAR>）：
  data/corpus/<prefix>_corpus.parquet        build_kg.py / forecast.py 的 --corpus（pmid, title, abstract, pub_year,
                                             pub_date, category, category_source, domains, work_id, work_date, ...）
  data/corpus/<prefix>_extract_input.jsonl   extract.py 的 --input（格式同 RUNBOOK §2 的 spatial_extract_input）
  data/corpus/<prefix>_summary.json          各步过滤数量、类别分布、年份分布
  data/corpus/combined_corpus.parquet        （--write-combined）空间组学 + 扩展领域的并集，domain_src 区分来源，
                                             用于"加入单细胞文献能否提升空间组学预测"的迁移实验

用法：
  python scripts/corpus/build_expansion.py                       # 全部年份
  python scripts/corpus/build_expansion.py --since 2023          # 只取 2023 年以后
  python scripts/corpus/build_expansion.py --write-combined
  python scripts/corpus/build_expansion.py --refine-from annotations/deepseek_abstract/expansion_extract-v2-none.jsonl
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "corpus" / "sc_spatial_atac_raw.parquet"
SPATIAL = ROOT / "data" / "corpus" / "spatial_corpus.parquet"
OUT_DIR = ROOT / "data" / "corpus"

# 非研究类条目：默认丢弃（没有可抽取的方法/数据内容）
DROP_PUBTYPES = {"Published Erratum", "Retraction of Publication", "Retraction Notice", "Expression of Concern",
                 "Editorial", "Comment", "Letter", "News", "Interview", "Biography", "Portrait", "Congress",
                 "Lecture", "Introductory Journal Article"}
REVIEW_PUBTYPES = {"Review", "Systematic Review", "Meta-Analysis", "Scoping Review", "Narrative Review"}
PROTOCOL_PUBTYPES = {"Video-Audio Media", "Clinical Trial Protocol"}
DATA_PUBTYPES = {"Dataset"}
PROTOCOL_JOURNAL = re.compile(r"protoc|methods mol biol|bio-protocol|j vis exp|journal of visualized experiments|"
                              r"methods in molecular biology|current protocols", re.I)
DATA_JOURNAL = re.compile(r"^scientific data$|^sci data$|^database|gigascience|data in brief|nucleic acids res.*database",
                          re.I)
BENCH_TITLE = re.compile(r"\bbenchmark", re.I)
DATA_TITLE = re.compile(r"\b(atlas|database|data ?base|data resource|web ?server|portal)\b", re.I)
TECH_TITLE = re.compile(r"\b(a|an) (novel |new |scalable |fast |efficient |unified |flexible |deep[- ]learning |"
                        r"computational |statistical |probabilistic |graph[- ]based |generative )*"
                        r"(method|framework|tool|toolkit|algorithm|pipeline|package|platform|approach|model) (for|to|that|enabling)\b",
                        re.I)


def norm_key(s) -> str:
    return re.sub(r"[^a-z0-9]", "", str(s or "").lower())


def norm_doi(s) -> str:
    s = str(s or "").strip().lower()
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", s)


def split_pt(s) -> set[str]:
    return {x.strip() for x in str(s or "").split(";") if x.strip()}


def infer_category(pubtypes: set[str], journal: str, title: str) -> tuple[str, str]:
    """返回 (类别, 来源)。顺序：pubtype 明确的类别优先，其次期刊名，再次标题关键词，最后默认 Research。"""
    if pubtypes & REVIEW_PUBTYPES:
        return "Review", "pubtype"
    if pubtypes & DATA_PUBTYPES:
        return "Data Resource", "pubtype"
    if pubtypes & PROTOCOL_PUBTYPES:
        return "Protocol", "pubtype"
    j = str(journal or "")
    if PROTOCOL_JOURNAL.search(j):
        return "Protocol", "journal"
    if DATA_JOURNAL.search(j):
        return "Data Resource", "journal"
    t = str(title or "")
    if BENCH_TITLE.search(t):
        return "Benchmark", "title"
    if TECH_TITLE.search(t):
        return "Technology", "title"
    if DATA_TITLE.search(t) and not re.search(r"reveal|identif|uncover", t, re.I):
        return "Data Resource", "title"
    return "Research", "default"


def assign_work(df: pd.DataFrame) -> pd.DataFrame:
    """与 build_corpus.py 一致：归一化标题（>20 字符）或 DOI 相同的记录视为同一项工作。"""
    df = df.copy()
    df["title_key"] = df["title"].map(norm_key)
    df["doi_key"] = df["doi"].map(norm_doi).replace("", None)
    parent = {p: p for p in df["pmid"]}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for col, mask in (("title_key", df["title_key"].str.len() > 20), ("doi_key", df["doi_key"].notna())):
        for _, g in df[mask].groupby(col):
            ps = g["pmid"].tolist()
            for p in ps[1:]:
                parent[find(p)] = find(ps[0])
    df["work_root"] = df["pmid"].map(find)
    df["_d"] = df["pub_date"].fillna(df["pub_year"].astype(str) + "-12-31")
    first = df.sort_values("_d").groupby("work_root").agg(work_id=("pmid", "first"), work_date=("_d", "first"))
    return df.merge(first, left_on="work_root", right_index=True).drop(columns=["work_root", "title_key", "doi_key", "_d"])


def refine(prefix: str, extract_paths: list[str]):
    """把 category_source=default 的类别替换成抽取记录里模型判定的类别。"""
    path = OUT_DIR / f"{prefix}_corpus.parquet"
    df = pd.read_parquet(path)
    llm = {}
    for p in extract_paths:
        for l in open(p):
            if l.strip():
                r = json.loads(l)
                if r.get("record_type") == "paper" and r.get("category"):
                    llm[str(r["pmid"])] = r["category"]
    m = (df["category_source"] == "default") & df["pmid"].isin(llm)
    df.loc[m, "category"] = df.loc[m, "pmid"].map(llm)
    df.loc[m, "category_source"] = "llm"
    df.to_parquet(path, index=False)
    print(f"{path.name}：{int(m.sum())} 篇 default 类别替换为模型判定；类别分布\n{df.category.value_counts().to_string()}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", default=str(RAW))
    ap.add_argument("--spatial", default=str(SPATIAL))
    ap.add_argument("--since", type=int, default=None, help="只保留 pub_year >= SINCE 的论文")
    ap.add_argument("--prefix", default=None, help="输出文件前缀（默认 expansion 或 expansion_since<YEAR>）")
    ap.add_argument("--keep-commentary", action="store_true", help="保留社论/评论/信件等（类别记为 Review）")
    ap.add_argument("--keep-overlap", action="store_true", help="不去掉与空间组学语料重复的论文")
    ap.add_argument("--write-combined", action="store_true", help="另写空间组学 + 扩展领域的并集语料")
    ap.add_argument("--refine-from", nargs="+", default=None, help="抽取完成后用模型类别替换 default 类别（不重建语料）")
    args = ap.parse_args()
    prefix = args.prefix or ("expansion" if args.since is None else f"expansion_since{args.since}")
    if args.refine_from:
        refine(prefix, args.refine_from)
        return

    raw = pd.read_parquet(args.raw)
    raw["pmid"] = raw["pmid"].astype(str)
    steps = {"raw": len(raw)}
    raw = raw.drop_duplicates("pmid")
    steps["dedup_pmid"] = len(raw)
    raw = raw[raw["abstract"].fillna("").str.strip().str.len() >= 50]
    steps["has_abstract"] = len(raw)
    pts = raw["pubtypes"].map(split_pt)
    # 规则：含勘误/撤稿声明/社论/评论/信件等 pubtype 的条目丢弃（"Journal Article; Comment" 这类评论文章同样丢）
    is_comm = pts.map(lambda s: bool(s & DROP_PUBTYPES))
    if not args.keep_commentary:
        raw = raw[~is_comm]
    steps["drop_commentary"] = len(raw)

    sp = pd.read_parquet(args.spatial, columns=["pmid", "doi", "title"])
    sp_pmid = set(sp["pmid"].astype(str))
    sp_doi = set(sp["doi"].map(norm_doi)) - {""}
    sp_title = set(k for k in sp["title"].map(norm_key) if len(k) > 20)
    ov = (raw["pmid"].isin(sp_pmid) | raw["doi"].map(norm_doi).isin(sp_doi)
          | raw["title"].map(norm_key).isin(sp_title))
    steps["overlap_with_spatial"] = int(ov.sum())
    if not args.keep_overlap:
        raw = raw[~ov]
    steps["after_overlap_removal"] = len(raw)
    if args.since is not None:
        raw = raw[raw["pub_year"] >= args.since]
    steps["after_since"] = len(raw)

    df = raw.copy()
    pts = df["pubtypes"].map(split_pt)
    cs = [infer_category(p, j, t) for p, j, t in zip(pts, df["journal"], df["title"])]
    df["category"] = [c for c, _ in cs]
    df["category_source"] = [s for _, s in cs]
    if args.keep_commentary:
        df.loc[is_comm.reindex(df.index, fill_value=False), ["category", "category_source"]] = ["Review", "pubtype"]
    df["is_preprint"] = pts.map(lambda s: "Preprint" in s)
    df["has_abstract"] = True
    df["pub_date"] = None  # esearch/efetch 只给了年份；forecast 按 work_date 的年份计
    df["domains"] = "sc_spatial_atac"
    df["pub_year"] = df["pub_year"].astype("Int64")
    df = assign_work(df)
    df["work_date"] = df["work_date"].astype(str).str[:4]  # 只有年份，避免伪造月日
    df["mesh_terms"] = df["mesh_terms"].fillna("").str.replace("; ", ";")
    df["keywords"] = df["keywords"].fillna("").str.replace("; ", ";")
    cols = ["pmid", "doi", "title", "abstract", "pub_year", "pub_date", "journal", "domains", "category",
            "category_source", "pubtypes", "mesh_terms", "keywords", "is_preprint", "has_abstract", "work_id", "work_date"]
    df = df[cols].sort_values(["pub_year", "pmid"]).reset_index(drop=True)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    corpus_path = OUT_DIR / f"{prefix}_corpus.parquet"
    df.to_parquet(corpus_path, index=False)
    inp_path = OUT_DIR / f"{prefix}_extract_input.jsonl"
    with open(inp_path, "w") as f:
        for r in df.itertuples():
            f.write(json.dumps({"pmid": r.pmid, "title": r.title, "abstract": r.abstract,
                                "pub_year": int(r.pub_year) if pd.notna(r.pub_year) else None,
                                "pub_date": r.pub_date, "doi": r.doi if isinstance(r.doi, str) and r.doi else None,
                                "category_tracker": None}, ensure_ascii=False) + "\n")
    # 粗估输入 token（英文约 4 字符/token），供成本估算参考
    chars = (df["title"].fillna("").str.len() + df["abstract"].str.len())
    summary = {
        "prefix": prefix, "since": args.since, "steps": steps, "n_papers": len(df), "n_works": int(df["work_id"].nunique()),
        "n_preprints": int(df["is_preprint"].sum()),
        "category": df["category"].value_counts().to_dict(),
        "category_source": df["category_source"].value_counts().to_dict(),
        "by_year": {int(k): int(v) for k, v in df["pub_year"].value_counts().sort_index().items()},
        "mean_abstract_chars": round(float(chars.mean()), 1),
        "approx_input_tokens_per_paper": round(float(chars.mean()) / 4, 1),
    }
    (OUT_DIR / f"{prefix}_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"→ {corpus_path}\n→ {inp_path}")

    if args.write_combined:
        spf = pd.read_parquet(args.spatial)
        common = ["pmid", "doi", "title", "abstract", "pub_year", "pub_date", "journal", "domains", "category",
                  "is_preprint", "has_abstract", "work_id", "work_date"]
        a = spf[common].assign(domain_src="spatial", category_source="tracker")
        b = df[common + ["category_source"]].assign(domain_src="expansion")
        comb = pd.concat([a, b], ignore_index=True)
        comb["pub_year"] = comb["pub_year"].astype("Int64")
        comb.to_parquet(OUT_DIR / "combined_corpus.parquet", index=False)
        print(f"→ {OUT_DIR / 'combined_corpus.parquet'}（{len(comb)} 篇：空间 {len(a)} + 扩展 {len(b)}）")


if __name__ == "__main__":
    main()
