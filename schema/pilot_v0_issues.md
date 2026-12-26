# schema v0 试标问题记录（15 篇，evidence_level = abstract）

> 日期：2026-12-27；标注者：claude-opus-5-5，prompt v0
> 文件：`annotations/pilot/pilot_v0_sample.jsonl`（抽样，种子 20261227）、`annotations/pilot/pilot_v0.jsonl`（标注）、`scripts/validate_annotations.py`（校验）

**结论摘要**
1. 15 篇全部通过校验：共 52 个实体、55 条关系，平均每篇约 3.7 条关系；`peripheral` 2 篇（不标关系）。
2. **随机分层抽样基本测不到方法类关系**：全部 15 篇只出现 4 个 Method 实体（其中 2 个是无名的方法类别）、2 条 COMPARES、1 条 DERIVED_FROM、0 条 USES_DATASET。银标准选文必须按领域知识结构有目的地富集方法论文和 benchmark 论文。
3. 摘要里的平台常常只写类别：14 个 Platform 中有 5 个只能标成"(unspecified)"。论文级"方法/数据集推荐"任务的真值主要来自全文（金标准），银标准主要支撑领域级组合预测。
4. 逐字引用规则必须用脚本强制检查：我自己在 15 篇里犯了 2 次（改了句首大小写、把标题词换成同义词），都由校验脚本发现。
5. 每篇输出约 1.9k 字符，**约 550–650 个输出 token**；200 篇银标准的总消耗估计约 0.4–0.6M token（含输入），在额度内（见 §5）。
6. `gold_priority` 有饱和倾向（6/15 得满分 3），已加同分排序规则。

## 1. 试标样本概况

| PMID | tracker 类别 | 重判类别 | in_scope | 实体/关系 | gold_priority |
|---|---|---|---|---|---|
| 36077630 | Research | Research | applied | 5/5 | 2 |
| 43019664 | Research | Research | applied | 5/5 | 2 |
| 28481330 | Research | **Technology** | core | 3/3 | 3 |
| 37741818 | Research | Research | applied | 3/3 | 2 |
| 41019218 | Technology | Technology | applied | 4/5 | 3 |
| 31110282 | Technology | Technology | core | 2/3 | 2 |
| 35531320 | Technology | Technology | core | 4/4 | 3 |
| 42887393 | Technology | Technology | core | 5/5 | 3 |
| 29024724 | Benchmark | Benchmark | core | 2/2 | 0 |
| 38605049 | Benchmark | Benchmark | core | 4/4 | 1 |
| 42985438 | Review | Review | **peripheral** | 0/0 | 0 |
| 27188927 | Review | Review | core | 1/1 | 0 |
| 42015541 | Data Resource | Data Resource | core | 7/7 | 3 |
| 37292462 | Data Resource | Data Resource | core | 7/8 | 3 |
| 33197026 | Protocol | Protocol | **peripheral** | 0/0 | 0 |

关系分布：PERFORMS_TASK 19、USES_PLATFORM 14、STUDIES 13、PROPOSES 2、COMPARES 2、USES_METHOD 2、PRODUCES_DATASET 2、DERIVED_FROM 1、USES_DATASET 0。

## 2. 最重要的问题和建议

### 问题 1：随机分层抽样不适合做银标准
- 现象：去重、去掉 peripheral 后的语料有 17,345 篇，其中 Research 占 60%。按类别分层后仍有 2/15 是离题论文（transcriptomics 领域在 tracker 里没有 `relevance` 字段，过滤不掉），而方法比较、方法衍生、数据集使用这几类关系几乎没有样本。
- tracker 的 `Benchmark` 类别在 proteomics 领域多是**湿实验验证**（固定液比较、抗体 panel 验证），不是计算方法 benchmark（2/2）。
- 建议：按负责人的新方案，银标准选文改为"按知识结构选"：先用 tracker 弱标签初筛（`relevance != peripheral`、有 `tags`、`has_code`），再按"任务 × 平台"格子保证覆盖，并单独富集：(a) 带 outperform/benchmark 等字样的 Technology/Benchmark 论文（试算：有代码、且摘要含这类字样的有 619 篇，其中 tracker 标为 Benchmark 的 19 篇）；(b) VirtualCell 85 个模型对应的论文，用来测 DERIVED_FROM。`sample_pilot.py` 的分层逻辑可以保留，作为"代表性"这一层的随机对照。

### 问题 2：摘要对论文级推荐任务的信息量不足
- 现象：14 个 Platform 中 5 个只能标"(unspecified)"；13 篇在范围内的论文里只有 1 篇（cp_measure）出现了有名字的、被使用的软件；数据集只在 2 篇 Data Resource 论文中出现，且都没有 GSE 编号。
- 建议：明确分工——银标准（摘要）主要评测领域级的平台、组织/疾病、任务边；方法和数据集边以金标准（全文）为主。`gold_priority` 的 `fulltext_gain` 正好用来挑出这类论文。

### 问题 3：逐字引用必须机检
- 现象：我自己在 2/15 篇里出错（"we used" 写成句首小写，原文是 "We then used"；把标题里的 "barley caryopsis" 记成 "barley grain"）。
- 已修订：schema §3 加了逐字规则，`validate_annotations.py` 检查 `evidence` 和 `mention` 都是原文子串。DeepSeek 全文抽取时出错率预计更高，P1 也要跑同一个检查。

