"""核实铜标准（领域级）：论文条目是否真实存在，方法和平台在语料中出现的情况（实验 E1 的编造率）。

对每个论文条目：
  1. 有 DOI：查 Crossref，看 DOI 是否存在、题名是否一致；
  2. 按题名查 PubMed（esearch [ti]，再 esummary 比对题名）；
  3. 对照本地语料（spatial_corpus）的题名做模糊匹配。
判定：
  exists          找到题名高度一致（token_set_ratio ≥ 90）的记录，且年份相差不超过 1 年，DOI（如果给了）也一致
  metadata_wrong  找到了这篇论文，但 DOI 错误或年份相差超过 1 年
  not_found       三个来源都找不到（视为编造）
对每个 Method / Platform 实体：统计在语料中出现的论文数和最早年份，和铜标准声称的年份对比。

输出：
  annotations/bronze/verify/papers_verified.jsonl
  annotations/bronze/verify/entities_in_corpus.jsonl
  reports/bronze_verify.md
外部请求带缓存（data/cache/verify/），可以断点续跑。不发送任何个人信息。

用法：python scripts/bronze/verify_inventory.py
"""
from __future__ import annotations

import glob
import hashlib
import json
import re
import time
from pathlib import Path

import pandas as pd
import requests
from rapidfuzz import fuzz, process

ROOT = Path(__file__).resolve().parents[2]
BRONZE_GLOB = str(ROOT / "annotations" / "bronze" / "domain" / "*.jsonl")
CORPUS = ROOT / "data" / "corpus" / "spatial_corpus.parquet"
OUT = ROOT / "annotations" / "bronze" / "verify"
CACHE = ROOT / "data" / "cache" / "verify"
REPORT = ROOT / "reports" / "bronze_verify.md"
UA = {"User-Agent": "CellLitKG-research-script/0.1"}
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"


def cached_get(url, params=None, sleep=0.4):
    CACHE.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1((url + json.dumps(params, sort_keys=True)).encode()).hexdigest()
    f = CACHE / f"{key}.json"
    if f.exists():
        return json.loads(f.read_text())
    for attempt in range(4):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=30)
            if r.status_code == 404:
                data = {"_status": 404}
                break
            r.raise_for_status()
            data = r.json()
            break
        except Exception as e:
            print(f"  请求失败（第 {attempt + 1} 次）：{url} {e}")
            time.sleep(2 ** attempt)
    else:
        return None  # 不缓存失败，下次重试
    f.write_text(json.dumps(data))
    time.sleep(sleep)
    return data


def norm_title(t: str) -> str:
    return re.sub(r"[^a-z0-9 ]", " ", (t or "").lower()).strip()


def check_crossref(doi: str):
    d = cached_get(f"https://api.crossref.org/works/{requests.utils.quote(doi)}")
    if not d or d.get("_status") == 404 or "message" not in d:
        return None
    m = d["message"]
    title = (m.get("title") or [""])[0]
    year = None
    for k in ("published-print", "published-online", "issued", "created"):
        if m.get(k, {}).get("date-parts"):
            year = m[k]["date-parts"][0][0]
            break
    return {"title": title, "year": year, "doi": m.get("DOI", doi).lower()}


def check_pubmed(title: str):
    q = re.sub(r"[\[\]()\"]", " ", title)
    s = cached_get(f"{EUTILS}/esearch.fcgi", {"db": "pubmed", "term": f"{q}[ti]", "retmode": "json", "retmax": 5})
    ids = (s or {}).get("esearchresult", {}).get("idlist", [])
    if not ids:
        return None
    es = cached_get(f"{EUTILS}/esummary.fcgi", {"db": "pubmed", "id": ",".join(ids), "retmode": "json"})
    best = None
    for p in ids:
        r = (es or {}).get("result", {}).get(p)
        if not r:
            continue
        score = fuzz.token_set_ratio(norm_title(title), norm_title(r.get("title", "")))
        doi = next((a["value"].lower() for a in r.get("articleids", []) if a.get("idtype") == "doi"), None)
        year = int(r["pubdate"][:4]) if r.get("pubdate", "")[:4].isdigit() else None
        if not best or score > best["score"]:
            best = {"pmid": p, "title": r.get("title"), "year": year, "doi": doi, "score": score}
    return best


