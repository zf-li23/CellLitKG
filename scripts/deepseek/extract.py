"""DeepSeek 抽取：读摘要（evidence_level=abstract）或读全文（fulltext），输出 schema v1 的 paper 记录。

和银标准共用 schema/prompts/extract_v1.md + schema/schema_v1.md，保证 E1 / E3 的对比只改变一个维度。

输入：JSONL，每行至少有 pmid、title、pub_year；读摘要时需要 abstract，读全文时需要 fulltext_path
      （fetch_pmc.py 产出的纯文本文件）。
输出：--out 指定的 JSONL（追加写，已完成的 PMID 自动跳过），以及同名 .errors.jsonl（校验没通过的记录和原因）。

用法：
  python scripts/deepseek/extract.py --input annotations/silver/silver_input_v1.jsonl \
      --level abstract --out annotations/deepseek_abstract/silver400_extract-v1.jsonl [--limit 20] [--budget 5]
  python scripts/deepseek/extract.py --input annotations/gold/fulltext_input.jsonl \
      --level fulltext --out annotations/gold/gold_extract-v1.jsonl --budget 10
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from common.llm import DEFAULT_MODEL, chat_json, cost_cny, usage_summary  # noqa: E402
from validate_annotations import check  # noqa: E402

PROMPT_VERSION = "extract-v1"
PROMPT_FILE = ROOT / "schema" / "prompts" / "extract_v1.md"
SCHEMA_FILE = ROOT / "schema" / "schema_v1.md"
MAX_FULLTEXT_CHARS = 60000  # 约 15k token；fetch_pmc.py 已经只保留相关章节


SCHEMA_VER = "v1"  # --schema v2 用于扩展领域（schema/schema_v2.md，prompt_version 带 -v2 后缀）


def build_prompts():
    p = PROMPT_FILE.read_text()
    schema_file = ROOT / "schema" / f"schema_{SCHEMA_VER}.md"
    system = p.split("## SYSTEM", 1)[1].split("## USER", 1)[0].strip()
    system = system.replace("（此处拼接 schema/schema_v1.md 全文）", "\n\n" + schema_file.read_text())
    if SCHEMA_VER != "v1":
        system = system.replace("CellLitKG schema v1", f"CellLitKG schema {SCHEMA_VER}（§10 的修订优先）")
    user = p.split("## USER", 1)[1].strip()
    return system, user


def fill_fields(rec: dict, item: dict, level: str, model: str, prompt_version: str = PROMPT_VERSION) -> dict:
    rec = dict(rec)
    rec.update({
        "record_type": "paper", "schema_version": SCHEMA_VER, "evidence_level": level,
        "annotator": {"model": model, "prompt_version": prompt_version, "date": time.strftime("%Y-%m-%d")},
        "pmid": item["pmid"], "doi": item.get("doi"), "title": item["title"],
        "pub_year": item.get("pub_year"), "pub_date": item.get("pub_date"),
        "category_tracker": item.get("category_tracker"),
    })
    if level == "fulltext":
        rec["gold_priority"] = None
        rec["gold_priority_detail"] = None
    for k, default in (("entities", []), ("relations", []), ("organisms", []), ("familiarity", None)):
        rec.setdefault(k, default)
    return rec


def run_one(item, level, system, user_tpl, model, effort=None):
    if level == "abstract":
        text, kind = item["abstract"], "摘要"
    else:
        text = Path(item["fulltext_path"]).read_text()[:MAX_FULLTEXT_CHARS]
        kind = "全文节选：标题、摘要、Methods、Data availability、结果中的表格"
    user = user_tpl.format(evidence_level=level, pmid=item["pmid"], pub_year=item.get("pub_year"),
                           title=item["title"], text_kind=kind, text=text)
    # 全文输入长、推理长：推理 token 也计入 max_tokens，8192 会截断 JSON（2026-12-28 实测 121/139 次截断）
    # 推理强度：默认 high（不传参数）；其他档位的结果和缓存分开存，prompt_version 带上后缀
    pv = PROMPT_VERSION + ("" if SCHEMA_VER == "v1" else f"-{SCHEMA_VER}")
    pv = pv if effort in (None, "high") else f"{pv}-effort-{effort}"
    res = chat_json(system, user, item_id=f"{level}:{item['pmid']}", prompt_version=pv, model=model,
                    max_tokens=32768 if level == "fulltext" else 8192, max_retries=3 if level == "fulltext" else 5,
                    reasoning_effort=None if effort in (None, "high") else effort)
    if res["parsed"] is None:
        return None, ["JSON 解析失败"], res
    rec = fill_fields(res["parsed"], item, level, res.get("model", model), pv)
    src = {"pmid": item["pmid"], "title": item["title"], "abstract": text}
    errs = check(rec, src)
    return rec, errs, res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--level", choices=["abstract", "fulltext"], required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--budget", type=float, default=5.0, help="本次运行的费用上限（人民币元），超过即停")
    ap.add_argument("--effort", choices=["none", "low", "high", "max"], default="high",
                    help="DeepSeek 推理强度；none 关闭思考。输出 token（含推理）是主要开销")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--schema", choices=["v1", "v2"], default="v1")
    args = ap.parse_args()
    global SCHEMA_VER
    SCHEMA_VER = args.schema

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    err_path = out.with_suffix(".errors.jsonl")
    done = set()
    if out.exists():
        done = {json.loads(l)["pmid"] for l in open(out) if l.strip()}
    items = [json.loads(l) for l in open(args.input) if l.strip()]
    if args.level == "fulltext":
        items = [x for x in items if x.get("fulltext_path") and Path(x["fulltext_path"]).exists()]
    todo = [x for x in items if x["pmid"] not in done][: args.limit]
    print(f"输入 {len(items)}，已完成 {len(done)}，本次 {len(todo)}；费用上限 ¥{args.budget}；推理强度 {args.effort}")

    system, user_tpl = build_prompts()
    spent, n_ok, n_err = 0.0, 0, 0
    with ThreadPoolExecutor(args.workers) as ex, open(out, "a") as fo, open(err_path, "a") as fe:
        futs = {ex.submit(run_one, x, args.level, system, user_tpl, args.model, args.effort): x for x in todo}
        for fut in as_completed(futs):
            x = futs[fut]
            try:
                rec, errs, res = fut.result()
            except Exception as e:
                fe.write(json.dumps({"pmid": x["pmid"], "errors": [str(e)[:300]]}, ensure_ascii=False) + "\n")
                n_err += 1
                continue
            if not res.get("cached"):
                spent += cost_cny(res.get("usage", {}))
            if rec is None:
                fe.write(json.dumps({"pmid": x["pmid"], "errors": errs + [str(res.get("finish_reason"))]},
                                    ensure_ascii=False) + "\n")
                n_err += 1
            else:
                # 校验没通过的记录也保存（带 _validation_errors），评测时可以选择剔除或保留
                if errs:
                    rec["_validation_errors"] = errs
                    fe.write(json.dumps({"pmid": x["pmid"], "errors": errs}, ensure_ascii=False) + "\n")
                    n_err += 1
                else:
                    n_ok += 1
                fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fo.flush()
            if spent > args.budget:
                print(f"达到费用上限 ¥{spent:.3f}，停止提交新任务")
                for f in futs:
                    f.cancel()
                break
            if (n_ok + n_err) % 20 == 0:
                print(f"  完成 {n_ok + n_err}/{len(todo)}，校验通过 {n_ok}，本次费用 ¥{spent:.3f}", flush=True)
    print(f"结束：通过 {n_ok}，有问题 {n_err}，本次费用 ¥{spent:.3f}")


if __name__ == "__main__":
    main()
