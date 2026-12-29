# 金标准抽检第二轮（Claude 核对 DeepSeek 全文抽取，r2）

- 判定条目 287 条，来自 25 篇论文。

| 关系类型 | n | correct | wrong | unsupported | 准确率 | 95% CI |
|---|---|---|---|---|---|---|
| ALL | 287 | 271 | 13 | 3 | 94.4% | [91.1%, 96.5%] |
| COMPARES | 22 | 17 | 4 | 1 | 77.3% | [56.6%, 89.9%] |
| DERIVED_FROM | 11 | 11 | 0 | 0 | 100.0% | [74.1%, 100.0%] |
| PERFORMS_TASK | 65 | 63 | 2 | 0 | 96.9% | [89.5%, 99.2%] |
| PRODUCES_DATASET | 9 | 9 | 0 | 0 | 100.0% | [70.1%, 100.0%] |
| PROPOSES | 14 | 13 | 0 | 1 | 92.9% | [68.5%, 98.7%] |
| STUDIES | 40 | 38 | 2 | 0 | 95.0% | [83.5%, 98.6%] |
| USES_DATASET | 25 | 24 | 0 | 1 | 96.0% | [80.5%, 99.3%] |
| USES_METHOD | 56 | 51 | 5 | 0 | 91.1% | [80.7%, 96.1%] |
| USES_PLATFORM | 45 | 45 | 0 | 0 | 100.0% | [92.1%, 100.0%] |

| 错误类型 | 条数 |
|---|---|
| review_mention_as_use | 5 |
| cited_comparison | 4 |
| evidence_not_verbatim | 2 |
| peripheral_studies | 2 |
| no_comparison | 1 |
| generic_technique_as_method | 1 |
| not_used_by_paper | 1 |

## 抽样与判定口径

- 抽样：金标准 355 篇（其中 349 篇有关系），排除第一轮已抽的 20 篇后，从剩余 329 篇中按种子 20261229 随机抽 25 篇，每篇按关系类型轮流抽、最多 12 条，共 287 条。命令：
  `python scripts/eval/audit.py prep --gold annotations/gold/gold_extract-v1.jsonl --inputs annotations/gold/fulltext_input_ranked_all.jsonl --n 25 --seed 20261229 --exclude-judged annotations/audit/audit_judged.jsonl --out annotations/audit/audit_sheet_r2.jsonl`
- 判定文件：`annotations/audit/audit_judged_r2.jsonl`。`verdict` 沿用第一轮的 correct / wrong / unsupported，便于合并；另加 `support`（supported / partially / unsupported，分别对应前三者，wrong 指原文有相关内容、但按 schema 归类错了）和 `error_type`。
- 口径与第一轮一致，并严格按 schema v1：
  - `USES_METHOD` 要求本文实际运行过该方法，`PERFORMS_TASK` 要求本文做了该分析；只有 `USES_PLATFORM` 允许综述"覆盖了该技术"。
  - `COMPARES` 要求本文自己做了比较，引用别人的 benchmark 结论不算。
  - evidence 不是原文逐字子串的，按 audit.py 的定义判 unsupported，即使原文里有这件事。
- 样本里有 2 篇综述（42353773、41167886），共 24 条。

## 主要发现

1. **综述论文是主要错误来源**：24 条里只有 14 条正确（58.3%）。错误包括：把综述里介绍的方法标成 `USES_METHOD`、把介绍的分析标成 `PERFORMS_TASK`（5 条，review_mention_as_use）；把引用文献的平台比较标成本文的 `COMPARES`（4 条，cited_comparison）；还有 1 条把"比较仍是开放问题"的句子标成了 `COMPARES`。不算综述时，r2 精度为 257/263 = **97.7%** [95.1%, 99.0%]。
2. **evidence 不是逐字子串**（2 条）：原文其实支持这两条关系，但 evidence 是改写过的（如把 "it splits" 写成 "we split"）。其中 37214923 那条已经记在记录的 `_validation_errors` 里，但没有在合并进金标准前被过滤掉；40966657 那条没有被校验标出，可能是校验时用的文本或空白处理和抽检工具不一致，需要查一下。
3. **零散错误**：`STUDIES` 把次要的验证队列或敏感性分析里出现的疾病当成研究对象（2 条）；把原数据作者跑过的 MACS2 标成本文使用（1 条）；把通用统计技术 OPLS-DA 标成 Method（1 条，与第一轮的 Z-score / Min-max 是同一类错误）。

