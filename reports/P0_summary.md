# P0 阶段结果汇总（2026-12-28）

## 结论摘要

1. **银标准及以前的任务全部完成**：
   - schema v1 冻结；
   - 铜标准领域清单：478 个论文条目，已对照 PubMed、Crossref 和语料自动核实；
   - 只给标题的铜标准：400 篇；
   - 银标准：400 篇（350 篇有目的选 + 50 篇随机对照组），全部通过校验，每篇都有 gold_priority；
   - 金标准概念验证：40 篇全文；Claude 抽检了其中 20 篇的 238 条关系。
2. **金标准可靠（E1 的锚点）**：DeepSeek 读全文抽取的关系，经 Claude 抽检，准确率为 **96.2%（95% CI 93.0–98.0%）**。最薄弱的是 COMPARES（88%）和 PRODUCES_DATASET（75%）。
3. **摘要只覆盖了全文约 20% 的信息（E1）**：以全文金标准为参考，读摘要的实体召回率只有 0.22（DeepSeek）和 0.20（Claude），方法 0.14、数据集 0.01、比较关系 0.02。论文级推荐必须用全文。
4. **便宜模型和贵模型一致度较高（E3）**：同样读摘要，DeepSeek 相对 Claude 的实体 F1 为 0.78、关系 F1 为 0.76。随机对照组低约 5 个百分点（0.73 / 0.72），说明有目的选文会高估准确率。按别名表归一后，Platform 的 F1 从 0.655 升到 0.70，相当一部分分歧来自命名不一致。
5. **铜标准的编造率上界为 7.5%（E1）**：在 Claude 不看文献列出的 478 篇论文中，426 篇确实存在，36 篇查不到，16 篇元数据有误。self_confidence 有一定校准性。
6. **泄漏集中在模型"认得"的论文上（E2）**：只看标题时，方法、平台、数据集的召回率随自报 familiarity 从 0.22（不认识）升到 0.57（熟悉）。但按知识截止日期切分看不出差别，因为截止前的论文大多数模型也不认识。
7. **前沿预测概念验证（E4 / E7）**：在 tracker 弱标签建的图上，三元组预测（截至 2025 → 2026）中带类型特征的模型 AP 为 0.215，高于无类型共现（0.168）和流行度（0.126）。DeepSeek 直接预测的 AUROC 只有 0.689，低于流行度基线（0.813）。
8. **成本**：DeepSeek 累计 $3.69（780 次调用）。读摘要每篇约 $0.0043，读全文每篇约 $0.016（按占位价格，[待核实]）。

---

## 1. 产出清单

| 产出 | 位置 | 规模 |
|---|---|---|
| schema v1 | `schema/schema_v1.md` | 6 类实体、9 类关系 |
| 抽取 prompt | `schema/prompts/extract_v1.md`、`silver_agent_v1.md` | 银标准和 DeepSeek 共用 |
| 语料 | `data/corpus/spatial_corpus.parquet`（不入库，可由脚本重建） | 19,401 篇 / 19,016 项工作 |
| 铜标准（领域级） | `annotations/bronze/domain/` | 54 条记录；论文 478、方法 339、平台 81 |
| 铜标准核实 | `annotations/bronze/verify/`、`reports/bronze_verify.md` | |
| 铜标准（只给标题） | `annotations/bronze/title_probe/` | 400 篇 |
| 银标准选文 | `annotations/silver/selection_v1.jsonl`、`reports/silver_selection.md` | 加权覆盖率 80.2%，纯随机样本只有 12.5% |
| 银标准 | `annotations/silver/silver_v1.jsonl`、`manifest.jsonl` | 400 篇；gold_priority 0/1/2/3 分别为 39/71/120/170 篇 |
| DeepSeek 读摘要 | `annotations/deepseek_abstract/silver400_extract-v1.jsonl` | 400 篇，374 篇全部通过校验 |
| 全文 | `data/fulltext/`（不入库） | 400 篇中可获取 285 篇（71%） |
| 金标准（概念验证） | `annotations/gold/gold_extract-v1.jsonl` | 按 gold_priority 排名前 40 篇 |
| 抽检 | `annotations/audit/audit_judged.jsonl`、`reports/audit_gold.md` | 20 篇、238 条关系 |

