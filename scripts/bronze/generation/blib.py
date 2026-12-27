import json, os
OUT = "/home/zf-li23/BioLitKG/annotations/bronze/domain"
ANN = {"model": "claude-opus-5-5", "prompt_version": "bronze-domain-v1", "date": "2026-12-28"}
MOD = {"ST": "Spatial Transcriptomics", "SP": "Spatial Proteomics", "SM": "Spatial Metabolomics",
       "SE": "Spatial Epigenomics", "IMG": "Histology / Image", "RNA": "scRNA-seq", "ATAC": "scATAC-seq",
       "MO": "Multi-omics", "TXT": "Text", "PERT": "Perturbation"}


def cl(c):
    return "high" if c >= 0.8 else "medium" if c >= 0.5 else "low"


class Rec:
    def __init__(self, scope):
        self.scope = scope
        self.papers, self.ents, self.rels = [], [], []
        self.emap, self.rkeys = {}, set()

    def ent(self, typ, norm, attrs=None):
        k = (typ, norm)
        if k in self.emap:
            eid = self.emap[k]
            if attrs:
                e = next(x for x in self.ents if x["id"] == eid)
                if (e.get("attrs") or {}).get("stub"):
                    e["attrs"] = {}
                e.setdefault("attrs", {})
                for a, v in attrs.items():
                    e["attrs"].setdefault(a, v)
            return eid
        eid = f"e{len(self.ents) + 1}"
        e = {"id": eid, "type": typ, "mention": norm, "norm": norm}
        if attrs:
            e["attrs"] = attrs
        self.ents.append(e)
        self.emap[k] = eid
        return eid

    def task(self, t):
        return self.ent("AnalysisTask", t)

    def method(self, name, kind="software", mods=("ST",), **attrs):
        a = {"kind": kind, "modalities": [MOD[m] for m in mods]}
        a.update({k: v for k, v in attrs.items()})
        return self.ent("Method", name, a)

    def paper(self, title, year, kind, conf, venue=None, doi=None):
        pid = f"p{len(self.papers) + 1}"
        self.papers.append({"id": pid, "title": title, "year": year, "doi": doi, "venue": venue,
                            "kind": kind, "self_confidence": conf})
        return pid

    def rel(self, typ, h, t, conf="medium", attrs=None):
        k = (typ, h, t)
        if k in self.rkeys:
            return
        self.rkeys.add(k)
        r = {"type": typ, "head": h, "tail": t}
        if attrs is not None:
            r["attrs"] = attrs
        r["evidence"] = None
        r["confidence"] = conf
        self.rels.append(r)

    def dump(self, fname, mode="a"):
        os.makedirs(OUT, exist_ok=True)
        rec = {"record_type": "domain_inventory", "schema_version": "v1", "evidence_level": "none",
               "annotator": ANN, "scope": self.scope, "papers": self.papers, "entities": self.ents,
               "relations": self.rels}
        with open(os.path.join(OUT, fname), mode, encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def methods_record(scope, task, rows, fname, mode="a"):
    """rows: (name, year, kind, mods, has_code, paper_title|None, venue|None, conf, parents, extra_tasks)
    parents: list of (parent_name, subtype[, conf]); extra_tasks: list of task names."""
    r = Rec(scope)
    tid = r.task(task)
    for row in rows:
        name, year, kind, mods, code, title, venue, conf, parents, extra = row
        mid = r.method(name, kind, mods, year=year, has_code=code, tasks=[task] + list(extra))
        if title:
            pid = r.paper(title, year, "method", conf, venue)
            r.rel("PROPOSES", pid, mid, cl(conf))
            r.rel("PERFORMS_TASK", pid, tid, cl(conf))
            for t in extra:
                r.rel("PERFORMS_TASK", pid, r.task(t), "medium")
        for p in parents:
            pn, st = p[0], p[1]
            pc = p[2] if len(p) > 2 else "medium"
            pm = r.ent("Method", pn, None)
            if "attrs" not in r.ents[int(pm[1:]) - 1]:
                r.ents[int(pm[1:]) - 1]["attrs"] = {"kind": "software", "modalities": [], "stub": True}
            r.rel("DERIVED_FROM", mid, pm, pc, {"subtype": st})
    r.dump(fname, mode)
    return r

DEC = "Cell-Type Deconvolution"; DOM = "Spatial Domain Identification"; SVG = "Spatially Variable Genes"
ANN_T = "Cell Type Annotation & Phenotyping"; CCC = "Cell-Cell Communication & Interaction"
NICHE = "Niche & Microenvironment"; STAT = "Spatial Statistics"; TRAJ = "Spatial Trajectory Inference"
ALIGN = "Spatial Alignment & Integration"; MOI = "Multi-Omics Integration"; XMOD = "Cross-Modal Prediction"
IMP = "Gene Imputation & Resolution Enhancement"; GRN = "Gene Regulation & Co-Expression"
SEG = "Cell Segmentation"; IMGP = "Image Processing & Feature Extraction"; D3 = "3D Reconstruction"
MET = "Metabolic Mapping"; BIO = "Biomarker & Prognosis"; QC = "Preprocessing & QC"; SIM = "Data Simulation"
DE = "Differential Expression & Pathway Analysis"


def M(name, year, kind, mods, code, title, venue, conf, parents=(), extra=()):
    return (name, year, kind, tuple(mods.split()), code, title, venue, conf, list(parents), list(extra))