敏感性分析（r2）：

| 口径 | 正确/总数 | 精度 | 95% CI |
|---|---|---|---|
| 严格（主结果） | 271/287 | 94.4% | [91.1%, 96.5%] |
| 不计 evidence 改写 | 271/285 | 95.1% | [91.9%, 97.1%] |
| 再不计综述两类错误（内容宽松口径） | 271/276 | 98.2% | [95.8%, 99.2%] |
| 仅非综述论文 | 257/263 | 97.7% | [95.1%, 99.0%] |

## 两轮合并（r1 20 篇 + r2 25 篇）

- 判定条目 525 条，来自 45 篇论文。

| 关系类型 | n | correct | wrong | unsupported | 准确率 | 95% CI |
|---|---|---|---|---|---|---|
| ALL | 525 | 500 | 21 | 4 | 95.2% | [93.1%, 96.8%] |
| COMPARES | 56 | 47 | 8 | 1 | 83.9% | [72.2%, 91.3%] |
| DERIVED_FROM | 21 | 20 | 1 | 0 | 95.2% | [77.3%, 99.2%] |
| PERFORMS_TASK | 112 | 110 | 2 | 0 | 98.2% | [93.7%, 99.5%] |
| PRODUCES_DATASET | 17 | 15 | 2 | 0 | 88.2% | [65.7%, 96.7%] |
| PROPOSES | 36 | 35 | 0 | 1 | 97.2% | [85.8%, 99.5%] |
| STUDIES | 76 | 74 | 2 | 0 | 97.4% | [90.9%, 99.3%] |
| USES_DATASET | 46 | 45 | 0 | 1 | 97.8% | [88.7%, 99.6%] |
| USES_METHOD | 83 | 76 | 6 | 1 | 91.6% | [83.6%, 95.9%] |
| USES_PLATFORM | 78 | 78 | 0 | 0 | 100.0% | [95.3%, 100.0%] |

两轮错误类型合计。r1 的 9 条错误原本没有 error_type 字段，这里按它们的 note 手工归类：

| 错误类型 | r1 | r2 | 合计 |
|---|---|---|---|
| 通用技术被标成 Method（generic_technique_as_method） | 3 | 1 | 4 |
| 综述里的提及被标成使用或执行（review_mention_as_use） | 0 | 5 | 5 |
| 引用文献的比较或没有做比较（cited_comparison / no_comparison） | 0 | 5 | 5 |
| COMPARES 结果方向错误 | 2 | 0 | 2 |
| 仓库或转存数据被当成新数据集 | 2 | 0 | 2 |
| 背景提及或别人运行的方法被标成本文使用（not_used_by_paper） | 1 | 1 | 2 |
| evidence 不是逐字子串 | 0 | 2 | 2 |
| 次要疾病被标成研究对象（peripheral_studies） | 0 | 2 | 2 |
| DERIVED_FROM 关系错误 | 1 | 0 | 1 |

- 两轮合并的总体精度为 **500/525 = 95.2% [93.1%, 96.8%]**；只看非综述论文为 486/501 = 97.0% [95.1%, 98.2%]。
- 建议：(1) 下游构图时，对 `category = Review` 的论文只保留 `USES_PLATFORM`、`STUDIES` 和 `DERIVED_FROM`，丢掉 `USES_METHOD`、`PERFORMS_TASK` 和 `COMPARES`；或者在全文 prompt 里写明这条规则。(2) 合并前过滤带 `_validation_errors` 的关系，并查一下逐字校验为什么没标出 40966657 那条。(3) `COMPARES` 在两轮里都是精度最低的类型（合并 83.9%），用于案例分析时要人工复核。
- 本轮没有系统地记录漏标（missed），因为每篇只抽了 12 条关系，不能用来估计召回。
