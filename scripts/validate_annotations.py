"""Validate CellLitKG schema-v0/v1 paper records (standard library only, no LLM calls).

    python3 scripts/validate_annotations.py annotations/pilot/pilot_v0.jsonl \
        --source annotations/pilot/pilot_v0_sample.jsonl

Checks field presence and enums, entity/relation references, the AnalysisTask vocabulary,
gold_priority arithmetic, and that every `evidence` is an exact substring of title + abstract
(for evidence_level=abstract). Prints per-record output size (chars, rough token estimate).
"""
import argparse
import json
import re
import sys


def _ws(s):
    """统一各种 Unicode 空白（不间断空格、窄空格等）为普通空格，避免逐字检查误报。"""
    return re.sub(r"\s+", " ", s.replace("\u00a0", " ").replace("\u2009", " ").replace("\u202f", " "))

CATEGORIES = {"Research", "Technology", "Benchmark", "Review", "Data Resource", "Protocol"}
SCOPE = {"core", "applied", "peripheral"}
LEVELS = {"none", "title", "abstract", "fulltext"}
CONF = {"high", "medium", "low"}
ETYPES = {"Method", "Platform", "Dataset", "AnalysisTask", "Tissue", "Disease"}
MODALITIES = {"scRNA-seq", "scATAC-seq", "Spatial Transcriptomics", "Spatial Proteomics", "Spatial Metabolomics",
              "Spatial Epigenomics", "Histology / Image", "Perturbation", "Text", "Multi-omics"}
METHOD_KIND = {"software", "model", "foundation_model", "pipeline", "method_class"}
TASKS = {"Spatial Domain Identification", "Spatially Variable Genes", "Cell-Type Deconvolution",
         "Cell Type Annotation & Phenotyping", "Cell-Cell Communication & Interaction", "Niche & Microenvironment",
         "Spatial Statistics", "Spatial Trajectory Inference", "Spatial Alignment & Integration",
         "Multi-Omics Integration", "Cross-Modal Prediction", "Gene Imputation & Resolution Enhancement",
         "Gene Regulation & Co-Expression", "Cell Segmentation", "Image Processing & Feature Extraction",
         "3D Reconstruction", "Metabolic Mapping", "Biomarker & Prognosis", "Clinical Response Prediction",
         "Antibody Panel Design & Validation", "Preprocessing & QC", "Data Simulation",
         "Differential Expression & Pathway Analysis"}
# schema v2 新增（只对 schema_version = "v2" 的记录生效，v1 记录照旧校验）
TASKS_V2 = {"Batch Integration", "Perturbation Prediction", "Trajectory Inference", "Copy Number & Clonal Inference",
             "Spatial Mapping of Single Cells"}
MODALITIES_V2 = {"scProteomics", "scEpigenomics"}
# relation -> (allowed head types, allowed tail types); "P" = the paper
RELS = {
    "PROPOSES": ({"P"}, {"Method", "Platform"}),
    "USES_METHOD": ({"P"}, {"Method"}),
    "USES_PLATFORM": ({"P"}, {"Platform"}),
    "USES_DATASET": ({"P"}, {"Dataset"}),
    "PRODUCES_DATASET": ({"P"}, {"Dataset"}),
    "STUDIES": ({"P"}, {"Tissue", "Disease"}),
    "PERFORMS_TASK": ({"P"}, {"AnalysisTask"}),
    "COMPARES": ({"Method", "Platform"}, {"Method", "Platform"}),
    "DERIVED_FROM": ({"Method", "Platform"}, {"Method", "Platform"}),
}
RELS_V2 = {"COVERS": ({"P"}, {"Method", "Platform", "AnalysisTask"})}
OUTCOMES = {"head_better", "tail_better", "comparable", "mixed", "unclear"}
SUBTYPES = {"extends", "continual_pretrain", "adopts_component", "reimplements", "uses_frozen"}
EXPECTED = {"tool_list", "dataset_accessions", "comparison_results", "platform_details", "method_lineage"}
REQUIRED = ["record_type", "schema_version", "evidence_level", "annotator", "pmid", "title", "pub_year",
            "category", "in_scope", "organisms", "new_data", "familiarity", "entities", "relations",
            "gold_priority", "gold_priority_detail"]


