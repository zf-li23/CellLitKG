# CellLitKG 交接文档

> 写于 2026-12-29，供接手的智能体或负责人使用。当前状态：P0 和计划内的全部代码已完成；剩下的是重复性运行和论文写作。
> 先读本文件，再按需读：[STATUS.md](STATUS.md)（进度）→ [RUNBOOK.md](RUNBOOK.md)（命令）→ [decisions.md](decisions.md)（决策日志）→ [PLAN.md](PLAN.md)（原始计划）→ [thesis/outline.md](thesis/outline.md)（论文框架）。
> 私有补充信息在 `internal/HANDOFF_internal.md`（gitignored，只在负责人本机）。

## 1. 项目是什么

清华生命科学本科毕设（计算机辅修方向）。用大语言模型从空间组学文献中抽取带类型的知识图谱，下游任务是**按时间切分的研究前沿预测**：

- 领域级：截至 T 年建图，预测 T+1 年第一次出现的实体组合（pair；triple = 平台 × 分析任务 × 组织/疾病）。
- 论文级：给一篇新论文的背景，推荐它会用的方法 / 数据集。

研究问题 RQ1–RQ4 和实验 E1–E8 的对应关系见 PLAN.md §3 与 thesis/outline.md 第6章。

## 2. 负责人的偏好与工作约定

- **用中文**回复和写文档（代码、标识符除外）。
- 环境用 **conda**：`conda activate celllitkg`（[environment.yml](environment.yml)）。不要往其他项目的环境里装东西。
- 花钱的 API 调用（DeepSeek）**先问**；负责人给了预算后可以在预算内自行推进。推送到 GitHub 之前，此前的做法是阶段性完成即提交并推送（负责人已认可）。
- 重要决定写进 decisions.md，进度写进 STATUS.md。
- 负责人倾向于"非重复性工作由智能体做完并给出概念验证，重复性运行交给负责人照手册跑"。
- 需要时提出明确建议，而不是罗列选项。

## 3. 硬性约束（安全与公开边界）

- 仓库 **公开**（git@github.com:zf-li23/CellLitKG.git，分支 main）。`internal/` 已 gitignore，里面有私有项目信息，**永远不要提交、不要在公开文件里引用其内容**。
- **不要在任何文件或输出里写入或打印 API key**。DeepSeek key 只从环境变量 `DEEPSEEK_API_KEY` 或本机 `.env` 读取（见 `scripts/common/llm.py`）。
- 本机其他项目（tracker、VirtualCell 等）**只读**；要改先复制到本项目。
- 公开产出里不要出现"某论文不可靠"之类的评判，用"自报结果与独立评测一致/不一致"这类中性表述。
- 摘要原文可以出现在公开仓库（负责人已同意）。

## 4. 当前状态（2026-12-29）

| 产出 | 规模 / 结果 | 位置 |
|---|---|---|
| 语料 | 19,401 篇 / 19,016 项工作（预印本与正式版合并） | `data/corpus/spatial_corpus.parquet`（gitignored，可重建） |
| schema | v1 冻结（空间组学与银标准用）；v2 草案（扩展领域用，§10 为修订） | `schema/` |
| 铜标准 | 领域清单 478 个论文条目（不存在率上界 7.5%）；只给标题的探针 400 篇 | `annotations/bronze/` |
| 银标准 | 684 篇（350 有目的 + 50 随机对照 + 284 按覆盖曲线追加），全部通过校验 | `annotations/silver/silver_v1.jsonl` |
| 金标准 | 355 篇（DeepSeek high 读 PMC 全文）；Claude 两轮抽检 525 条，精度 95.2% [93.1, 96.8] | `annotations/gold/gold_extract-v1.jsonl`、`reports/audit_gold*.md` |
| 全量抽取 | 19,399 篇（DeepSeek none 档，¥58.6）；对银标准关系 F1 0.696，随机组 0.627 | `annotations/deepseek_abstract/spatial_all_extract-v1-none.jsonl` |
| 图谱 | kg_spatial_v1：18,954 篇、约 16 万条论文-实体边 | `data/kg/kg_spatial_v1/`（parquet gitignored，可重建） |
| E4 | triple 2025→2026 AUROC：带类型 0.650 / 无类型 0.617 / 流行度 0.504 | `reports/forecast_E4_*.md` |
| 论文级推荐 | 方法推荐 2025 MRR：组合 0.448 / 流行度 0.203 | `reports/recommend_*.md` |
| E5 | 精度下降比召回下降伤害大；按实测错误率 triple 损失 0.065–0.087 | `reports/E5_quality.md` |
| E1 / E2 / E3 / E6 / E8 | 均已完成 | `reports/` |
| 扩展领域语料 | 62,309 篇（去重、去掉与空间组学重叠） | `data/corpus/expansion_*`（gitignored） |
| 论文框架 | 8 章提纲 + 图表清单 | `thesis/outline.md` |

汇总表：`reports/thesis_tables.md`；图：`reports/figures/`。

## 5. 剩下的工作

