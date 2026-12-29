# CellLitKG 操作手册

> 对应 PLAN.md §8。Claude 窗口结束后，负责人按这份手册用 DeepSeek 完成重复性工作。
> 所有命令都在项目根目录执行，先激活环境：`conda activate celllitkg`（建环境：`conda env create -f environment.yml`）。
> DeepSeek key 从环境变量 `DEEPSEEK_API_KEY` 读取；没有设置时依次读 `BioLitKG/.env`、`pubmed-spatial-tracker/.env`。
> 所有 LLM 调用都有缓存（`data/cache/llm/`），中断后重跑同一条命令即可续跑；费用记录在 `logs/llm_usage.jsonl`。

## 0. 价格与推理强度

`scripts/common/llm.py` 按人民币计价（DeepSeek 官网，2026-12-28 核实，deepseek-flash / V4.1-Flash）：
每百万 token 缓存命中 ¥0.02、未命中 ¥1、输出 ¥4（含推理 token）；北京时间工作日 9:00–12:00、14:00–18:00 为高峰，价格 ×2，`is_peak()` 自动处理。尽量在夜间跑大任务。

推理强度 `--effort`（none / low / high，100 篇银标准对照，宽松匹配 + 别名，关系 F1）：

| effort | 关系 F1（vs Claude 银） | 随机组 | 每篇 | 19.4k 篇估算 |
|---|---|---|---|---|
| high（默认） | 0.755 | 0.732 | ¥0.0138 | ¥267 |
| low | 0.736 | 0.683 | ¥0.009 | ¥176 |
| none | 0.683 | 0.633 | ¥0.0037 | ¥70 |

空间组学全量抽取采用 none（2026-12-29 决定，见 decisions.md）；实测约 ¥0.003/篇（全量 ¥58.6），32 并发约 400 篇/分钟。

## 1. 语料

```bash
python scripts/corpus/build_corpus.py          # tracker 三个领域合并、去重、补 PubMed 日期、合并预印本 → data/corpus/spatial_corpus.parquet
```

tracker 更新以后重跑这一条即可，esummary 有缓存。

## 2. 空间组学全量摘要抽取（E4/E5 的图谱主体）

```bash
python - <<'EOF'
import pandas as pd, json
df = pd.read_parquet("data/corpus/spatial_corpus.parquet")
df = df[df.has_abstract]
with open("data/corpus/spatial_extract_input.jsonl", "w") as f:
    for r in df.itertuples():
        f.write(json.dumps({"pmid": r.pmid, "title": r.title, "abstract": r.abstract, "pub_year": int(r.pub_year) if r.pub_year == r.pub_year else None,
                            "pub_date": r.pub_date, "doi": r.doi, "category_tracker": r.category}, ensure_ascii=False) + "\n")
EOF
python scripts/deepseek/extract.py --input data/corpus/spatial_extract_input.jsonl --level abstract \
    --out annotations/deepseek_abstract/spatial_all_extract-v1-none.jsonl --effort none --budget 110 --workers 32
```

- 实测 none 档约 ¥0.003/篇，全量约 ¥58.6；中断后重跑同一命令续跑（失败的篇会自动重试）。
- 跑完复核质量：`python scripts/eval/compare_tiers.py --ref annotations/silver/silver_v1.jsonl --pred annotations/deepseek_abstract/spatial_all_extract-v1-none.jsonl --name E3_full --group-file annotations/silver/selection_v1.jsonl`

## 3. 金标准（DeepSeek 读全文，按 gold_priority 从高到低）

```bash
# 3.1 按 gold_priority 排序后获取全文（只保留 Methods、Data availability、表格和比较相关段落）
python scripts/deepseek/fetch_pmc.py --input annotations/silver/silver_input_v1.jsonl \
    --silver annotations/silver/silver_v1.jsonl --out annotations/gold/fulltext_input_ranked.jsonl
# 3.2 全文抽取：设预算上限，边跑边看费用，再决定截断线
python scripts/deepseek/extract.py --input annotations/gold/fulltext_input_ranked.jsonl --level fulltext \
    --out annotations/gold/gold_extract-v1.jsonl --budget 10
```