## 2. 实验结果

### E1 证据级别

- 铜标准领域清单：论文条目 exists 89.1%、not_found 7.5%、metadata_wrong 3.3%。not_found 是编造率的上界，因为 PubMed 的标题检索比较严格，记错标题的真实论文也会被判成查不到。
- 摘要和全文对比（40 篇，以 DeepSeek 读全文为参考，归一后宽松匹配）：

| 被评测方 | 实体 P | 实体 R | 方法 R | 数据集 R | COMPARES R |
|---|---|---|---|---|---|
| DeepSeek 读摘要 | 0.78 | 0.22 | 0.14 | 0.01 | 0.02 |
| Claude 读摘要（银标准） | 0.82 | 0.20 | 0.12 | 0.02 | 0.02 |

  精确率高、召回率低：摘要里写的内容，全文里基本都有；但全文里的大部分信息摘要都没写。注意：这 40 篇是 gold_priority 最高的论文，本来就是"预计全文能补充很多信息"的论文，所以全库的召回率会比这里高。随机样本上的结果要等金标准扩大后再测。

### E2 泄漏探针（只给标题 vs 银标准，373 篇非 peripheral 论文）

| familiarity | n | 实体 F1 | 方法、平台、数据集召回率 |
|---|---|---|---|
| 0 | 274 | 0.38 | 0.22 |
| 1 | 67 | 0.51 | 0.43 |
| 2 | 32 | 0.54 | 0.57 |

- 截止日期前后：实体 F1 都是 0.41。
- 截止之后的 75 篇里，没有一篇自报 familiarity 为 2。
- 对 E7 的含义：LLM 基线除了把测试窗口放在知识截止之后，还应该按 familiarity 分层报告。

### E3 模型对比（同样读摘要，DeepSeek vs Claude，400 篇）

| 分组 | 实体 F1 | 关系 F1 |
|---|---|---|
| 全部 | 0.78 | 0.76 |
| 有目的选（350） | 0.79 | 0.76 |
| 随机对照（50） | 0.73 | 0.72 |

论文级字段一致率：category 90%，in_scope 75%，new_data 84%，gold_priority 57%。

### 金标准抽检

见 `reports/audit_gold.md`。总体准确率 96.2%。主要错误模式：
- 把 Z-score 之类的通用技术当成了 Method；
- COMPARES 的 outcome 判错，因为选的 evidence 句只列出了对比对象，没写结论；
- 把数据仓库或二次打包的数据当成了新数据集。

### E4 / E7 前沿预测概念验证（tracker 弱标签图，按"工作"计首次出现）

见 `reports/forecast_poc_tracker.md` 和 `reports/llm_baseline_poc_tracker_2025.md`。下面是三元组、截至 2025 → 预测 2026 的结果：

| 模型 | AUROC | AP |
|---|---|---|
| 流行度 | 0.802 | 0.126 |
| Adamic-Adar | 0.780 | 0.136 |
| TF-IDF | 0.793 | 0.117 |
| 逻辑回归·无类型共现 | 0.824 | 0.168 |
| 逻辑回归·带类型 | **0.850** | **0.215** |

LLM 基线是在抽样的 200 个候选上单独评测的（AUROC 0.689，流行度基线 0.813），和上表的结果不能直接比较。

## 3. 局限和下一步

- 金标准只有 40 篇，而且都是 gold_priority 最高的论文；抽检只衡量了精确率。下一步按 RUNBOOK.md §3 扩大金标准，并在随机样本上测召回率。
- 预测实验目前用的是 tracker 弱标签（62 个平台、40 个任务、17 个领域）。等全量 DeepSeek 抽取完成后，换成带方法和数据集节点的图谱重跑 E4 / E5。
- T 年之后才出现的新实体（比如新平台）不在候选集里，大约有一千个正例组合因此被排除，需要在论文中讨论。
- DeepSeek 的价格和知识截止时间都需要核实。
- 标注中发现的 schema 问题已经汇总在 STATUS.md，在 schema v2 中处理。
