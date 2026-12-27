"""合并银标准各批次，逐批校验，生成 annotations/silver/silver_v1.jsonl 和 manifest.jsonl。

用法：python scripts/silver/merge.py
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "annotations/silver/batches"
manifest, merged, missing = [], [], []
for inp in sorted(B.glob("batch_*_input.jsonl")):
    out = B / inp.name.replace("_input", "")
    want = [json.loads(l)["pmid"] for l in open(inp) if l.strip()]
    if not out.exists():
        manifest.append({"batch": inp.stem[:8], "status": "todo", "n": len(want)})
        continue
    recs = {json.loads(l)["pmid"]: json.loads(l) for l in open(out) if l.strip()}
    v = subprocess.run([sys.executable, str(ROOT / "scripts/validate_annotations.py"), str(out), "--source", str(inp)],
                       capture_output=True, text=True)
    n_bad = sum(1 for l in v.stdout.splitlines() if l.startswith("ERR"))
    miss = [p for p in want if p not in recs]
    missing += miss
    ann = next(iter(recs.values()))["annotator"] if recs else None
    manifest.append({"batch": inp.stem[:8], "status": "done" if not miss else "partial", "n": len(want),
                     "n_done": len(recs), "n_invalid": n_bad, "annotator": ann})
    merged += [recs[p] for p in want if p in recs]
with open(ROOT / "annotations/silver/silver_v1.jsonl", "w") as f:
    for r in merged:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
with open(ROOT / "annotations/silver/manifest.jsonl", "w") as f:
    for m in manifest:
        f.write(json.dumps(m, ensure_ascii=False) + "\n")
done = sum(m.get("n_done", 0) for m in manifest)
print(f"已标 {done} 篇；批次状态：" + ", ".join(f"{m['batch']}:{m['status']}" for m in manifest))
print(f"校验未通过：{sum(m.get('n_invalid', 0) for m in manifest)} 条；缺失 {len(missing)} 篇")