- 银标准只有 400 篇。要把金标准扩大到银标准以外，先用 DeepSeek 读摘要的结果（第 2 步）里的 gold_priority 排序全库，再对排名靠前的论文跑 3.1 和 3.2。
- E1（摘要丢了多少信息）：`python scripts/eval/compare_tiers.py --ref annotations/gold/gold_extract-v1.jsonl --pred annotations/deepseek_abstract/silver400_extract-v1.jsonl --name E1_abstract_vs_fulltext --loose`

## 4. 归一化和建图

```bash
python scripts/kg/normalize.py --annotations "annotations/deepseek_abstract/*.jsonl" "annotations/silver/silver_v1.jsonl"
python scripts/kg/build_kg.py --source tracker annotations/deepseek_abstract/spatial_all_extract-v1-none.jsonl --name kg_spatial_v1
```

## 5. 实验

```bash
# E4 主实验 / E5 质量传导：不同来源建的图分别跑一遍
python scripts/forecast/forecast.py --kg kg_spatial_v1 --source tracker --name E4_tracker
python scripts/forecast/forecast.py --kg kg_spatial_v1 --source "deepseek-flash|extract-v1-effort-none" --name E4_deepseek --min-node-deg 5  # 长尾实体多，必须限制；内存峰值约 4GB，不要并行跑多个
# 论文级推荐（主任务第二部分）：方法 / 数据集推荐；--truth-jsonl 换成金标准作真值
python scripts/forecast/recommend.py --kg kg_spatial_v1 --source "deepseek-flash|extract-v1-effort-none" --target Method --T 2024 2025 --name method_ds
python scripts/forecast/recommend.py --kg kg_spatial_v1 --source "deepseek-flash|extract-v1-effort-none" --target Dataset --T 2024 2025 --name dataset_ds
python scripts/forecast/recommend.py --kg kg_spatial_v1 --source "deepseek-flash|extract-v1-effort-none" --target Method --T 2024 2025 --truth-jsonl annotations/gold/gold_extract-v1.jsonl --name method_ds_goldtruth
# E7 LLM 直接预测基线
python scripts/forecast/llm_baseline.py --kg kg_spatial_v1 --source "deepseek-flash|extract-v1-effort-none" --T 2025 --mode triple --name E7
# E2 泄漏探针
python scripts/eval/leakage.py --title annotations/bronze/title_probe/title_part1.jsonl annotations/bronze/title_probe/title_part2.jsonl \
    --silver annotations/silver/silver_v1.jsonl
# E5 质量传导：噪声注入（drop/swap/实测 P/R）+ 来源对比，标签固定取 DeepSeek 原图；完整网格 3 种子约 2.5 小时，峰值约 1 GB
python scripts/forecast/e5_quality.py --name E5_quality        # 冒烟：--seeds 1 --drop 0 0.4 --swap 0 --measured all
```

```bash
# E8 案例分析（只读 VirtualCell 笔记；不调用 API）→ reports/E8_{lineage,benchmark,timeline}.md
python scripts/eval/case_study.py lineage      # VirtualCell 衍生参考子图（另存 data/vocab/virtualcell_lineage.tsv）vs DERIVED_FROM
python scripts/eval/case_study.py benchmark    # 方法自报 vs 独立 Benchmark（金 > 银 > 摘要全量）
python scripts/eval/case_study.py timeline     # 默认 Visium MERFISH Xenium CODEX cell2location Tangram SpaGCN；图存 reports/figures/E8_timeline_counts.png
```

## 6. 扩展领域（单细胞 + 空间 + ATAC，只用 DeepSeek）

```bash
python scripts/corpus/fetch_pubmed.py --name sc_spatial_atac --count-only     # 2026-12-28 实测 76,823 篇
python scripts/corpus/fetch_pubmed.py --name sc_spatial_atac                  # → data/corpus/sc_spatial_atac_raw.parquet
```

之后的步骤（扩展领域只用 DeepSeek，不需要 tracker 弱标签，图谱完全来自抽取）：