### 问题 4：本体覆盖和"组织"判定
- 2 篇植物论文（拟南芥花序、大麦颖果/糊粉层）的组织不在 UBERON 里，需要 Plant Ontology [待核实]。已修订为"动物 UBERON，植物 PO"。
- 疾病名已经含器官（"breast carcinoma"）时再标组织是冗余的，已修订为不再单独标 Tissue。
- 泛指的 "tumor specimens" 只能标 `cancer`，对组合预测的信息量很低；暂时保留，`confidence: medium`。

### 问题 5：分析任务词表有缺口
- 生物学应用论文常做"区域间差异表达和通路分析"，tracker 词表没有对应项（PMID 28481330 只能写 OTHER）。已在词表中新增 `Differential Expression & Pathway Analysis`。
- 湿实验验证类论文（固定液、panel）基本没有可标的任务，属于预期之内。
- 扩展到单细胞领域时需要补 batch integration、perturbation prediction 等任务（v1）。

## 3. 其他歧义和处理

| 情况 | 例子（PMID） | v0 处理 |
|---|---|---|
| 本文提出但没起名的方法 | "conditional discordance framework"（42887393）；植物 ST 方案（28481330） | 不建实体，靠 gold_priority 提示读全文 |
| 与匿名 baseline 的比较 | "comparable reproducibility with the baseline method"（35531320） | 不标 COMPARES，`expected_fulltext` 记 `comparison_results` |
| 平台之间的比较 | mIF 与 mIHC 等价（37292462） | 允许 Platform→Platform 的 COMPARES |
| 样本制备手段的比较 | PAXgene vs 福尔马林（29024724） | 不建模，v0 不标 |
| URL 中的仓库名 | github.com/nadeemlab/DeepLIIF（37292462） | 不推出"使用了某方法" |
| 原文只说 "patients" | 36077630 | `organisms` 记 Homo sapiens（轻度推断，允许） |
| 综述"覆盖"某技术 | MALDI-MSI 综述（27188927） | 用 USES_PLATFORM，下游按 category 过滤 |
| tracker 标签超出摘要 | tracker 给 42015541 标了 Visium，摘要没写 | 银标准不采纳；这类差异正好可以用来评估弱标签 |
| 类别重判 | 28481330：tracker 为 Research，按"提出新方法"改为 Technology | 保留 `category_tracker` 便于对比 |

## 4. 根据试标对 schema_v0.md 的修改（文中标 **[试标修订]**）

1. Method：本文未命名的方法不建实体（§2.1）。
2. Platform：允许 "(unspecified)" 兜底节点；样本制备手段不算 Platform（§2.2）。
3. Tissue：植物用 PO；疾病已含器官时不另标组织（§2.5）。
4. 词表新增 `Differential Expression & Pathway Analysis`（§2.4）。
5. COMPARES：两边都必须是已标实体，匿名 baseline 只记入 `expected_fulltext`（§3）。
6. 逐字规则 + 必须跑校验脚本（§3）。
7. gold_priority 同分排序规则（§7）。

另外按主会话后续要求加入：`evidence_level`（none/title/abstract/fulltext）、`annotator` 对象、`familiarity`、铜标准领域级记录 `domain_inventory`（带 `self_confidence`）、`gold_priority`（替代原分诊字段）。

## 5. 耗时、输出长度和额度估算

- **输出长度**（`validate_annotations.py` 统计）：每篇平均 1,931 字符（约 237–1,114 token 区间，按 字符/3 估算）。按英文 JSON 常见的 3–3.5 字符/token，**平均约 550–650 个输出 token**；peripheral 论文约 240，内容多的 Data Resource 论文约 1,100。
- **耗时**：我无法分篇计时。15 篇的阅读和标注合计约 6–8 分钟实际时间（读摘要约 3 分钟，写出和修正约 3 分钟），即每篇约 25–30 秒；不含 schema 设计时间。
- **输入**：每篇标题 + 摘要约 300–450 token；schema 和指令约 6–8k token，一个批次只需读一次。
- **200 篇银标准估算**：输出 200 × ~0.6k ≈ 120k token；输入中，摘要约 80k，加上每批（建议 20 篇一批，共 10 批）重读指令约 70k，再加上 Claude Code 会话中上下文累积的开销（经验上 ×2–3），合计约 **0.4–0.6M token**。照此估算，额度若够，银标准可以扩到 500–1,000 篇（约 1–3M token），但需要主会话按剩余额度确认。
- 建议：每批落盘后立刻跑校验；只要校验不过就当场修，不要攒到最后。

## 6. 需要负责人决定的事

1. v0 不标 CellType 和 Gene。如果要做"细胞类型 × 平台"之类的组合，v1 需要加回来，每篇输出约多 30–50%。
2. `pub_date` 的取法（电子出版日期和出版日期中取较早者？）以及预印本和正式版合并的规则。
3. 综述是否计入"首次出现"（默认不计，只作为特征）。
4. 银标准选文时，富集方法/benchmark 论文和保持领域代表性之间的配比。