def main():
    corpus = pd.read_parquet(CORPUS, columns=["pmid", "title", "abstract", "pub_year", "doi"])
    corpus_titles = corpus["title"].fillna("").map(norm_title).tolist()

    papers, entities = [], []
    for f in sorted(glob.glob(BRONZE_GLOB)):
        for line in open(f):
            if not line.strip():
                continue
            rec = json.loads(line)
            for p in rec.get("papers", []):
                papers.append({**p, "file": Path(f).name, "scope": rec.get("scope")})
            for e in rec.get("entities", []):
                if e.get("type") in ("Method", "Platform"):
                    entities.append({**e, "file": Path(f).name})
    print(f"论文条目 {len(papers)}，Method/Platform 实体 {len(entities)}")

    OUT.mkdir(parents=True, exist_ok=True)
    out = []
    for k, p in enumerate(papers):
        title, year = p.get("title") or "", p.get("year")
        doi = (p.get("doi") or "").lower().strip() or None
        res = {"title": title, "year": year, "doi": doi, "self_confidence": p.get("self_confidence"),
               "kind": p.get("kind"), "file": p["file"], "scope": p["scope"]}
        # 本地语料
        m = process.extractOne(norm_title(title), corpus_titles, scorer=fuzz.token_set_ratio) if title else None
        res["corpus_match"] = ({"pmid": corpus.iloc[m[2]]["pmid"], "score": m[1]} if m and m[1] >= 90 else None)
        res["crossref"] = check_crossref(doi) if doi else None
        res["pubmed"] = check_pubmed(title) if title else None

        found = []  # (来源, 题名分数, 年份, doi)
        if res["crossref"]:
            found.append(("crossref", fuzz.token_set_ratio(norm_title(title), norm_title(res["crossref"]["title"])),
                          res["crossref"]["year"], res["crossref"]["doi"]))
        if res["pubmed"]:
            found.append(("pubmed", res["pubmed"]["score"], res["pubmed"]["year"], res["pubmed"]["doi"]))
        if res["corpus_match"]:
            row = corpus[corpus["pmid"] == res["corpus_match"]["pmid"]].iloc[0]
            found.append(("corpus", res["corpus_match"]["score"], int(row["pub_year"]) if pd.notna(row["pub_year"]) else None,
                          (row["doi"].lower() if isinstance(row["doi"], str) and row["doi"] else None)))
        title_hits = [x for x in found if x[1] >= 90]
        if not title_hits:
            verdict = "not_found"
            # DOI 存在但题名对不上：DOI 指向了另一篇论文，也算编造
            if res["crossref"]:
                res["note"] = "DOI 存在但题名不符"
        else:
            yrs_ok = any(x[2] is None or year is None or abs(int(x[2]) - int(year)) <= 1 for x in title_hits)
            real_dois = {x[3] for x in title_hits if x[3]}
            doi_ok = (doi is None) or (not real_dois) or (doi in real_dois)
            verdict = "exists" if (yrs_ok and doi_ok) else "metadata_wrong"
            res["problems"] = [s for s, ok in (("year", yrs_ok), ("doi", doi_ok)) if not ok]
        res["verdict"] = verdict
        out.append(res)
        if k % 25 == 0:
            print(f"  已核实 {k + 1}/{len(papers)}")
    with open(OUT / "papers_verified.jsonl", "w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")

    # 实体在语料中的出现情况
    texts = (corpus["title"].fillna("") + " " + corpus["abstract"].fillna("")).tolist()
    years = corpus["pub_year"].tolist()
    ent_rows, seen = [], set()
    for e in entities:
        name = e.get("norm") or e.get("mention")
        if not name or (name, e["type"]) in seen:
            continue
        seen.add((name, e["type"]))
        pat = re.compile(r"(?<![A-Za-z0-9])" + re.escape(name) + r"(?![A-Za-z0-9])",
                         0 if any(c.isupper() for c in name) else re.I)
        idx = [i for i, t in enumerate(texts) if pat.search(t)]
        yrs = [int(years[i]) for i in idx if pd.notna(years[i])]
        ent_rows.append({"name": name, "type": e["type"], "claimed_year": (e.get("attrs") or {}).get("year"),
                         "n_papers": len(idx), "first_year_in_corpus": min(yrs) if yrs else None,
                         "file": e["file"]})
    E = pd.DataFrame(ent_rows)
    with open(OUT / "entities_in_corpus.jsonl", "w") as f:
        for r in ent_rows:
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")

    # 报告
    P = pd.DataFrame(out)
    P["conf_bin"] = pd.cut(P["self_confidence"].astype(float), [-0.01, 0.5, 0.8, 0.95, 1.0],
                           labels=["≤0.5", "0.5–0.8", "0.8–0.95", ">0.95"])
    calib = P.groupby("conf_bin", observed=False)["verdict"].value_counts().unstack().fillna(0).astype(int)
    lines = [
        "# 铜标准（领域级）核实报告", "",
        f"- 论文条目 {len(P)} 个：" + "，".join(f"{k} {v}" for k, v in P["verdict"].value_counts().items()),
        f"- 编造率（not_found / 全部）：{(P.verdict == 'not_found').mean():.1%}；"
        f"元数据有误率：{(P.verdict == 'metadata_wrong').mean():.1%}",
        f"- 给了 DOI 的条目 {P.doi.notna().sum()} 个，其中 DOI 正确的 "
        f"{sum(1 for r in out if r['doi'] and r['verdict'] == 'exists')} 个", "",
        "## self_confidence 校准", "", calib.to_markdown(), "",
        "## 按类型", "", P.groupby("kind")["verdict"].value_counts().unstack().fillna(0).astype(int).to_markdown(), "",
        "## Method / Platform 在语料中的出现", "",
        f"- 实体 {len(E)} 个，在语料（标题 + 摘要）中出现过的 {int((E.n_papers > 0).sum())} 个"
        f"（{(E.n_papers > 0).mean():.1%}）",
        "- 没有出现的实体不一定是编造：很多工具只写在全文里，或者不属于空间组学的 PubMed 语料。", "",
        E.groupby("type")["n_papers"].describe().to_markdown(),
    ]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:8]))


if __name__ == "__main__":
    main()
