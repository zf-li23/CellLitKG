#!/usr/bin/env bash
# CellLitKG 一键流水线（按 RUNBOOK.md 的顺序）。
#
#   建语料 → 抽取（付费，默认跳过）→ 归一化 → 建图 → E1/E3 对比 → E4 预测 → E5/E7/E8/推荐 → E6 规模化报告 → 出图
#
# 用法：
#   bash scripts/run_all.sh --dry-run                 # 只打印步骤，不执行
#   bash scripts/run_all.sh                           # 跑全部免费步骤（抽取/E7 等付费步骤跳过，直接用已有抽取结果）
#   bash scripts/run_all.sh --with-llm                # 连同 DeepSeek 付费步骤（有缓存，可续跑）
#   bash scripts/run_all.sh --from kg                 # 从某一步开始；--only figures 只跑某一步
#   bash scripts/run_all.sh --expansion --since 2023  # 另跑扩展领域（E6）：建语料、（付费）抽取、建图、预测
# 选项：
#   --skip-ols        归一化时不查 OLS（离线时用）
#   --skip-corpus     不重建空间组学语料（build_corpus.py 会访问 PubMed esummary，有缓存）
#   --no-ulimit       不设置虚拟内存上限（默认 ulimit -v 9000000，约 9 GB，防止 WSL 内存耗尽）
#   --budget-spatial N / --budget-gold N / --budget-exp N   各付费步骤的费用上限（元）
# 步骤名：corpus extract normalize kg compare e4 e5 e7 e8 recommend e6 figures
#
# 每一步结束后检查产物，缺失即停（set -e + need）；所有重进程串行执行；日志写到 logs/run_all_<步骤>.log。

set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$(pwd)

DRY=0; WITH_LLM=0; SKIP_OLS=0; SKIP_CORPUS=0; ULIMIT=1; EXPANSION=0; SINCE=""
FROM=""; ONLY=""
BUDGET_SPATIAL=110; BUDGET_GOLD=10; BUDGET_EXP=200
STEPS=(corpus extract normalize kg compare e4 e5 e7 e8 recommend e6 figures)

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --with-llm) WITH_LLM=1 ;;
    --skip-ols) SKIP_OLS=1 ;;
    --skip-corpus) SKIP_CORPUS=1 ;;
    --no-ulimit) ULIMIT=0 ;;
    --expansion) EXPANSION=1 ;;
    --since) SINCE="$2"; shift ;;
    --from) FROM="$2"; shift ;;
    --only) ONLY="$2"; shift ;;
    --budget-spatial) BUDGET_SPATIAL="$2"; shift ;;
    --budget-gold) BUDGET_GOLD="$2"; shift ;;
    --budget-exp) BUDGET_EXP="$2"; shift ;;
    -h|--help) sed -n '2,22p' "$0"; exit 0 ;;
    *) echo "未知参数：$1" >&2; exit 2 ;;
  esac
  shift
done
for s in "$FROM" "$ONLY"; do
  if [[ -n "$s" && ! " ${STEPS[*]} " =~ " $s " ]]; then echo "未知步骤：$s（可选：${STEPS[*]}）" >&2; exit 2; fi
done

# ---------- 环境 ----------
if [[ $DRY -eq 0 ]]; then
  if [[ "${CONDA_DEFAULT_ENV:-}" != "celllitkg" ]]; then
    # shellcheck disable=SC1091
    source "$HOME/miniconda3/etc/profile.d/conda.sh" && conda activate celllitkg
  fi
  if [[ $ULIMIT -eq 1 ]]; then ulimit -v 9000000; fi
fi
PY=python
mkdir -p logs reports

