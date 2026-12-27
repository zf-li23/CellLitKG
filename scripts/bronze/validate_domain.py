"""Validate schema-v1 `domain_inventory` records (bronze standard, evidence_level=none).

    python3 scripts/bronze/validate_domain.py annotations/bronze/domain/*.jsonl

Reuses the enums of scripts/validate_annotations.py. Checks: JSON parses, required fields,
annotator, paper entries (id/title/year/kind/self_confidence in [0,1], doi null or '10.' prefix),
entity types/attrs, AnalysisTask vocabulary, relation head/tail types (paper-entry ids may be heads
of paper-headed relations), COMPARES/DERIVED_FROM attrs, evidence must be null, duplicate keys.
Prints per-file counts. Exit code 1 on any error.
"""
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from validate_annotations import (CONF, ETYPES, METHOD_KIND, MODALITIES, OUTCOMES, RELS,  # noqa: E402
                                  SUBTYPES, TASKS)

PAPER_KINDS = {"method", "platform", "benchmark", "dataset", "review"}
REQUIRED = ["record_type", "schema_version", "evidence_level", "annotator", "scope", "papers", "entities",
            "relations"]


def check(rec):
    errs = []
    for k in REQUIRED:
        if k not in rec:
            errs.append(f"missing {k}")
    if errs:
        return errs
    if rec["record_type"] != "domain_inventory":
        errs.append("record_type must be domain_inventory")
    if rec["schema_version"] != "v1":
        errs.append("schema_version must be v1")
    if rec["evidence_level"] != "none":
        errs.append("evidence_level must be none")
    if not all(rec["annotator"].get(k) for k in ("model", "prompt_version", "date")):
        errs.append("annotator needs model, prompt_version, date")
    pids = set()
    for p in rec["papers"]:
        pid = p.get("id")
        if not pid or pid in pids or pid == "P":
            errs.append(f"bad/duplicate paper id {pid}")
        pids.add(pid)
        if not p.get("title"):
            errs.append(f"{pid}: missing title")
        if not isinstance(p.get("year"), int):
            errs.append(f"{pid}: year must be int")
        if p.get("kind") not in PAPER_KINDS:
            errs.append(f"{pid}: bad kind {p.get('kind')}")
        sc = p.get("self_confidence")
        if not isinstance(sc, (int, float)) or not 0 <= sc <= 1:
            errs.append(f"{pid}: self_confidence must be in [0,1]")
        d = p.get("doi")
        if d is not None and not str(d).startswith("10."):
            errs.append(f"{pid}: doi must be null or start with 10.")
    ents = {}
    norms = set()
    for e in rec["entities"]:
        eid = e.get("id")
        if e.get("type") not in ETYPES:
            errs.append(f"{eid}: bad type {e.get('type')}")
        if eid in ents or eid in pids or eid == "P":
            errs.append(f"duplicate/illegal entity id {eid}")
        ents[eid] = e
        if (e.get("type"), e.get("norm")) in norms:
            errs.append(f"duplicate entity {e.get('type')}:{e.get('norm')}")
        norms.add((e.get("type"), e.get("norm")))
        a = e.get("attrs", {}) or {}
        if e.get("type") == "AnalysisTask" and e.get("norm") not in TASKS and not str(e.get("norm")).startswith("OTHER:"):
            errs.append(f"{eid}: task not in vocabulary: {e.get('norm')}")
        if e.get("type") == "Method":
            if a.get("kind") not in METHOD_KIND:
                errs.append(f"{eid}: bad Method.kind")
            if not set(a.get("modalities", [])) <= MODALITIES:
                errs.append(f"{eid}: bad modalities {a.get('modalities')}")
            if "tasks" in a and not all(t in TASKS or t.startswith("OTHER:") for t in a["tasks"]):
                errs.append(f"{eid}: bad attrs.tasks {a['tasks']}")
        if e.get("type") == "Platform" and a.get("modality") not in MODALITIES:
            errs.append(f"{eid}: bad Platform.modality")
        if "year" in a and a["year"] is not None and not isinstance(a["year"], int):
            errs.append(f"{eid}: attrs.year must be int or null")
    seen = set()
    for r in rec["relations"]:
        t = r.get("type")
        if t not in RELS:
            errs.append(f"bad relation type {t}")
            continue
        key = (t, r.get("head"), r.get("tail"))
        if key in seen:
            errs.append(f"duplicate relation {key}")
        seen.add(key)
        hs, ts = RELS[t]
        h = r.get("head")
        htype = "P" if (h == "P" or h in pids) else ents.get(h, {}).get("type")
        ttype = ents.get(r.get("tail"), {}).get("type")
        if htype not in hs or ttype not in ts:
            errs.append(f"{t}: illegal head/tail {h}({htype})->{r.get('tail')}({ttype})")
        if r.get("confidence") not in CONF:
            errs.append(f"{t}: bad confidence")
        if r.get("evidence") is not None:
            errs.append(f"{t}: evidence must be null")
        a = r.get("attrs", {}) or {}
        if t == "COMPARES":
            if a.get("outcome") not in OUTCOMES:
                errs.append("COMPARES: bad outcome")
            for k in ("dataset", "task"):
                if a.get(k) is not None and a[k] not in ents:
                    errs.append(f"COMPARES: {k} refers to unknown entity")
            sp = a.get("source_paper")
            if sp is not None and sp not in pids:
                errs.append("COMPARES: source_paper not a paper id")
        if t == "DERIVED_FROM" and a.get("subtype") not in SUBTYPES:
            errs.append("DERIVED_FROM: bad subtype")
    return errs


def main():
    bad = 0
    tot = Counter()
    for path in sys.argv[1:]:
        c = Counter()
        sc = Counter()
        with open(path, encoding="utf-8") as f:
            for i, line in enumerate(f, 1):
                if not line.strip():
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError as ex:
                    print(f"{path}:{i}: JSON error {ex}")
                    bad += 1
                    continue
                for e in check(rec):
                    print(f"{path}:{i} [{rec.get('scope')}]: {e}")
                    bad += 1
                c["records"] += 1
                c["papers"] += len(rec.get("papers", []))
                c["relations"] += len(rec.get("relations", []))
                for e in rec.get("entities", []):
                    c["ent_" + e.get("type", "?")] += 1
                for p in rec.get("papers", []):
                    s = p.get("self_confidence", 0)
                    sc["<0.3" if s < 0.3 else "0.3-0.6" if s < 0.6 else "0.6-0.8" if s < 0.8 else ">=0.8"] += 1
        tot.update(c)
        print(os.path.basename(path), dict(c), "self_conf:", dict(sc))
    print("TOTAL", dict(tot))
    print("errors:", bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
