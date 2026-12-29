"""组装知识图谱：把不同来源的"论文 → 实体"边统一成一张边表，写成 parquet，用 DuckDB 查询（PLAN.md 5.2）。

来源（--source，可以多个）
  tracker          tracker 的弱标签：technology → Platform，tags → AnalysisTask，biological_topic → Topic
  <path.jsonl>     schema v1 的 paper 记录（银标准 / DeepSeek 读摘要 / 金标准），按记录里的 annotator 记来源

边表字段
  pmid, pub_year, pub_date, category, src, rel, ent_type, ent, ent_key, evidence, confidence,
  source（tracker / 模型+prompt 版本）, evidence_level
  另有 entity_relations 表：实体之间的边（COMPARES、DERIVED_FROM），带 pmid 和年份。

归一化：实体名先查别名表 data/vocab/aliases.tsv（name<TAB>type<TAB>canonical，可以没有），
       再做 key 归一（小写、只保留字母数字）。本体映射（OLS）见 normalize.py，结果写在 data/vocab/ontology_map.tsv。

用法：python scripts/kg/build_kg.py --source tracker [annotations/deepseek_abstract/*.jsonl ...] --name kg_tracker
输出：data/kg/<name>/paper_entity.parquet、entity_relation.parquet、papers.parquet、summary.json
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data" / "corpus" / "spatial_corpus.parquet"
ALIASES = ROOT / "data" / "vocab" / "aliases.tsv"
ONTO = ROOT / "data" / "vocab" / "ontology_map.tsv"
TRACKER_MAP = {"technology": ("USES_PLATFORM", "Platform"), "tags": ("PERFORMS_TASK", "AnalysisTask"),
               "biological_topic": ("STUDIES", "Topic")}
CONF = {"high": 0.9, "medium": 0.6, "low": 0.3}
REVIEW_DROP = {"USES_METHOD", "PERFORMS_TASK", "COMPARES", "USES_DATASET"}


def key(s) -> str:
    return re.sub(r"[^a-z0-9]", "", str(s or "").lower())


def load_aliases():
    amap = {}
    for f, cols in ((ALIASES, ("name", "type", "canonical")), (ONTO, ("name", "type", "canonical"))):
        if f.exists():
            for row in csv.DictReader(open(f), delimiter="\t"):
                if row.get("canonical"):
                    amap[(row["type"], key(row["name"]))] = row["canonical"]
    return amap


def canon(amap, typ, name):
    c = amap.get((typ, key(name)), name)
    return c, key(c)


def from_tracker(corpus: pd.DataFrame, amap) -> list[dict]:
    rows = []
    for r in corpus.itertuples():
        for col, (rel, typ) in TRACKER_MAP.items():
            for x in str(getattr(r, col) or "").split(";"):
                x = x.strip()
                if not x:
                    continue
                c, k = canon(amap, typ, x)
                rows.append({"pmid": r.pmid, "rel": rel, "ent_type": typ, "ent": c, "ent_key": k,
                             "evidence": None, "confidence": None, "source": "tracker", "evidence_level": "abstract"})
    return rows


def from_jsonl(path: str, amap):
    pe, ee = [], []
    for l in open(path):
        if not l.strip():
            continue
        rec = json.loads(l)
        if rec.get("record_type") != "paper":
            continue
        a = rec.get("annotator") or {}
        source = f"{a.get('model')}|{a.get('prompt_version')}"
        ents = {e["id"]: e for e in rec.get("entities", [])}
        is_review = rec.get("category") == "Review" or rec.get("category_tracker") == "Review"
        for r in rec.get("relations", []):
            # 金标准抽检（reports/audit_gold_r2.md）：综述里"介绍/引用"的方法、任务、比较常被标成本文的使用，精度只有 58%；
            # 综述只保留 USES_PLATFORM（schema v1 允许表示"覆盖了该技术"）、STUDIES 等
            if is_review and r.get("type") in REVIEW_DROP:
                continue
            t = ents.get(r.get("tail"))
            if not t:
                continue
            c, k = canon(amap, t["type"], t.get("norm") or t.get("mention"))
            if r.get("head") == "P":
                pe.append({"pmid": rec["pmid"], "rec_category": rec.get("category"), "rel": r["type"], "ent_type": t["type"], "ent": c, "ent_key": k,
                           "evidence": r.get("evidence"), "confidence": CONF.get(r.get("confidence")),
                           "source": source, "evidence_level": rec.get("evidence_level")})
            else:
                h = ents.get(r.get("head"))
                if not h:
                    continue
                hc, hk = canon(amap, h["type"], h.get("norm") or h.get("mention"))
                ee.append({"pmid": rec["pmid"], "rel": r["type"], "head_type": h["type"], "head": hc, "head_key": hk,
                           "tail_type": t["type"], "tail": c, "tail_key": k, "attrs": json.dumps(r.get("attrs") or {}),
                           "evidence": r.get("evidence"), "confidence": CONF.get(r.get("confidence")),
                           "source": source, "evidence_level": rec.get("evidence_level")})
    return pe, ee


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", nargs="+", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--corpus", default=str(CORPUS), help="语料 parquet（扩展领域用 data/corpus/<name>_raw.parquet）")
    args = ap.parse_args()
    corpus = pd.read_parquet(args.corpus)
    for col, default in (("pub_date", None), ("category", None), ("domains", ""), ("technology", ""), ("tags", ""),
                         ("biological_topic", "")):
        if col not in corpus:
            corpus[col] = default
    amap = load_aliases()
    pe, ee = [], []
    for s in args.source:
        if s == "tracker":
            pe += from_tracker(corpus, amap)
        else:
            a, b = from_jsonl(s, amap)
            pe += a
            ee += b
    meta = corpus[["pmid", "pub_year", "pub_date", "category", "domains", "title"]]
    PE = pd.DataFrame(pe).merge(meta, on="pmid", how="left")
    if "rec_category" in PE:  # 语料没有类别时（扩展领域），用抽取记录里模型判定的类别
        PE["category"] = PE["category"].fillna(PE["rec_category"])
        PE = PE.drop(columns=["rec_category"])
    EE = pd.DataFrame(ee, columns=["pmid", "rel", "head_type", "head", "head_key", "tail_type", "tail", "tail_key",
                                   "attrs", "evidence", "confidence", "source", "evidence_level"]
                      ).merge(meta, on="pmid", how="left")
    out = ROOT / "data" / "kg" / args.name
    out.mkdir(parents=True, exist_ok=True)
    PE.to_parquet(out / "paper_entity.parquet", index=False)
    EE.to_parquet(out / "entity_relation.parquet", index=False)
    meta[meta.pmid.isin(PE.pmid)].to_parquet(out / "papers.parquet", index=False)
    con = duckdb.connect()
    summ = {
        "sources": args.source,
        "n_papers": int(PE.pmid.nunique()),
        "n_paper_entity_edges": int(len(PE)),
        "n_entity_relations": int(len(EE)),
        "entities_by_type": con.sql(f"select ent_type, count(distinct ent_key) n from '{out}/paper_entity.parquet' "
                                    "group by 1 order by 2 desc").df().set_index("ent_type")["n"].to_dict(),
        "edges_by_rel": PE["rel"].value_counts().to_dict(),
    }
    (out / "summary.json").write_text(json.dumps(summ, ensure_ascii=False, indent=2))
    print(json.dumps(summ, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