1. **论文写作**：按 thesis/outline.md 末尾的待办；还缺推荐结果图和 E5 热图（在 `scripts/report/make_figures.py` 里补两节）。RQ4 的处理（保留为待补实验，还是改写进展望）等负责人决定。
2. **E7 LLM 直接预测基线全量**（花钱，负责人暂缓）：`scripts/forecast/llm_baseline.py`，命令见 RUNBOOK §5。
3. **扩展领域抽取**（花钱，负责人暂缓）：全量约 ¥188，`--since 2025` 约 ¥90；用 `--schema v2`，跑前先用 100 篇小样本重测成本（v2 prompt 更长）。然后建图 → E6。
4. **金标准继续扩大**（可选）：用全量摘要抽取结果里的 gold_priority 排序银标准以外的论文，照 RUNBOOK §3 跑。

## 6. 踩过的坑（接手前务必知道）

- **内存**：机器 15GB（WSL）。同时跑多个预测进程曾导致 WSL 与 VS Code 断联。重计算一次只跑一个，并用 `ulimit -v 9000000` 包住。`forecast.py` 在 DeepSeek 图上峰值约 1GB（前提是 `--min-node-deg 5`）。
- **长任务**：必须 `setsid nohup ... &` 启动，否则会话结束时被杀；Python 加 `-u`，否则日志被缓冲。
- **DeepSeek 计价**：人民币，每百万 token 缓存命中 ¥0.02、未命中 ¥1、输出 ¥4（推理 token 计入输出）；北京时间工作日 9:00–12:00、14:00–18:00 价格翻倍，大任务放在夜间。模型名请求 `deepseek-v4-flash`，返回的是 `deepseek-flash`，图谱里的来源字符串是 `deepseek-flash|extract-v1-effort-none`。
- **全文抽取**：推理 token 计入 max_tokens，8192 会截断 JSON；已改为 32768 并且不缓存解析失败的结果。
- **候选空间爆炸**：DeepSeek 图谱实体多，`forecast.py` 必须加 `--min-node-deg 5`；负例按度数加权抽取（均匀抽取时 AUROC 虚高到 0.96）。
- **文本基线泄漏**：论文级推荐里，查询摘要直接写出所用方法，`recommend.py` 已遮蔽候选名；改动文本特征时保持遮蔽。
- **综述**：抽检发现综述的使用/比较类边精度只有 58%，`build_kg.py` 已对综述丢弃 USES_METHOD / USES_DATASET / PERFORMS_TASK / COMPARES。
- **OLS 查询慢**（约 40 次/分钟）：`normalize.py --min-count 3` 只查常见名称（覆盖 87.5% 的提及）。
- **NCBI 偶发 SSL EOF**：`fetch_pubmed.py` 和 `fetch_pmc.py` 都有重试；Europe PMC 很慢且常 500，只作后备。
- **逐字校验**：摘要里有不间断空格等特殊空白，校验器已做空白归一化；evidence 仍需逐字复制。
- **银标准批次**：Claude 子智能体按 `schema/prompts/silver_agent_v1.md` 标注；每批写完跑 `scripts/validate_annotations.py`；批次文件可续做。
- **口径**：E4 中 tracker 与 DeepSeek 两组的候选和标签不同，不能直接比高低；E5 的标签来自 DeepSeek 原图本身，衡量的是"再加噪声"的影响。

## 7. 从零复现（新机器）

`data/corpus/`、`data/cache/`、`*.parquet`、`logs/` 都没进仓库，需要重建：

1. `conda env create -f environment.yml && conda activate celllitkg`
2. 语料依赖本机另一个只读项目（pubmed-spatial-tracker 的数据目录，路径写在 `scripts/corpus/build_corpus.py` 和 `scripts/sample_pilot.py` 顶部），换机器时改路径；`select_silver.py` 还读 VirtualCell 的 `evo_tree.json`。
3. 抽取结果（`annotations/`）已在仓库里，不需要重新调用 API；之后跑 `normalize.py` → `build_kg.py` → 实验。
4. 一键流水线：`bash scripts/run_all.sh --dry-run` 查看步骤；付费步骤默认跳过，需要 `--with-llm`。

## 8. 代码地图

| 目录 | 内容 |
|---|---|
| `scripts/corpus/` | 语料构建、PubMed 获取、扩展领域语料 |
| `scripts/bronze/` | 铜标准生成辅助与自动核验 |
| `scripts/select/` | 银标准选文、覆盖曲线 |
| `scripts/silver/` | 批次生成与合并 |
| `scripts/deepseek/` | DeepSeek 抽取（`--level abstract|fulltext`、`--effort`、`--schema v1|v2`、`--budget`）、PMC 全文获取 |
| `scripts/common/llm.py` | DeepSeek 客户端：缓存、计价、用量日志 |
| `scripts/kg/` | 归一化（别名表 + OLS）、建图 |
| `scripts/forecast/` | E4 `forecast.py`、论文级推荐 `recommend.py`、E5 `e5_quality.py`、E7 `llm_baseline.py` |
| `scripts/eval/` | E1/E3 `compare_tiers.py`、E2 `leakage.py`、抽检 `audit.py`、E6 `scaling_report.py`、E8 `case_study.py` |
| `scripts/report/make_figures.py` | 论文图表与 `reports/thesis_tables.md` |
| `scripts/run_all.sh` | 一键流水线 |
| `scripts/validate_annotations.py` | 标注校验（v1/v2） |