# ---------- 常量（与 RUNBOOK 一致） ----------
SPATIAL_CORPUS=data/corpus/spatial_corpus.parquet
SPATIAL_INPUT=data/corpus/spatial_extract_input.jsonl
SPATIAL_EXTRACT=annotations/deepseek_abstract/spatial_all_extract-v1-none.jsonl
DS_SOURCE="deepseek-flash|extract-v1-effort-none"
SILVER=annotations/silver/silver_v1.jsonl
SELECTION=annotations/silver/selection_v1.jsonl
GOLD=annotations/gold/gold_extract-v1.jsonl
DSABS400=annotations/deepseek_abstract/silver400_extract-v1.jsonl
ALIASES=data/vocab/aliases.tsv
KG=kg_spatial_v1
if [[ -n "$SINCE" ]]; then EXP_PREFIX="expansion_since${SINCE}"; else EXP_PREFIX="expansion"; fi
EXP_CORPUS=data/corpus/${EXP_PREFIX}_corpus.parquet
EXP_INPUT=data/corpus/${EXP_PREFIX}_extract_input.jsonl
EXP_EXTRACT=annotations/deepseek_abstract/${EXP_PREFIX}_extract-v2-none.jsonl
EXP_KG=kg_${EXP_PREFIX}

# ---------- 工具函数 ----------
CUR=""
started=0
should_run() {  # 根据 --from / --only 判断是否执行该步
  local s=$1
  if [[ -n "$ONLY" ]]; then [[ "$s" == "$ONLY" ]]; return; fi
  if [[ -z "$FROM" || "$s" == "$FROM" ]]; then started=1; fi
  [[ $started -eq 1 ]]
}
step() { CUR=$1; echo; echo "=================== [$1] $2 ==================="; }
run() {  # 打印并执行一条命令，输出追加到当前步骤的日志
  printf '  $'; printf ' %q' "$@"; echo
  [[ $DRY -eq 1 ]] && return 0
  "$@" 2>&1 | tee -a "logs/run_all_${CUR}.log"
  return "${PIPESTATUS[0]}"
}
paid() {  # 付费步骤：没有 --with-llm 时跳过
  if [[ $WITH_LLM -eq 1 ]]; then run "$@"; else printf '  [跳过付费步骤，需 --with-llm] '; printf ' %q' "$@"; echo; fi
}
need() {  # 检查产物存在且非空，否则停止
  for f in "$@"; do
    if [[ $DRY -eq 1 ]]; then echo "  [检查] $f"; continue; fi
    if [[ ! -s "$f" ]]; then echo "!! [$CUR] 缺少产物：$f，流水线停止" >&2; exit 1; fi
  done
}
have() { [[ -e "$1" ]]; }  # 可选脚本/文件是否存在（别人还在写的脚本，存在才跑）

echo "CellLitKG run_all：dry_run=$DRY with_llm=$WITH_LLM expansion=$EXPANSION since=${SINCE:-全部} from=${FROM:-开头} only=${ONLY:-无}"

# ---------- 1. 语料 ----------
if should_run corpus; then
  step corpus "建语料（RUNBOOK §1、§2 抽取输入；§6 扩展领域）"
  if [[ $SKIP_CORPUS -eq 0 ]]; then run $PY scripts/corpus/build_corpus.py; fi
  need "$SPATIAL_CORPUS"
  run $PY - <<'EOF'
import pandas as pd, json
df = pd.read_parquet("data/corpus/spatial_corpus.parquet")
df = df[df.has_abstract]
with open("data/corpus/spatial_extract_input.jsonl", "w") as f:
    for r in df.itertuples():
        f.write(json.dumps({"pmid": r.pmid, "title": r.title, "abstract": r.abstract, "pub_year": int(r.pub_year) if r.pub_year == r.pub_year else None,
                            "pub_date": r.pub_date, "doi": r.doi, "category_tracker": r.category}, ensure_ascii=False) + "\n")
print("spatial_extract_input.jsonl:", len(df))
EOF
  need "$SPATIAL_INPUT"
  if [[ $EXPANSION -eq 1 ]]; then
    run $PY scripts/corpus/build_expansion.py ${SINCE:+--since "$SINCE"} --write-combined
    need "$EXP_CORPUS" "$EXP_INPUT"
  fi
fi

