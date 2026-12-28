"""从 PubMed 按检索式获取语料（扩展领域：单细胞 + 空间 + ATAC，PLAN.md 阶段 6）。

PubMed 的 esearch 每次最多返回 1 万条，所以按发表日期区间自动二分，直到每个区间少于 9,500 条。
efetch 每批 200 篇，解析 XML 得到 pmid、doi、title、abstract、pub_year、journal、mesh_terms、keywords、pubtypes。
原始 XML 按批缓存在 data/cache/pubmed/<name>/，可以断点续跑。

用法：
  python scripts/corpus/fetch_pubmed.py --name sc_spatial_atac --count-only      # 只看命中数
  python scripts/corpus/fetch_pubmed.py --name sc_spatial_atac [--from 2009 --to 2026]
输出：data/corpus/<name>_raw.parquet；之后用 DeepSeek 打 tracker 的那套标签，再进入抽取流程。
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests
from lxml import etree

ROOT = Path(__file__).resolve().parents[2]
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
UA = {"User-Agent": "CellLitKG-research-script/0.1"}

# 检索式（初版，需要和负责人一起精调）。空间组学部分沿用 tracker 的思路，这里只写扩展的部分。
QUERIES = {
    "sc_spatial_atac": (
        '(("single-cell"[tiab] OR "single cell"[tiab] OR "single-nucleus"[tiab] OR "single nucleus"[tiab] '
        'OR scRNA-seq[tiab] OR snRNA-seq[tiab] OR scATAC-seq[tiab] OR snATAC-seq[tiab] OR "scATAC"[tiab]) '
        'AND (sequencing[tiab] OR transcriptom*[tiab] OR RNA-seq[tiab] OR ATAC[tiab] OR "chromatin accessibility"[tiab] '
        'OR multiome[tiab] OR "foundation model"[tiab])) '
        'OR "spatial transcriptom*"[tiab] OR "spatial proteom*"[tiab] OR "spatial omics"[tiab] '
        'OR "spatial multi-omics"[tiab] OR "spatially resolved transcriptom*"[tiab]'
    ),
}


def get(url, params, tries=5):
    for k in range(tries):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=120)
            r.raise_for_status()
            time.sleep(0.4)
            return r
        except Exception as e:
            print(f"  请求失败（第 {k + 1} 次）：{e}")
            time.sleep(2 ** k)
    raise RuntimeError(url)


def count(term, d0=None, d1=None):
    p = {"db": "pubmed", "term": term, "retmode": "json", "rettype": "count"}
    if d0:
        p.update(datetype="pdat", mindate=d0.strftime("%Y/%m/%d"), maxdate=d1.strftime("%Y/%m/%d"))
    return int(get(f"{EUTILS}/esearch.fcgi", p).json()["esearchresult"]["count"])


def ids_in(term, d0, d1):
    p = {"db": "pubmed", "term": term, "retmode": "json", "retmax": 9999, "datetype": "pdat",
         "mindate": d0.strftime("%Y/%m/%d"), "maxdate": d1.strftime("%Y/%m/%d")}
    return get(f"{EUTILS}/esearch.fcgi", p).json()["esearchresult"]["idlist"]


def split_ranges(term, d0, d1):
    n = count(term, d0, d1)
    if n < 9500 or (d1 - d0).days < 2:
        return [(d0, d1, n)]
    mid = d0 + (d1 - d0) / 2
    return split_ranges(term, d0, mid) + split_ranges(term, mid + timedelta(days=1), d1)


def parse(xml: bytes):
    root = etree.fromstring(xml)
    out = []
    for a in root.iter("PubmedArticle"):
        g = lambda path: a.find(path)
        txt = lambda el: "".join(el.itertext()).strip() if el is not None else ""
        pmid = txt(g(".//MedlineCitation/PMID"))
        abst = " ".join(txt(x) for x in a.findall(".//Abstract/AbstractText"))
        year = txt(g(".//JournalIssue/PubDate/Year")) or txt(g(".//JournalIssue/PubDate/MedlineDate"))[:4]
        doi = next((txt(x) for x in a.findall(".//ArticleIdList/ArticleId") if x.get("IdType") == "doi"), None)
        out.append({
            "pmid": pmid, "doi": doi, "title": txt(g(".//ArticleTitle")), "abstract": abst,
            "pub_year": int(year) if year[:4].isdigit() else None, "journal": txt(g(".//Journal/Title")),
            "mesh_terms": "; ".join(txt(x) for x in a.findall(".//MeshHeading/DescriptorName")),
            "keywords": "; ".join(txt(x) for x in a.findall(".//KeywordList/Keyword")),
            "pubtypes": "; ".join(txt(x) for x in a.findall(".//PublicationTypeList/PublicationType")),
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="sc_spatial_atac")
    ap.add_argument("--from", dest="y0", type=int, default=2009)
    ap.add_argument("--to", dest="y1", type=int, default=2026)
    ap.add_argument("--count-only", action="store_true")
    a = ap.parse_args()
    term = QUERIES[a.name]
    total = count(term, date(a.y0, 1, 1), date(a.y1, 12, 31))
    print(f"{a.name}：{a.y0}–{a.y1} 命中 {total} 篇")
    if a.count_only:
        for y in range(max(a.y0, 2016), a.y1 + 1):
            print(f"  {y}: {count(term, date(y, 1, 1), date(y, 12, 31))}")
        return
    cache = ROOT / "data" / "cache" / "pubmed" / a.name
    cache.mkdir(parents=True, exist_ok=True)
    idf = cache / "ids.json"
    if idf.exists():
        ids = json.loads(idf.read_text())
    else:
        ids = []
        for d0, d1, n in split_ranges(term, date(a.y0, 1, 1), date(a.y1, 12, 31)):
            got = ids_in(term, d0, d1)
            print(f"  {d0}–{d1}: {n} 条，取回 {len(got)}")
            ids += got
        ids = sorted(set(ids))
        idf.write_text(json.dumps(ids))
    rows = []
    for i in range(0, len(ids), 200):
        f = cache / f"batch_{i // 200:05d}.xml"
        if not f.exists():
            for k in range(6):  # NCBI 偶发 SSL EOF，重试（2026-12-29）
                try:
                    r = requests.post(f"{EUTILS}/efetch.fcgi", data={"db": "pubmed", "id": ",".join(ids[i:i + 200]),
                                                                      "retmode": "xml"}, headers=UA, timeout=120)
                    r.raise_for_status()
                    break
                except Exception as e:
                    print(f"  efetch 失败（第 {k + 1} 次）：{str(e)[:120]}")
                    time.sleep(2 ** k)
            else:
                raise RuntimeError(f"efetch batch {i // 200}")
            f.write_bytes(r.content)
            time.sleep(0.4)
        rows += parse(f.read_bytes())
        if (i // 200) % 25 == 0:
            print(f"  efetch {min(i + 200, len(ids))}/{len(ids)}")
    df = pd.DataFrame(rows).drop_duplicates("pmid")
    out = ROOT / "data" / "corpus" / f"{a.name}_raw.parquet"
    df.to_parquet(out, index=False)
    print(f"写入 {out}：{len(df)} 篇，有摘要的 {(df.abstract.str.len() > 50).sum()} 篇")


if __name__ == "__main__":
    main()
