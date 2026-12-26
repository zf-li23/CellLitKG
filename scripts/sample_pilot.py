"""Stratified pilot sample for schema v0 (standard library only, no LLM calls).

Reads the pubmed-spatial-tracker corpus read-only, de-duplicates by PMID across the
three domains, and draws N papers stratified by tracker category and publication-year bin
with a fixed seed.

    python3 scripts/sample_pilot.py                       # 15 papers -> annotations/pilot/pilot_v0_sample.jsonl
    python3 scripts/sample_pilot.py --n 200 --out ...      # same logic for the main batch

Rules
- A PMID that appears in several domains keeps the union of its domains; the category
  label is taken by majority vote over domains (ties: transcriptomics > multiomics > proteomics).
- Papers without abstract are dropped. Proteomics / multiomics papers whose every
  relevance label is "peripheral" are dropped (they rarely contain spatial-omics relations).
- Allocation per category is fixed (see ALLOC_15); for other N it is scaled proportionally.
  Inside a category, papers are drawn round-robin over year bins so every era is covered.
"""
import argparse
import csv
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

csv.field_size_limit(sys.maxsize)

TRACKER = Path("/home/zf-li23/pubmed-spatial-tracker/data")
DOMAINS = ["transcriptomics", "multiomics", "proteomics"]  # also the tie-break order
ROOT = Path(__file__).resolve().parent.parent
SEED = 20261227
YEAR_BINS = [(0, 2020, "<=2020"), (2021, 2023, "2021-2023"), (2024, 9999, ">=2024")]
# Methods/benchmarks are over-sampled relative to the corpus because they carry the
# method/dataset/comparison relations the downstream tasks need.
ALLOC_15 = {"Research": 4, "Technology": 4, "Benchmark": 2, "Review": 2,
            "Data Resource": 2, "Protocol": 1}


def year_bin(y):
    y = int(y)
    for lo, hi, name in YEAR_BINS:
        if lo <= y <= hi:
            return name
    raise ValueError(y)


def load():
    papers = {}
    labels = defaultdict(list)
    for d in DOMAINS:
        with open(TRACKER / d / "annotated_articles.csv", newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                labels[r["pmid"]].append((d, r))
        with open(TRACKER / d / "articles.csv", newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                p = papers.setdefault(r["pmid"], dict(r, domains=[]))
                p["domains"].append(d)
    out = []
    for pmid, p in papers.items():
        if not (p.get("abstract") or "").strip() or not p.get("pub_year"):
            continue
        labs = labels.get(pmid, [])
        if not labs:
            continue
        rel = [r.get("relevance") for d, r in labs if d != "transcriptomics"]
        if rel and all(x == "peripheral" for x in rel) and "transcriptomics" not in p["domains"]:
            continue
        votes = Counter(r["category"] for _, r in labs if r.get("category"))
        if not votes:
            continue
        best = max(votes.values())
        cat = next(r["category"] for _, r in labs if votes[r["category"]] == best)
        weak = {d: {k: r.get(k) for k in ("category", "tags", "technology", "biological_topic",
                                              "has_new_data", "has_code")} for d, r in labs}
        out.append({"pmid": pmid, "title": p["title"], "abstract": p["abstract"],
                    "pub_year": int(p["pub_year"]), "journal": p.get("journal"), "doi": p.get("doi"),
                    "domains": sorted(set(p["domains"])), "category": cat,
                    "year_bin": year_bin(p["pub_year"]), "weak_labels": weak})
    out.sort(key=lambda x: int(x["pmid"]))
    return out


def allocation(n):
    if n == 15:
        return dict(ALLOC_15)
    tot = sum(ALLOC_15.values())
    a = {k: max(1, round(v * n / tot)) for k, v in ALLOC_15.items()}
    while sum(a.values()) > n:
        a[max(a, key=a.get)] -= 1
    while sum(a.values()) < n:
        a["Research"] += 1
    return a


def sample(corpus, n, seed, exclude=()):
    rng = random.Random(seed)
    groups = defaultdict(lambda: defaultdict(list))
    for p in corpus:
        if p["pmid"] not in exclude:
            groups[p["category"]][p["year_bin"]].append(p)
    picked = []
    for cat, k in allocation(n).items():
        bins = {b: rng.sample(v, len(v)) for b, v in sorted(groups[cat].items())}
        order = [b for _, _, b in YEAR_BINS if b in bins]
        rng.shuffle(order)
        i = 0
        while k > 0 and any(bins.values()):
            b = order[i % len(order)]
            if bins[b]:
                picked.append(bins[b].pop())
                k -= 1
            i += 1
    return picked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=15)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--exclude", help="jsonl file whose pmids are excluded (e.g. the pilot)")
    ap.add_argument("--out", default=str(ROOT / "annotations/pilot/pilot_v0_sample.jsonl"))
    a = ap.parse_args()
    corpus = load()
    excl = set()
    if a.exclude:
        excl = {json.loads(l)["pmid"] for l in open(a.exclude, encoding="utf-8") if l.strip()}
    picked = sample(corpus, a.n, a.seed, excl)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        for p in picked:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    print(f"corpus={len(corpus)} (dedup by PMID, with abstract, non-peripheral) "
          f"categories={dict(Counter(p['category'] for p in corpus))}", file=sys.stderr)
    for p in picked:
        print(p["pmid"], p["category"], p["pub_year"], ",".join(p["domains"]), p["title"][:80])


if __name__ == "__main__":
    main()