# ---------- 2. 抽取（付费） ----------
if should_run extract; then
  step extract "DeepSeek 抽取（RUNBOOK §2 全量摘要、§3 金标准全文、§6.2 扩展领域）"
  paid $PY scripts/deepseek/extract.py --input "$SPATIAL_INPUT" --level abstract --out "$SPATIAL_EXTRACT" \
       --effort none --budget "$BUDGET_SPATIAL" --workers 32
  paid $PY scripts/deepseek/fetch_pmc.py --input annotations/silver/silver_input_v1.jsonl --silver "$SILVER" \
       --out annotations/gold/fulltext_input_ranked.jsonl
  paid $PY scripts/deepseek/extract.py --input annotations/gold/fulltext_input_ranked.jsonl --level fulltext \
       --out "$GOLD" --budget "$BUDGET_GOLD"
  if [[ $EXPANSION -eq 1 ]]; then
    paid $PY scripts/deepseek/extract.py --input "$EXP_INPUT" --level abstract --out "$EXP_EXTRACT" \
         --schema v2 --effort none --budget "$BUDGET_EXP" --workers 32
    if [[ $WITH_LLM -eq 1 ]]; then
      need "$EXP_EXTRACT"
      run $PY scripts/corpus/build_expansion.py ${SINCE:+--since "$SINCE"} --refine-from "$EXP_EXTRACT"
    fi
  fi
  need "$SPATIAL_EXTRACT"
fi

# ---------- 3. 归一化 ----------
if should_run normalize; then
  step normalize "别名表 + OLS 本体映射（RUNBOOK §4）"
  if [[ $SKIP_OLS -eq 1 ]]; then OLS=(--skip-ols); else OLS=(); fi
  run $PY scripts/kg/normalize.py --annotations "annotations/deepseek_abstract/*.jsonl" "$SILVER" "${OLS[@]}"
  need "$ALIASES"
fi

# ---------- 4. 建图 ----------
if should_run kg; then
  step kg "DuckDB/parquet 建图（RUNBOOK §4）"
  run $PY scripts/kg/build_kg.py --source tracker "$SPATIAL_EXTRACT" --name "$KG"
  need "data/kg/$KG/paper_entity.parquet" "data/kg/$KG/summary.json"
  if [[ $EXPANSION -eq 1 ]] && { [[ $DRY -eq 1 ]] || have "$EXP_EXTRACT"; }; then
    run $PY scripts/kg/build_kg.py --source "$EXP_EXTRACT" --name "$EXP_KG" --corpus "$EXP_CORPUS"
    need "data/kg/$EXP_KG/paper_entity.parquet"
  fi
fi

# ---------- 5. E1 / E3 标注对比 ----------
if should_run compare; then
  step compare "E3（DeepSeek 全量 vs 银标准）、E1（摘要 vs 全文金标准）"
  run $PY scripts/eval/compare_tiers.py --ref "$SILVER" --pred "$SPATIAL_EXTRACT" --name E3_full_none \
      --group-file "$SELECTION" --loose --aliases "$ALIASES"
  need reports/compare_E3_full_none.json
  if [[ $DRY -eq 1 ]] || have "$GOLD"; then
    run $PY scripts/eval/compare_tiers.py --ref "$GOLD" --pred "$DSABS400" --name E1_dsabs_vs_gold40 --loose --aliases "$ALIASES"
    run $PY scripts/eval/compare_tiers.py --ref "$GOLD" --pred "$SILVER" --name E1_silver_vs_gold40 --loose --aliases "$ALIASES"
    need reports/compare_E1_dsabs_vs_gold40.json reports/compare_E1_silver_vs_gold40.json
  fi
fi

# ---------- 6. E4 前沿预测 ----------
if should_run e4; then
  step e4 "E4 前沿预测（tracker / DeepSeek 来源；DeepSeek 加 --min-node-deg 5）"
  run $PY scripts/forecast/forecast.py --kg "$KG" --source tracker --name E4_tracker
  need reports/forecast_E4_tracker.csv
  run $PY scripts/forecast/forecast.py --kg "$KG" --source "$DS_SOURCE" --name E4_deepseek --min-node-deg 5
  need reports/forecast_E4_deepseek.csv
fi

# ---------- 7. E5 质量传导 ----------
if should_run e5; then
  step e5 "E5 质量传导（噪声注入 + 来源对比）"
  if [[ $DRY -eq 1 ]] || have scripts/forecast/e5_quality.py; then
    run $PY scripts/forecast/e5_quality.py --kg "$KG" --name E5_quality
    need reports/E5_quality.csv
  else echo "  scripts/forecast/e5_quality.py 不存在，跳过"; fi
