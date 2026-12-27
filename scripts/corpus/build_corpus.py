"""合并 pubmed-spatial-tracker 的三个领域，按 PMID 去重，并从 PubMed 补全发表日期。

输入（只读）：/home/zf-li23/pubmed-spatial-tracker/data/{domain}/articles.csv 和 annotated_articles.csv
输出：
  data/corpus/spatial_corpus.parquet   去重后的语料（每个 PMID 一行）
  data/corpus/spatial_corpus_summary.json
  data/cache/esummary/*.json           PubMed esummary 原始返回（可断点续跑）

用法：python scripts/corpus/build_corpus.py [--no-dates]
"""
from __future__ import annotations

import argparse
import json
import re
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
TRACKER = Path("/home/zf-li23/pubmed-spatial-tracker/data")
DOMAINS = ["transcriptomics", "proteomics", "multiomics"]
OUT_DIR = ROOT / "data" / "corpus"
CACHE_DIR = ROOT / "data" / "cache" / "esummary"
ESUMMARY = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
RELEVANCE_RANK = {"core": 0, "applied": 1, "peripheral": 2}
MULTI_COLS = ["tags", "technology", "biological_topic", "modalities", "mesh_terms", "keywords"]
MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def split_multi(s) -> list[str]:
    if not isinstance(s, str) or not s.strip():
        return []
    return [x.strip() for x in s.split(";") if x.strip()]


def load_domain(dom: str) -> pd.DataFrame:
    art = pd.read_csv(TRACKER / dom / "articles.csv", dtype=str)
    ann = pd.read_csv(TRACKER / dom / "annotated_articles.csv", dtype=str)
    keep = [c for c in ann.columns if c not in ("title", "doi", "pub_year", "journal")]
    df = art.merge(ann[keep], on="pmid", how="left")
    df["domain"] = dom
    return df


def merge_group(g: pd.DataFrame) -> dict:
    first = g.iloc[0]
    rec = {c: first[c] for c in ["pmid", "doi", "title", "abstract", "pub_year", "journal"]}
    rec["domains"] = ";".join(sorted(set(g["domain"])))
    # 类别：多个领域标得不一致时，取第一个领域（按 DOMAINS 的顺序）的类别，并记录全部类别
    cats = [c for c in g["category"].dropna().tolist()]
    rec["category"] = cats[0] if cats else None
    rec["category_all"] = ";".join(sorted(set(cats)))
    for col in MULTI_COLS:
        vals = []
        for v in g[col].dropna() if col in g else []:
            for x in split_multi(v):
                if x not in vals:
                    vals.append(x)
        rec[col] = ";".join(vals)
    for col in ["has_new_data", "has_code", "is_preprint"]:
        rec[col] = bool((g[col].fillna("False") == "True").any())
    rels = [r for r in g.get("relevance", pd.Series(dtype=str)).dropna() if r in RELEVANCE_RANK]
    rec["relevance"] = min(rels, key=RELEVANCE_RANK.get) if rels else None  # 取最相关的一级
    return rec


def parse_pubmed_date(s: str):
    """把 PubMed 的日期字符串（如 '2026 Mar 5'、'2025 Dec'、'2024/11/02 00:00'）解析成 date。"""
    if not s:
        return None
    s = s.strip()
    m = re.match(r"(\d{4})/(\d{2})/(\d{2})", s)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3]))
    m = re.match(r"(\d{4})(?:\s+([A-Za-z]{3})[a-z]*(?:-[A-Za-z]+)?)?(?:\s+(\d{1,2}))?", s)
    if not m:
        return None
    y = int(m[1])
    mon = MONTHS.get((m[2] or "").lower(), 1)
    d = int(m[3]) if m[3] else 1
    try:
        return date(y, mon, d)
    except ValueError:
        return date(y, mon, 1)