def check(rec, src):
    errs = []
    for k in REQUIRED:
        if k not in rec:
            errs.append(f"missing {k}")
    if errs:
        return errs
    lvl = rec["evidence_level"]
    if rec["record_type"] != "paper":
        errs.append("record_type must be 'paper'")
    if lvl not in LEVELS:
        errs.append(f"bad evidence_level {lvl}")
    if not all(rec["annotator"].get(k) for k in ("model", "prompt_version", "date")):
        errs.append("annotator needs model, prompt_version, date")
    if rec["category"] not in CATEGORIES:
        errs.append(f"bad category {rec['category']}")
    if rec["in_scope"] not in SCOPE:
        errs.append(f"bad in_scope {rec['in_scope']}")
    if rec["familiarity"] not in (0, 1, 2, None) or (lvl in ("title", "abstract") and rec["familiarity"] is None):
        errs.append("bad familiarity")
    v2 = rec.get("schema_version") == "v2"
    tasks = TASKS | TASKS_V2 if v2 else TASKS
    mods = MODALITIES | MODALITIES_V2 if v2 else MODALITIES
    rels = {**RELS, **RELS_V2} if v2 else RELS
    text = None
    if src is not None:
        text = _ws((src.get("title") or "") + "\n" + (src.get("abstract") or ""))
    ents = {}
    for e in rec["entities"]:
        if e.get("type") not in ETYPES:
            errs.append(f"{e.get('id')}: bad type {e.get('type')}")
        if e.get("id") in ents or e.get("id") == "P":
            errs.append(f"duplicate/illegal entity id {e.get('id')}")
        ents[e.get("id")] = e
        a = e.get("attrs", {}) or {}
        if e.get("type") == "AnalysisTask" and e.get("norm") not in tasks and not str(e.get("norm")).startswith("OTHER:"):
            errs.append(f"{e['id']}: task not in vocabulary: {e.get('norm')}")
        if e.get("type") == "Method":
            if a.get("kind") not in METHOD_KIND:
                errs.append(f"{e['id']}: bad Method.kind")
            if not set(a.get("modalities", [])) <= mods:
                errs.append(f"{e['id']}: bad modalities")
        if e.get("type") == "Platform":
            pm = a.get("modalities") if v2 else None  # v2：Platform 也用 modalities 列表
            if pm is not None:
                if not pm or not set(pm) <= mods:
                    errs.append(f"{e['id']}: bad Platform.modalities")
            elif a.get("modality") not in mods:
                errs.append(f"{e['id']}: bad Platform.modality")
        if lvl in ("abstract", "fulltext") and text is not None and e.get("mention") and _ws(e["mention"]) not in text:
            errs.append(f"{e['id']}: mention not in text: {e['mention'][:60]}")
    if rec["in_scope"] == "peripheral" and rec["relations"]:
        errs.append("peripheral paper must have no relations")
    seen = set()
    for r in rec["relations"]:
        t = r.get("type")
        if t not in rels:
            errs.append(f"bad relation type {t}")
            continue
        key = (t, r.get("head"), r.get("tail"))
        if key in seen:
            errs.append(f"duplicate relation {key}")
        seen.add(key)
        hs, ts = rels[t]
        htype = "P" if r.get("head") == "P" else ents.get(r.get("head"), {}).get("type")
        ttype = ents.get(r.get("tail"), {}).get("type")
        if htype not in hs or ttype not in ts:
            errs.append(f"{t}: illegal head/tail {r.get('head')}({htype})->{r.get('tail')}({ttype})")
        if r.get("confidence") not in CONF:
            errs.append(f"{t}: bad confidence")
        ev = r.get("evidence")
        if lvl in ("abstract", "fulltext"):
            if not ev:
                errs.append(f"{t}: evidence required")
            elif len(ev) > 300:
                errs.append(f"{t}: evidence >300 chars")
            elif lvl in ("abstract", "fulltext") and text is not None and _ws(ev) not in text:
                errs.append(f"{t}: evidence not an exact substring: {ev[:60]}")
        elif ev is not None:
            errs.append(f"{t}: evidence must be null at level {lvl}")
        a = r.get("attrs", {})
        if t == "COMPARES":
            if a.get("outcome") not in OUTCOMES:
                errs.append("COMPARES: bad outcome")
            for k in ("dataset", "task"):
                if a.get(k) is not None and a[k] not in ents:
                    errs.append(f"COMPARES: {k} refers to unknown entity")
        if t == "DERIVED_FROM" and a.get("subtype") not in SUBTYPES:
            errs.append("DERIVED_FROM: bad subtype")
    gp, d = rec["gold_priority"], rec["gold_priority_detail"]
    if lvl == "abstract":
        if gp not in (0, 1, 2, 3) or not isinstance(d, dict):
            errs.append("abstract level needs gold_priority 0-3 and detail")
        else:
            s = sum(d.get(k, 0) for k in ("fulltext_gain", "representativeness", "task_relevance"))
            want = 0 if rec["in_scope"] == "peripheral" else s
            if gp != want:
                errs.append(f"gold_priority {gp} != {want}")
            if not set(d.get("expected_fulltext", [])) <= EXPECTED:
                errs.append("bad expected_fulltext")
    return errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("annotations")
    ap.add_argument("--source", help="jsonl with pmid/title/abstract (e.g. the sample file)")
    a = ap.parse_args()
    src = {}
    if a.source:
        for l in open(a.source, encoding="utf-8"):
            if l.strip():
                p = json.loads(l)
                src[p["pmid"]] = p
    bad = 0
    sizes = []
    for i, line in enumerate(open(a.annotations, encoding="utf-8"), 1):
        if not line.strip():
            continue
        rec = json.loads(line)
        errs = check(rec, src.get(rec.get("pmid")) if a.source else None)
        n = len(line.strip())
        sizes.append(n)
        status = "OK " if not errs else "ERR"
        print(f"{status} line {i} pmid={rec.get('pmid')} ents={len(rec.get('entities', []))} "
              f"rels={len(rec.get('relations', []))} gp={rec.get('gold_priority')} chars={n} ~tok={n // 3}")
        for e in errs:
            print("    -", e)
        bad += bool(errs)
    if sizes:
        print(f"records={len(sizes)} invalid={bad} mean_chars={sum(sizes) / len(sizes):.0f} "
              f"~mean_tokens={sum(sizes) / len(sizes) / 3:.0f} (chars/3 heuristic)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