fi

# ---------- 8. E7 LLM 直接预测（付费） ----------
if should_run e7; then
  step e7 "E7 LLM 直接预测基线（DeepSeek，付费）"
  if [[ $DRY -eq 1 ]] || have scripts/forecast/llm_baseline.py; then
    paid $PY scripts/forecast/llm_baseline.py --kg "$KG" --source "$DS_SOURCE" --T 2025 --mode triple --name E7 --budget 2
    if [[ $WITH_LLM -eq 1 ]]; then need reports/llm_baseline_E7_2025.md; fi
  else echo "  scripts/forecast/llm_baseline.py 不存在，跳过"; fi
fi

# ---------- 9. E8 案例分析 ----------
if should_run e8; then
  step e8 "E8 案例分析（方法衍生 / 自报 vs 独立评测 / 时间线）"
  if [[ $DRY -eq 1 ]] || have scripts/eval/case_study.py; then
    run $PY scripts/eval/case_study.py lineage
    run $PY scripts/eval/case_study.py benchmark
    run $PY scripts/eval/case_study.py timeline
    need reports/E8_lineage.md reports/E8_benchmark.md reports/E8_timeline.md
  else echo "  scripts/eval/case_study.py 不存在，跳过"; fi
fi

# ---------- 10. 论文级推荐 ----------
if should_run recommend; then
  step recommend "论文级推荐（方法 / 数据集；摘要真值与金标准真值）"
  if [[ $DRY -eq 1 ]] || have scripts/forecast/recommend.py; then
    run $PY scripts/forecast/recommend.py --kg "$KG" --source "$DS_SOURCE" --target Method --name method_ds
    run $PY scripts/forecast/recommend.py --kg "$KG" --source "$DS_SOURCE" --target Dataset --name dataset_ds
    if [[ $DRY -eq 1 ]] || have "$GOLD"; then
      run $PY scripts/forecast/recommend.py --kg "$KG" --source "$DS_SOURCE" --target Method --name method_ds_goldtruth \
          --truth-jsonl "$GOLD"
    fi
    need reports/recommend_method_ds.md reports/recommend_dataset_ds.md
  else echo "  scripts/forecast/recommend.py 不存在，跳过"; fi
fi

# ---------- 11. E6 规模化 ----------
if should_run e6; then
  step e6 "E6 规模化报告（空间组学全量；扩展领域有抽取结果时一并跑）"
  EST=()
  # 成本估算始终基于完整扩展语料（scaling_report 自己按 --since 分档）
  if [[ $DRY -eq 1 ]] || have data/corpus/expansion_corpus.parquet; then EST=(--estimate-corpus data/corpus/expansion_corpus.parquet); fi
  run $PY scripts/eval/scaling_report.py --extract "$SPATIAL_EXTRACT" --kg "$KG" --source "$DS_SOURCE" \
      --name E6_scaling_spatial "${EST[@]}"
  need reports/E6_scaling_spatial.md
  if [[ $EXPANSION -eq 1 ]] && { [[ $DRY -eq 1 ]] || have "data/kg/$EXP_KG/paper_entity.parquet"; }; then
    run $PY scripts/eval/scaling_report.py --extract "$EXP_EXTRACT" --kg "$EXP_KG" --corpus "$EXP_CORPUS" \
        --name "E6_scaling_${EXP_PREFIX}"
    run $PY scripts/forecast/forecast.py --kg "$EXP_KG" --name "E6_${EXP_PREFIX}" --corpus "$EXP_CORPUS" --min-node-deg 5
    need "reports/E6_scaling_${EXP_PREFIX}.md" "reports/forecast_E6_${EXP_PREFIX}.csv"
  fi
fi

# ---------- 12. 出图 ----------
if should_run figures; then
  step figures "论文图表与汇总表"
  run $PY scripts/report/make_figures.py
  need reports/thesis_tables.md
fi

echo
echo "完成。$([[ $DRY -eq 1 ]] && echo '（dry-run：未执行任何命令）')"
