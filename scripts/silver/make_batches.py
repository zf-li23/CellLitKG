"""把银标准输入切成批次（每批 25 篇），随机对照组排在最前面（PLAN.md §7：额度不够时随机组必须完成）。

输出 annotations/silver/batches/batch_XX_input.jsonl；标注结果写到 batch_XX.jsonl（由标注子智能体产出）。
用法：python scripts/silver/make_batches.py [--size 25]
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser()
ap.add_argument("--size", type=int, default=25)
a = ap.parse_args()
rows = [json.loads(l) for l in open(ROOT / "annotations/silver/silver_input_v1.jsonl") if l.strip()]
rows.sort(key=lambda r: r["group"] != "random")  # 稳定排序：随机组在前，组内保持原有的打乱顺序
out = ROOT / "annotations/silver/batches"
out.mkdir(parents=True, exist_ok=True)
for i in range(0, len(rows), a.size):
    with open(out / f"batch_{i // a.size + 1:02d}_input.jsonl", "w") as f:
        for r in rows[i:i + a.size]:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(f"{len(rows)} 篇 → {(len(rows) + a.size - 1) // a.size} 批")