def fetch_esummary(pmids: list[str], batch: int = 200) -> dict:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    out = {}
    todo = []
    for p in pmids:
        f = CACHE_DIR / f"{p}.json"
        if f.exists():
            out[p] = json.loads(f.read_text())
        else:
            todo.append(p)
    print(f"esummary：缓存命中 {len(out)}，待获取 {len(todo)}")
    for i in range(0, len(todo), batch):
        ids = todo[i:i + batch]
        for attempt in range(5):
            try:
                r = requests.post(ESUMMARY, data={"db": "pubmed", "id": ",".join(ids), "retmode": "json"},
                                  timeout=60)
                r.raise_for_status()
                res = r.json()["result"]
                break
            except Exception as e:  # 网络错误或限流：退避重试
                print(f"  批次 {i} 第 {attempt + 1} 次失败：{e}")
                time.sleep(2 ** attempt)
        else:
            print(f"  批次 {i} 放弃，下次运行会重试")
            continue
        for p in ids:
            if p in res:
                (CACHE_DIR / f"{p}.json").write_text(json.dumps(res[p]))
                out[p] = res[p]
        time.sleep(0.4)  # 没有 NCBI key 时限速 3 次/秒
        if (i // batch) % 10 == 0:
            print(f"  已获取 {min(i + batch, len(todo))}/{len(todo)}")
    return out


def date_fields(es: dict) -> dict:
    pubdate = parse_pubmed_date(es.get("pubdate", ""))
    epubdate = parse_pubmed_date(es.get("epubdate", ""))
    entrez = None
    for h in es.get("history", []):
        if h.get("pubstatus") == "entrez":
            entrez = parse_pubmed_date(h.get("date", ""))
    cands = [d for d in (pubdate, epubdate) if d]
    earliest = min(cands) if cands else entrez
    return {
        "pubdate_raw": es.get("pubdate", ""),
        "epubdate_raw": es.get("epubdate", ""),
        "entrez_date": entrez.isoformat() if entrez else None,
        # 默认的发表日期 = 出版日期和电子出版日期中较早的一个（PLAN.md §10）
        "pub_date": earliest.isoformat() if earliest else None,
        "pubtype": ";".join(es.get("pubtype", [])),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-dates", action="store_true", help="跳过 PubMed 日期补全")
    args = ap.parse_args()

    raw = pd.concat([load_domain(d) for d in DOMAINS], ignore_index=True)
    raw["domain"] = pd.Categorical(raw["domain"], DOMAINS, ordered=True)
    raw = raw.sort_values(["pmid", "domain"])
    recs = [merge_group(g) for _, g in raw.groupby("pmid", sort=False)]
    df = pd.DataFrame(recs)
    df["pub_year"] = pd.to_numeric(df["pub_year"], errors="coerce").astype("Int64")
    df["has_abstract"] = df["abstract"].fillna("").str.len() > 50
    print(f"合并前 {len(raw)} 行，去重后 {len(df)} 篇")

    if not args.no_dates:
        es = fetch_esummary(df["pmid"].tolist())
        dates = pd.DataFrame([{"pmid": p, **date_fields(es[p])} for p in df["pmid"] if p in es])
        df = df.merge(dates, on="pmid", how="left")
        # 若 PubMed 没有日期，退回到 tracker 的年份（记为该年 1 月 1 日）
        miss = df["pub_date"].isna() & df["pub_year"].notna()
        df.loc[miss, "pub_date"] = df.loc[miss, "pub_year"].astype(str) + "-01-01"
        df["pub_date_source"] = "pubmed"
        df.loc[miss, "pub_date_source"] = "tracker_year"

    # 预印本和正式版合并（schema v1 §5.4）：标题归一化后相同、或 DOI 相同的记录视为同一项工作。
    # 不删除行，只加 work_id（组内最早发表的那篇的 PMID）和 work_date（组内最早日期）；
    # 前沿预测按 work 计"首次出现"，避免同一项工作被算两次。
    df["title_key"] = df["title"].fillna("").str.lower().str.replace(r"[^a-z0-9]", "", regex=True)
    parent = {p: p for p in df["pmid"]}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for col in ("title_key", "doi"):
        for _, g in df[df[col].fillna("").str.len() > 20 if col == "title_key" else df[col].notna()].groupby(col):
            ps = g["pmid"].tolist()
            for p in ps[1:]:
                parent[find(p)] = find(ps[0])
    df["work_root"] = df["pmid"].map(find)
    date_col = "pub_date" if "pub_date" in df else "pub_year"
    first = df.sort_values(date_col).groupby("work_root").agg(work_id=("pmid", "first"), work_date=(date_col, "first"))
    df = df.merge(first, left_on="work_root", right_index=True).drop(columns=["work_root", "title_key"])
    print(f"预印本/正式版合并：{len(df)} 篇 → {df['work_id'].nunique()} 项工作")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT_DIR / "spatial_corpus.parquet", index=False)

    summary = {
        "n_papers": int(len(df)),
        "n_with_abstract": int(df["has_abstract"].sum()),
        "by_domain_combo": df["domains"].value_counts().to_dict(),
        "by_category": df["category"].value_counts(dropna=False).to_dict(),
        "by_year": {str(k): int(v) for k, v in df["pub_year"].value_counts().sort_index().items()},
        "by_relevance": df["relevance"].value_counts(dropna=False).to_dict(),
    }
    if "pub_date" in df:
        d = pd.to_datetime(df["pub_date"], errors="coerce")
        summary["n_pub_date_from_pubmed"] = int((df["pub_date_source"] == "pubmed").sum())
        # Claude 知识截止 2026-06：之后发表的论文是泄漏探针的"干净组"
        summary["n_after_2026_07_01"] = int((d >= "2026-07-01").sum())
        summary["n_2026_h1"] = int(((d >= "2026-01-01") & (d < "2026-07-01")).sum())
        summary["year_mismatch_vs_tracker"] = int((d.dt.year != df["pub_year"]).sum())
    (OUT_DIR / "spatial_corpus_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, default=str))
    print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