```bash
# 6.1 生成抽取输入（同第 2 步，把语料换成 sc_spatial_atac_raw.parquet；category_tracker 留空）
# 6.2 摘要抽取
python scripts/deepseek/extract.py --input data/corpus/sc_spatial_atac_extract_input.jsonl --level abstract \
    --out annotations/deepseek_abstract/sc_spatial_atac_extract-v1.jsonl --budget 400 --workers 8
# 6.3 建图和预测：用 --corpus 指定扩展语料
python scripts/kg/build_kg.py --source annotations/deepseek_abstract/sc_spatial_atac_extract-v1.jsonl \
    --name kg_sc_spatial_atac --corpus data/corpus/sc_spatial_atac_raw.parquet
python scripts/forecast/forecast.py --kg kg_sc_spatial_atac --name E6_expanded --corpus data/corpus/sc_spatial_atac_raw.parquet
```

- 规模约 7.7 万篇 × $0.0043 ≈ $330（按占位价格），务必先核实价格，用 `--limit` 分段跑。
- E6 对比：同一套流程在两个领域上的单篇成本和耗时（`logs/llm_usage.jsonl`）、别名冲突数、预测效果；以及只在空间组学子集上评测时，加入单细胞文献能不能提升预测（"方法从单细胞迁移到空间组学"）。
- 开始之前先补充受控任务词表里的单细胞任务（见 STATUS.md），升级到 schema v2，prompt_version 也要相应升级。

## 7. 一键流水线与收尾脚本

```bash
bash scripts/run_all.sh --dry-run                  # 先看要执行哪些步骤
bash scripts/run_all.sh                            # 免费步骤全跑（抽取、E7 等付费步骤跳过，用已有抽取结果）
bash scripts/run_all.sh --with-llm                 # 连同 DeepSeek 付费步骤（有缓存，可续跑；--budget-spatial/--budget-gold/--budget-exp 设上限）
bash scripts/run_all.sh --from kg                  # 从某步开始；--only figures 只跑一步
bash scripts/run_all.sh --expansion --since 2023   # 加上扩展领域（E6）：建语料 →（付费）抽取 → 建图 → 预测 → 规模化报告
```

- 步骤：corpus → extract → normalize → kg → compare(E1/E3) → e4 → e5 → e7 → e8 → recommend → e6 → figures。每步检查产物，缺失即停；重进程串行；默认 `ulimit -v 9000000`；日志在 `logs/run_all_<步骤>.log`。E5/E8/推荐脚本存在才跑。`--skip-ols` 离线归一化，`--skip-corpus` 不重建空间组学语料。
- **扩展领域语料**（代替 6.1）：`python scripts/corpus/build_expansion.py [--since 2023] [--write-combined]`
  去掉无摘要、勘误/评论/社论等和与空间组学语料重复（PMID/DOI/标题）的论文，按 pubtypes/期刊/标题规则推出类别（`category_source` 标明 pubtype/journal/title/default），合并预印本得到 work_id；
  输出 `data/corpus/expansion[_since<Y>]_corpus.parquet`（build_kg/forecast 的 `--corpus`）、`..._extract_input.jsonl`（extract.py 的 `--input`）、`..._summary.json`；`--write-combined` 另写空间+扩展的并集 `combined_corpus.parquet`（迁移实验用）。
  抽取完成后 `--refine-from <抽取输出.jsonl>` 把 default 类别换成模型判定的类别。2026-12-29 实测：76,835 → 去重/过滤后 62,309 篇（与空间组学重叠 12,823 篇）。
- **E6 规模化报告**：`python scripts/eval/scaling_report.py --extract <抽取.jsonl> --kg <图谱> [--source ...] --name <名> [--estimate-corpus data/corpus/expansion_corpus.parquet]`
  报告每篇成本/吞吐（logs/llm_usage.jsonl）、校验错误率与类型、实体数增长（Heaps β）、别名冲突（同 key 多表述 + rapidfuzz 相似 key 候选，候选对另存 CSV，可确认后补进 aliases.tsv），以及扩展领域按 --since 分档的成本估算。空间组学全量结果见 `reports/E6_scaling_spatial.md`。
- **论文图表**：`python scripts/report/make_figures.py` → `reports/figures/fig1–6*.png` 和 `reports/thesis_tables.md`（E1/E3、推理强度、E2、覆盖曲线、E4/E5、抽检、E6/E7/E8/推荐）；缺结果的项标"待跑"。图依赖 matplotlib（已加入 environment.yml；现有环境 `pip install matplotlib`）。
