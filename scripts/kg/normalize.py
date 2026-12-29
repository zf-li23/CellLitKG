"""实体归一化（PLAN.md 5.1）。

1. 别名表 data/vocab/aliases.tsv（name, type, canonical）
   - 铜标准（领域级）的 Method / Platform：canonical = norm；mention 和 attrs.aliases 是别名；
   - tracker 的平台名，比如 "IMC / Hyperion"：按 " / " 拆开，每一部分都是别名；
   - key（小写、只留字母和数字）相同的名称合并到同一个 canonical（取出现次数最多的写法）。
2. 本体映射 data/vocab/ontology_map.tsv（name, type, canonical, ontology_id, match）
   - 从所有 paper 标注里收集 Tissue / Disease 名称，查 EBI OLS4：
     Tissue → UBERON（找不到再查 PO），Disease → MONDO。先精确匹配标签和同义词，再退回到排名第一的结果（记 match=fuzzy）。
   - 查询结果缓存在 data/cache/ols/。

用法：python scripts/kg/normalize.py --annotations annotations/silver/silver_v1.jsonl annotations/deepseek_abstract/*.jsonl
"""
from __future__ import annotations

import argparse
import collections
import csv
import glob
import hashlib
import json
import re
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
VOCAB = ROOT / "data" / "vocab"
CACHE = ROOT / "data" / "cache" / "ols"
MIN_COUNT = 1
CORPUS = ROOT / "data" / "corpus" / "spatial_corpus.parquet"
OLS = "https://www.ebi.ac.uk/ols4/api/search"
UA = {"User-Agent": "CellLitKG-research-script/0.1"}
TARGET = {"Tissue": ["uberon", "po"], "Disease": ["mondo"]}


def key(s):
    return re.sub(r"[^a-z0-9]", "", str(s or "").lower())


def build_aliases():
    names = collections.defaultdict(collections.Counter)  # (type, key) -> 写法计数
    links = []  # (type, alias, canonical)
    for f in glob.glob(str(ROOT / "annotations/bronze/domain/*.jsonl")):
        for l in open(f):
            if not l.strip():
                continue
            for e in json.loads(l).get("entities", []):
                if e.get("type") not in ("Method", "Platform") or (e.get("attrs") or {}).get("stub"):
                    continue
                c = e.get("norm") or e.get("mention")
                names[(e["type"], key(c))][c] += 1
                for a in [e.get("mention")] + list((e.get("attrs") or {}).get("aliases") or []):
                    if a and key(a) != key(c):
                        links.append((e["type"], a, c))
    corpus = pd.read_parquet(CORPUS, columns=["technology"])
    for t in corpus["technology"].dropna():
        for x in t.split(";"):
            x = x.strip()
            if not x:
                continue
            names[("Platform", key(x))][x] += 1
            if " / " in x:
                for part in x.split(" / "):
                    links.append(("Platform", part.strip(), x))
    canon = {k: v.most_common(1)[0][0] for k, v in names.items()}
    rows = {}
    for (typ, k), c in canon.items():
        for w in names[(typ, k)]:
            rows[(typ, key(w))] = (w, typ, c)
    for typ, a, c in links:
        cc = canon.get((typ, key(c)), c)
        rows.setdefault((typ, key(a)), (a, typ, cc))
    # tracker 的复合平台名（"IMC / Hyperion"）优先作为规范名：拆出来的部分及其已有的别名都改指向它
    for t in corpus["technology"].dropna():
        for x in t.split(";"):
            x = x.strip()
            if " / " not in x:
                continue
            for part in (p.strip() for p in x.split(" / ")):
                for k2, (w, typ, c) in list(rows.items()):
                    if typ == "Platform" and (key(c) == key(part) or k2 == ("Platform", key(part))):
                        rows[k2] = (w, typ, x)
                rows[("Platform", key(part))] = (part, "Platform", x)
    VOCAB.mkdir(parents=True, exist_ok=True)
    with open(VOCAB / "aliases.tsv", "w", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["name", "type", "canonical"])
        for r in sorted(rows.values(), key=lambda r: (r[1], r[2].lower(), r[0])):
            w.writerow(r)
    print(f"别名表：{len(rows)} 条，canonical {len(set((r[1], r[2]) for r in rows.values()))} 个")


def ols_search(q, ontology):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / (hashlib.sha1(f"{ontology}|{q}".encode()).hexdigest() + ".json")
    if f.exists():
        return json.loads(f.read_text())
    params = {"q": q, "ontology": ontology, "rows": 5, "fieldList": "label,obo_id,synonym,exact_synonyms",
              "queryFields": "label,synonym"}
    for attempt in range(4):
        try:
            r = requests.get(OLS, params=params, headers=UA, timeout=30)
            r.raise_for_status()
            docs = r.json().get("response", {}).get("docs", [])
            f.write_text(json.dumps(docs))
            time.sleep(0.15)
            return docs
        except Exception as e:
            print(f"  OLS 失败（{q}，第 {attempt + 1} 次）：{e}")
            time.sleep(2 ** attempt)
    return []


def map_ontology(paths):
    want = collections.Counter()
    for p in paths:
        for f in glob.glob(p):
            for l in open(f):
                if not l.strip():
                    continue
                for e in json.loads(l).get("entities", []):
                    if e.get("type") in TARGET:
                        want[(e["type"], (e.get("norm") or e.get("mention") or "").strip())] += 1
    rows = []
    for (typ, name), cnt in want.most_common():
        if not name:
            continue
        if cnt < MIN_COUNT:  # 长尾名称不查 OLS（全量 4k+ 个名称、OLS 约 40 次/分钟），保留原名
            rows.append({"name": name, "type": typ, "canonical": name, "ontology_id": None, "ontology_label": None,
                         "match": "skipped_rare"})
            continue
        hit = None
        for ont in TARGET[typ]:
            docs = ols_search(name, ont)
            for d in docs:
                syns = [d.get("label", "")] + list(d.get("synonym", []) or []) + list(d.get("exact_synonyms", []) or [])
                if any(key(s) == key(name) for s in syns):
                    hit = (d["label"], d.get("obo_id"), "exact")
                    break
            if hit:
                break
            if docs and not hit:
                hit = hit or (docs[0]["label"], docs[0].get("obo_id"), "fuzzy")
        if hit:
            rows.append({"name": name, "type": typ, "canonical": hit[0] if hit[2] == "exact" else name,
                         "ontology_id": hit[1], "ontology_label": hit[0], "match": hit[2]})
        else:
            rows.append({"name": name, "type": typ, "canonical": name, "ontology_id": None, "ontology_label": None,
                         "match": "none"})
    D = pd.DataFrame(rows)
    VOCAB.mkdir(parents=True, exist_ok=True)
    D.to_csv(VOCAB / "ontology_map.tsv", sep="\t", index=False)
    if len(D):
        print("本体映射：", D.groupby(["type", "match"]).size().to_dict())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--annotations", nargs="*", default=[])
    ap.add_argument("--skip-ols", action="store_true")
    ap.add_argument("--min-count", type=int, default=3, help="出现次数低于此值的组织/疾病名不查 OLS")
    a = ap.parse_args()
    global MIN_COUNT
    MIN_COUNT = a.min_count
    build_aliases()
    if not a.skip_ols and a.annotations:
        map_ontology(a.annotations)


if __name__ == "__main__":
    main()
