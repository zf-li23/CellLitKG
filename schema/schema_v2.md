# CellLitKG 抽取 schema v2（扩展领域用）

> 版本：v2（2026-12-29）。正文沿用 v1，**§10 的修订优先于正文**；空间组学全量抽取和银标准仍用 v1（保证 E3 可比），扩展领域（单细胞 + 空间 + ATAC）用 v2。v1 原说明：在 v0（已按 15 篇试标修订，修订处标 **[试标修订]**，详见 `pilot_v0_issues.md`）的基础上，按 PLAN.md §10 的默认值定稿，改动处标 **[v1]**。银标准及之后的所有标注都用 v1；改动需要升版本号并记入 decisions.md。
> 适用：铜（Claude 无文献 / 只给标题）、银（Claude 读摘要）、金（DeepSeek 读全文）三级标注，**同一套输出格式**。

**结论摘要**
1. 实体 6 类：`Method`、`Platform`、`Dataset`、`AnalysisTask`、`Tissue`、`Disease`，外加隐式的 `Paper`。CellType、Gene、Metric 在 v0/v1 **不作为实体**（Metric 只作为比较关系的属性）。
2. 关系 9 类：`PROPOSES`、`USES_METHOD`、`USES_PLATFORM`、`USES_DATASET`、`PRODUCES_DATASET`、`STUDIES`、`PERFORMS_TASK`（论文为头），以及 `COMPARES`、`DERIVED_FROM`（方法/平台之间）。
3. 每条关系都挂在一篇论文上（PMID + 年份），带 `evidence`（原文片段，必须是原文的精确子串）、`confidence`（high/medium/low），记录级带 `schema_version`、`annotator`（模型、prompt 版本、日期）和 `evidence_level`（none/title/abstract/fulltext）。
4. 标注者只输出**本体标签名**，不输出本体 ID；ID 由脚本查 OLS 等服务确定性映射，避免 LLM 编造 ID。方法/平台用项目自建别名表归一。
5. 银标准每篇给 `gold_priority`（0–3 = 三个 0/1 子项之和），决定哪些论文优先用全文进入金标准。
6. `in_scope = peripheral` 的论文只填论文级字段，不标关系（试标中 15 篇有 2 篇属于这种情况）。
7. 铜标准另有一种领域级记录 `domain_inventory`，复用同样的实体和关系对象，论文条目带 `self_confidence`，供后续自动核验是否真实存在。

---

## 1. 设计原则

- **只保留下游任务用得到的部分**。领域级前沿预测需要"平台 × 组织/疾病 × 分析任务"，论文级推荐需要"论文 → 方法/数据集"，案例分析需要"方法比较、方法衍生"。其余（基因、细胞类型、通路、实验结论）v0 一律不标。
- **只标原文有依据的内容**（`abstract` / `fulltext` 级）。不能用背景知识补全平台型号、数据集编号、方法名。
- **宁缺毋滥**：拿不准的关系，要么不标，要么 `confidence: low`。

## 2. 实体类型

所有实体对象的通用字段：`id`（记录内局部编号，如 `e1`）、`type`、`mention`（原文写法，`none`/`title` 级可与 norm 相同）、`norm`（归一后的规范名，见 §6）、`attrs`（可选，按类型）。

### 2.1 Method（计算方法 / 软件 / 模型）
- **定义**：有名字的计算方法、算法、软件包、深度学习模型、基础模型、分析流程。
- **判定规则**：
  - 必须有**专有名称**（如 cp_measure、CellProfiler、scGPT）。
  - 没有名字的方法类别（"GAN approaches"、"style transfer"）只在它是**本文核心方法**时标注，`attrs.kind = "method_class"`；否则不标。
  - 论文自己提出但没有起名的方法（"a conditional discordance framework"）**不标**实体 **[试标修订]**：它无法被别的论文复用，对推荐任务没有价值。
- **attrs**：
  - `kind`：`software` | `model` | `foundation_model` | `pipeline` | `method_class`
  - `modalities`：列表，取值见 §2.8，对齐 VirtualCell `evo_tree.json` 的 `modalities` 键。
- 正例："we introduce cp_measure, a Python library"（PMID 41019218）→ `cp_measure`, kind=software。
- 反例：统计检验（t-test、FDR 校正）、通用编程环境（Python、R），不标；"current tools like CellProfiler"（同篇背景句）本身**不构成使用**，但该篇后文与它做了比较，所以 CellProfiler 作为比较对象被标注。

### 2.2 Platform（实验平台 / 检测技术）
- **定义**：产生单细胞或空间分辨组学数据的实验技术、商业平台或检测体系，包括成像质谱（MALDI-MSI 等）、多重免疫荧光/免疫组化、原位杂交类空间转录组技术、scRNA-seq / scATAC-seq（扩展领域）。
- **判定规则**：
  - 原文点名的具体技术（Visium、Xenium、MALDI-MSI、mIHC），`norm` 优先取 tracker `domains.py` 的技术名。
  - 原文只说类别（"spatial transcriptomics"、"spatial metabolomics"）时，标为 `norm = "Spatial transcriptomics (unspecified)"` 这类**未指定平台** **[试标修订]**，`confidence` 不降；全文级再细化。
  - 非单细胞、非空间的检测（bulk RNA-seq、SWATH 蛋白组、Western blot、常规 H&E、单重 IHC）**不标**。
  - 样本制备手段（固定液、包埋方式，如 PAXgene vs 福尔马林）**不是 Platform**，v0 不标 **[试标修订]**。
- **attrs**：`modality`（单值，取值见 §2.8）。
- 正例："applied to Xenium spatial transcriptomics data"（PMID 42887393）→ `Xenium`。
- 反例："complemented with RNA-sequencing"（PMID 37741818）——是否单细胞不明，不标。

### 2.3 Dataset（数据集）
- **定义**：可以被其他研究复用的、可识别的数据集合。
- **判定规则**：必须满足其一：有 accession（GSE/GSM 等）、有 URL/DOI、或有**专有名称**（"DLPFC dataset"、某 atlas 的名字）。"we profiled 18 sections" 这种匿名数据**不标实体**，只在论文级 `new_data: true` 里体现。
- **attrs**：`accession`（列表）、`url`（字符串）。只能抄原文，不能凭记忆补。
- 正例：barley 4D 图谱 + 原文给出的浏览器 URL（PMID 42015541）。
- 反例：URL 里出现的仓库名（"github.com/nadeemlab/DeepLIIF"，PMID 37292462）不能据此推出"使用了 DeepLIIF 方法"。

### 2.4 AnalysisTask（分析任务，受控词表）
- **定义**：论文实际执行的数据分析任务。`norm` 必须取自下表；表中没有的写 `OTHER:<简短英文>`，供 v1 扩充词表。
- **判定规则**：本文**做了**这个分析（摘要有动作或结果描述），而不是仅在背景中提到。Benchmark 本身不是任务（用 `category` 和 `COMPARES` 表达）；"深度学习/基础模型"不是任务（用 Method 的 `kind` 表达）。

| norm | 对应 tracker 标签（transcriptomics / proteomics / multiomics） |
|---|---|
| Spatial Domain Identification | Spatial Domain Identification / Tissue Architecture / Spatial Domain Identification |
| Spatially Variable Genes | Spatially Variable Genes / – / – |
| Cell-Type Deconvolution | Cell-Type Deconvolution / – / Cell-Type Annotation & Deconvolution |
| Cell Type Annotation & Phenotyping | – / Cell Phenotyping / Cell-Type Annotation & Deconvolution |
| Cell-Cell Communication & Interaction | Cell-Cell Communication / Cell-Cell Interaction / Cell-Cell Communication |
| Niche & Microenvironment | Niche & Microenvironment / Spatial Neighborhood & Niche / Niche & Microenvironment |
| Spatial Statistics | – / Spatial Statistics / – |
| Spatial Trajectory Inference | Spatial Trajectory Inference / – / – |
| Spatial Alignment & Integration | Spatial Integration / – / Spatial Registration & Alignment |
| Multi-Omics Integration | Multi-Omics Integration / Multi-Modal Integration / Multi-Omics Integration |
| Cross-Modal Prediction | – / – / Cross-Modal Prediction |
| Gene Imputation & Resolution Enhancement | Gene Imputation / – / – |
| Gene Regulation & Co-Expression | Spatial Co-Expression / – / Gene Regulation & Chromatin |
| Cell Segmentation | Image-Based Analysis（部分）/ Cell Segmentation / – |
| Image Processing & Feature Extraction | Image-Based Analysis / Image Preprocessing / – |
| 3D Reconstruction | 3D Reconstruction（三者均有） |
| Metabolic Mapping | – / – / Metabolic Mapping |
| Biomarker & Prognosis | – / Biomarker & Prognosis / – |
| Clinical Response Prediction | – / Clinical Response Prediction / – |
| Antibody Panel Design & Validation | – / Antibody Panel Design & Validation / – |
| Preprocessing & QC | Spatial Preprocessing / – / Preprocessing & QC |
| Data Simulation | Spatial Data Simulation / – / – |
| Differential Expression & Pathway Analysis **[试标修订]** | –（tracker 无对应标签） |

不映射的 tracker 标签：`Benchmarking & Evaluation`（→ category）、`Foundation / Deep Learning Model`（→ Method.kind）。扩展到单细胞领域时预计要加 batch integration、perturbation prediction 等任务（v1 再定）。

### 2.5 Tissue（组织 / 器官 / 胚胎结构）
- **定义**：研究对象所在的解剖结构。动物 → UBERON；**植物 → Plant Ontology（PO）[待核实] [试标修订]**。
- **判定规则**：
  - 写到能确定的最细层级（"renal cortex" 优于 "kidney"，但不要为了细化而猜）。
  - 疾病名本身已经含器官时（"breast carcinoma"），**不再单独标 Tissue** **[试标修订]**，组织由疾病本体推出。
  - 细胞系（HK-2）、细胞类型（astrocyte）不标。
- 正例："in the mouse retina"（PMID 31110282）→ `retina`。
- 反例："fifty-six samples from seven mice organs"（PMID 29024724）——器官未点名，不标。

### 2.6 Disease（疾病）
- **定义**：研究的疾病或病理状态，归一到 MONDO（DOID 通过 MONDO 的交叉引用获得）。
- **判定规则**：取原文中最具体的疾病名作为 `norm`（"metastatic colorectal cancer"），映射脚本找不到时再回退到上位词。泛指的 "tumor" / "cancer" 标为 `cancer`，`confidence: medium`。毒性损伤等病理状态也算（"nephrotoxicity"）。
- 反例：综述中"for immunotherapy"之类的应用前景，不标。

### 2.7 Paper（隐式实体）
不进 `entities` 列表，在关系里用 `"P"` 指代本记录的论文。论文级字段见 §5。

### 2.8 模态取值（Method.attrs.modalities / Platform.attrs.modality 共用）
`scRNA-seq`、`scATAC-seq`、`Spatial Transcriptomics`、`Spatial Proteomics`、`Spatial Metabolomics`（含 lipid / glycan）、`Spatial Epigenomics`、`Histology / Image`、`Perturbation`、`Text`、`Multi-omics`。
与 VirtualCell 的对应：`rna`→scRNA-seq，`atac`→scATAC-seq，`st`→Spatial Transcriptomics，`sp`→Spatial Proteomics，`rna_pert`→scRNA-seq+Perturbation，`*_text`→…+Text，`rna_atac` 等组合模态 → 多值列表。

## 3. 关系类型

关系对象字段：`type`、`head`、`tail`（实体 id 或 `"P"`）、`attrs`（可选）、`evidence`（原文精确子串，≤300 字符；`none`/`title` 级为 `null`）、`confidence`（high/medium/low）。

**逐字规则 [试标修订]**：`abstract`/`fulltext` 级的 `evidence` 和实体 `mention` 都必须是原文的**逐字子串**（大小写、标点都不改，不拼接两处文字）。试标中 15 篇出现 2 处违规（改了句首词、把标题里的 "caryopsis" 写成 "grain"），都由 `scripts/validate_annotations.py` 发现；每批标注后必须跑这个脚本。

同一 (type, head, tail) 只出一条，`evidence` 取最能说明问题的一句。

| 关系 | 头 → 尾 | 定义与判定 | 正例（PMID） | 反例 |
|---|---|---|---|---|
| `PROPOSES` | P → Method/Platform | 本文首次提出该方法或技术（"we introduce / present / develop X"）。数据集用 `PRODUCES_DATASET`。 | "we introduce cp_measure"（41019218）；"we introduce ... (SABER)"（31110282） | 对已有方法的应用；没有名字的方法 |
| `USES_METHOD` | P → Method | 本文实际运行了该方法。**被 `COMPARES` 涉及的方法默认视为被使用，不必重复标**（展开时自动补）。 | "employing generative adversarial network (GAN) approaches"（35531320） | 背景句"tools like X exist" |
| `USES_PLATFORM` | P → Platform | 本文的数据由该平台产生，或分析了该平台的数据。综述中"覆盖了该技术"也用此关系（下游按 `category=Review` 过滤）。 | "Multiplex fluorescent immunohistochemistry (mfIHC) was performed on 149 patients"（36077630） | 仅在展望中提到的技术 |
| `USES_DATASET` | P → Dataset | 使用了已有的、可识别的数据集。 | —（试标 15 篇中没有出现） | 匿名数据 |
| `PRODUCES_DATASET` | P → Dataset | 本文发布了新的可识别数据集。 | barley 4D atlas（42015541） | 只说"generated data"、没给名字或链接 |
| `STUDIES` | P → Tissue/Disease | 研究对象是该组织或疾病。 | "renal metabolic heterogeneity"（43019664）→ kidney | 疾病名已含器官时不再另标组织 |
| `PERFORMS_TASK` | P → AnalysisTask | 本文执行了该分析任务（§2.4）。 | "Trajectory analysis of aleurone tissue"（42015541） | Benchmark 本身 |
| `COMPARES` | Method→Method 或 Platform→Platform | 本文对两者做了直接比较。**两边都必须是已标注的实体**；一边匿名（"the baseline method"）就不标，并在 `gold_priority_detail.expected_fulltext` 里写 `comparison_results` **[试标修订]**。 | "cp_measure features retain high fidelity with CellProfiler features"（41019218） | 与未命名 baseline 的比较 |
| `DERIVED_FROM` | Method→Method（或 Platform→Platform） | 原文明确说 A 基于、扩展、移植、继续预训练 B。 | "extracts CellProfiler's core measurement capabilities into a modular ... tool"（41019218） | 只是"受启发"或同属一类 |

**`COMPARES.attrs`**：
- `outcome`：`head_better` | `tail_better` | `comparable` | `mixed` | `unclear`（头放本文提出的一方）
- `metric`：原文中的指标名，没有则 `null`
- `dataset`：Dataset 实体 id 或 `null`；`task`：AnalysisTask 实体 id 或 `null`

**`DERIVED_FROM.attrs.subtype`**（对齐 VirtualCell 笔记"相关工作"中的表述）：
- `extends`：同一路线的直接后继（"direct predecessor"，如 C2S-Scale ← Cell2Sentence）
- `continual_pretrain`：在 B 的权重上继续预训练/微调（如 scGPT-spatial ← scGPT）
- `adopts_component`：沿用 B 的关键组件（tokenisation、目标函数等，如 Nicheformer ← Geneformer）
- `reimplements`：把 B 的功能移植或重写（如 cp_measure ← CellProfiler）
- `uses_frozen`：不训练，直接调用 B（VirtualCell 模板中的 "no training (uses <model>)"）

注：`evo_tree.json` 本身只给节点、主干和模态，**没有显式的父子边**；衍生关系的金标准需要从 VirtualCell 各篇笔记 §5 的链接和措辞中整理（P1 再做）。

## 4. 不标的情况（汇总）

1. 背景、动机、展望中的提及（"existing tools like X"、"may be useful for immunotherapy"）。
2. 未命名的本文方法；与未命名 baseline 的比较。
3. bulk 检测、常规病理染色、样本制备手段、统计检验、通用编程环境。
4. 基因、蛋白、细胞类型、通路、细胞系、实验结论（v0 不做；如果负责人决定要，见 issues 文档的待决事项）。
5. URL 或仓库名中出现、但原文没说明作用的方法名。
6. `in_scope = peripheral` 的论文：只填论文级字段，`entities`、`relations` 置空。

## 5. 记录结构（JSONL，每行一条记录）

### 5.1 论文级记录 `record_type = "paper"`（铜-标题探针 / 银 / 金 共用）

| 字段 | 类型 | 说明 |
|---|---|---|
| `record_type` | `"paper"` | |
| `schema_version` | `"v1"` | 试标文件仍为 `"v0"` |
| `evidence_level` | `title` \| `abstract` \| `fulltext` | 标注时看到的文本 |
| `annotator` | object | `{model, prompt_version, date}`，如 `{"model":"claude-opus-5-5","prompt_version":"v0","date":"2026-12-27"}` |
| `pmid` | string | 必填 |
| `doi` | string \| null | 来自 PubMed，不由模型生成 |
| `title` | string | |
| `pub_year` | int | 时间切分用的日期（见 §5.4） |
| `pub_date` | string \| null | `YYYY-MM-DD`。**[v1]** 不由标注者填写，由 `scripts/corpus/build_corpus.py` 从 PubMed 补全后在合并时写入；标注输出里可以为 null |
| `category` | enum | 标注者重新判定：Research / Technology / Benchmark / Review / Data Resource / Protocol |
| `category_tracker` | string \| null | tracker 的弱标签，抽样脚本带入，便于对比 |
| `in_scope` | `core` \| `applied` \| `peripheral` | 定义沿用 tracker `RELEVANCE_FIELD`，扩展到所有空间/单细胞组学 |
| `organisms` | string[] | 物种拉丁名（"Mus musculus"）；原文写 "patients" 可记 Homo sapiens |
| `new_data` | bool \| null | 是否产生了新的单细胞/空间组学数据 |
| `familiarity` | 0 \| 1 \| 2 \| null | 标注模型是否认得这篇论文（0 不认识 / 1 有印象 / 2 熟悉）。`title` 级必填；`abstract` 级也填（成本可以忽略，可用于泄漏分析）；`fulltext` 级可为 null |
| `entities` | object[] | §2 |
| `relations` | object[] | §3 |
| `gold_priority` | 0–3 \| null | 仅 `abstract` 级必填，见 §7 |
| `gold_priority_detail` | object \| null | `{fulltext_gain, representativeness, task_relevance, expected_fulltext, note}` |

`title` 级（铜标准论文级探针）的额外约定：只给标题和年份；`evidence` 一律为 `null`；`mention` 填模型推断的名称；`confidence` 表示模型对推断的把握；`gold_priority` 为 null。

### 5.2 领域级记录 `record_type = "domain_inventory"`（铜标准，`evidence_level = "none"`）

模型凭自身知识列出领域的知识结构。复用 §2 的实体对象和 §3 的关系对象，另加论文条目：

| 字段 | 类型 | 说明 |
|---|---|---|
| `record_type` | `"domain_inventory"` | |
| `schema_version`、`evidence_level`（= `none`）、`annotator` | | 同上 |
| `scope` | string | 本次清点的范围，例如 `"spatial transcriptomics / Cell-Type Deconvolution"`；建议按"子领域 × 任务"分多条记录输出，单条不宜过长 |
| `papers` | object[] | `{id:"p1", title, year, doi|null, venue|null, self_confidence}`；`self_confidence` 为 0–1 的数，表示"这篇论文真实存在且信息正确"的把握。不确定 DOI 就写 null，**不要编** |
| `entities` | object[] | Method 额外可带 `attrs.year`（首次发表年）；Platform 可带 `attrs.year` |
| `relations` | object[] | 头可以是论文条目 id（如 `"p1"`）。常用：`p → PROPOSES → Method/Platform`、`p → PRODUCES_DATASET`、`Method → DERIVED_FROM → Method`、`Method → COMPARES → Method`（来自 benchmark 论文 `p` 时在 `attrs.source_paper` 写 `"p3"`）、`p → PERFORMS_TASK`。`evidence` 为 null |

领域级记录没有 `category` 字段；论文条目改用 `kind` 区分类型：`method` / `platform` / `benchmark` / `dataset` / `review`。

后续自动核验：用 PubMed / Crossref 按标题和 DOI 查询每个论文条目，得到"存在 / 不存在 / 元数据有误"，再与 `self_confidence` 做校准分析。

### 5.3 各级字段差异一览

| 字段 | none（领域） | title | abstract | fulltext |
|---|---|---|---|---|
| `evidence` | null | null | 必填 | 必填 |
| `familiarity` | — | 必填 | 必填 | 可空 |
| `gold_priority` | — | null | 必填 | null |
| `self_confidence` | 论文条目必填 | — | — | — |

### 5.4 日期与溯源

- **时间切分**：前沿预测按年份切分，泄漏探针（E2）按月份切分。**[v1]** `pub_date` = PubMed 的电子出版日期与出版日期中较早的一个；PubMed 没有日期时退回 tracker 的年份，并记 `pub_date_source = tracker_year`。预印本（PubMed 收录的 arXiv / bioRxiv 记录）日期通常早于正式版，同一工作的预印本和正式版要在 P1 合并，避免"首次出现"被提前或重复计算。**[v1]** 合并规则：按 DOI 和归一化标题匹配，日期取较早的一个。
- **[v1] 首次出现**：`category = Review` 的论文不算任何边的首次出现，只作为预测特征。
- **每条边的溯源** = 记录级的 `pmid`、`pub_year`、`evidence_level`、`annotator` + 关系级的 `evidence`、`confidence`。把 JSONL 展平成边表时，这些字段复制到每一行。
- `confidence` 映射为数值时：high=0.9，medium=0.6，low=0.3（仅作排序用，不代表校准后的概率）。

## 6. 归一化策略

| 实体 | 目标 | 方法 |
|---|---|---|
| Tissue | UBERON（动物）、PO（植物）[待核实] | 标注者只给规范标签名；脚本用 EBI OLS4 按标签/同义词精确匹配，匹配不上的人工处理。不让 LLM 直接写 ID |
| Disease | MONDO（DOID 通过 MONDO 交叉引用） | 同上；找不到时回退到上位词 |
| Organism | NCBI Taxonomy [待核实] | 拉丁名精确匹配 |
| CellType / Gene | CL / HGNC | **[v1]** v1 仍不标（额度紧，前沿预测的核心组合用不到）；以后若加入，同样只输出标签/符号再映射 |
| Method | 项目别名表 `vocab/methods.tsv`（P1 建） | 种子：VirtualCell 85 个节点名 + 标注中出现的名称。匹配时忽略大小写、空格、连字符；**带后缀的变体是不同实体**（scGPT-spatial ≠ scGPT，用 `DERIVED_FROM` 连接） |
| Platform | 项目别名表 `vocab/platforms.tsv` | 种子：tracker `domains.py` 三个领域的 `technologies`；"(unspecified)" 类作为每个模态的兜底节点 |
| AnalysisTask | §2.4 受控词表 | `OTHER:*` 定期合并进词表 |
| Dataset | accession 优先，其次 URL，其次名称 | GEO 编号用正则 `GSE\d+` 提取；其他库的编号格式 [待核实] |

已核实的 ID 格式（只用于映射脚本，标注者不需要写）：OBO 本体 ID 形如 `UBERON:0000948`，对应 PURL `http://purl.obolibrary.org/obo/UBERON_0000948`；`CL:0000236` 是 B cell；`MONDO:0005015` 是 diabetes mellitus；HGNC ID 形如 `HGNC:1097`（BRAF）。

## 7. gold_priority（银标准专用，替代原"是否读全文"分诊字段）

`gold_priority = fulltext_gain + representativeness + task_relevance`，三项各取 0 或 1；`in_scope = peripheral` 时直接为 0。

| 子项 | 记 1 的条件 |
|---|---|
| `fulltext_gain` | 预计全文能补充**摘要中缺失**的关系，至少一类：`tool_list`（具体软件/方法清单）、`dataset_accessions`（GSE 等编号或数据来源）、`comparison_results`（比较结果表、与命名 baseline 的对比）、`platform_details`（摘要只写了"spatial transcriptomics"之类的未指定平台）、`method_lineage`（方法衍生细节） |
| `representativeness` | 论文本身是领域知识结构中的节点：提出了有名字的方法/平台/数据集，或是系统性 benchmark，或是某个"平台 × 组织/疾病 × 任务"组合的早期代表 |
| `task_relevance` | 论文的关系直接服务于下游任务：会产生 Method/Dataset 边（论文级推荐的真值），或带来新的平台 × 组织/疾病 × 任务组合 |

`gold_priority_detail.expected_fulltext` 列出上表的类别名；`note` 一句话说明理由（≤30 词）。
经验参考（试标）：综述、实验 protocol、peripheral 论文多为 0–1；提出方法或数据资源、但摘要信息不全的论文多为 3。

**同分排序 [试标修订]**：试标 15 篇中 6 篇得 3 分，分数容易饱和。金标准按分数从高到低取文献时，同分内按 `len(expected_fulltext)` 降序、再按 `pub_year` 升序（早期论文对时间切分更关键）排序。

## 8. 完整示例（银标准，PMID 41019218）

```json
{"record_type":"paper","schema_version":"v1","evidence_level":"abstract",
 "annotator":{"model":"claude-opus-5-5","prompt_version":"v1","date":"2026-12-27"},
 "pmid":"41019218","doi":null,"title":"cp_measure: API-first feature extraction for image-based profiling workflows.",
 "pub_year":2025,"pub_date":null,"category":"Technology","category_tracker":"Technology",
 "in_scope":"applied","organisms":[],"new_data":false,"familiarity":0,
 "entities":[
  {"id":"e1","type":"Method","mention":"cp_measure","norm":"cp_measure","attrs":{"kind":"software","modalities":["Histology / Image"]}},
  {"id":"e2","type":"Method","mention":"CellProfiler","norm":"CellProfiler","attrs":{"kind":"software","modalities":["Histology / Image"]}},
  {"id":"e3","type":"Platform","mention":"spatial transcriptomics","norm":"Spatial transcriptomics (unspecified)","attrs":{"modality":"Spatial Transcriptomics"}},
  {"id":"e4","type":"AnalysisTask","mention":"feature extraction","norm":"Image Processing & Feature Extraction"}],
 "relations":[
  {"type":"PROPOSES","head":"P","tail":"e1","evidence":"Here we introduce cp_measure, a Python library","confidence":"high"},
  {"type":"DERIVED_FROM","head":"e1","tail":"e2","attrs":{"subtype":"reimplements"},"evidence":"extracts CellProfiler's core measurement capabilities into a modular, API-first tool","confidence":"high"},
  {"type":"COMPARES","head":"e1","tail":"e2","attrs":{"outcome":"comparable","metric":"feature fidelity","dataset":null,"task":"e4"},"evidence":"cp_measure features retain high fidelity with CellProfiler features","confidence":"high"},
  {"type":"USES_PLATFORM","head":"P","tail":"e3","evidence":"Through applications to 3D astrocyte imaging and spatial transcriptomics","confidence":"medium"},
  {"type":"PERFORMS_TASK","head":"P","tail":"e4","evidence":"designed for programmatic feature extraction","confidence":"high"}],
 "gold_priority":3,
 "gold_priority_detail":{"fulltext_gain":1,"representativeness":1,"task_relevance":1,"expected_fulltext":["platform_details","dataset_accessions","comparison_results"],"note":"New named tool; full text should name the ST platform/dataset and give fidelity numbers."}}
```

（`doi` 只从 tracker / PubMed 记录复制，该篇在 tracker 中为空，所以填 null；示例为便于阅读做了换行，实际每条记录占一行。）

## 9. 标注 prompt 要点（v0）

给 `abstract` 级标注者的指令只需包括：§2 判定规则、§2.4 词表、§3 关系表、§4 不标清单、§7 评分规则、§8 示例。`title` 级额外说明"只给标题和年份，可以推断，但要给 `familiarity` 和 `confidence`"。`fulltext` 级额外说明"`evidence` 注明来自哪一节"（v1 可加 `section` 字段）。


---

## 10. v2 修订（优先于以上正文）

来源：银标准 400 篇、金标准 40 篇和 Claude 审计中积累的问题（STATUS.md）。记录里 `schema_version` 写 `"v2"`。

### 10.1 AnalysisTask 新增（单细胞领域）
在 §2.4 词表中追加：
| norm | 说明 |
|---|---|
| Batch Integration | 多样本/多批次去批次效应、图谱整合（不含跨模态，跨模态用 Multi-Omics Integration） |
| Perturbation Prediction | 预测遗传/化学扰动后的表达或表型（含 Perturb-seq 分析） |
| Trajectory Inference | 非空间的伪时间、RNA velocity、谱系推断（空间版仍用 Spatial Trajectory Inference） |
| Copy Number & Clonal Inference | 从单细胞/空间数据推断 CNV、克隆结构、谱系示踪 |

`Spatially Variable Genes` 等空间专属任务不用于非空间数据。另加 `Spatial Mapping of Single Cells`（把单细胞数据映射到空间位置，如 Tangram、CytoSPACE 类任务）。

### 10.2 模态
- §2.8 追加 `scProteomics`（CyTOF、CITE-seq 抗体部分、单细胞质谱）和 `scEpigenomics`（scATAC 以外的单细胞表观：CUT&Tag、甲基化、Hi-C）。
- `Platform.attrs` 改为 `modalities`（列表），与 Method 一致；多组学平台列出全部模态（如 10x Multiome → `["scRNA-seq","scATAC-seq"]`）。

### 10.3 Platform 判定
- 摘要只写技术大类时，`norm` 只能取以下固定写法之一：`Spatial transcriptomics (unspecified)`、`Spatial proteomics (unspecified)`、`Spatial metabolomics (unspecified)`、`scRNA-seq (unspecified)`、`scATAC-seq (unspecified)`、`Single-cell multiomics (unspecified)`、`Spatial multi-omics (unspecified)`、`Spatial epigenomics (unspecified)`、`Imaging-based spatial transcriptomics (unspecified)`、`Mass spectrometry imaging (unspecified)`、`Multiplex immunofluorescence (unspecified)`，`confidence: medium`。同时测多个模态的平台（GeoMx RNA+蛋白、spatial-CITE-seq、DBiT 类）在 `modalities` 中列出全部模态，不用 `Multi-omics` 代替。
- 组织水平的非空间检测（bulk RNA-seq、Western blot、流式、常规 IHC/HE）**不是 Platform**。
- 激光显微切割 + 质谱（LCM-MS）等**区域/层级**空间检测算 Platform（`norm` 写具体技术，如 `LCM-MS proteomics`，modality `Spatial Proteomics`），论文 `in_scope` 按通常规则判定。nanoPOTS 这类样本处理+质谱的组合同理视为 Platform；单纯的样本制备步骤（组织固定、透明化）仍不是 Platform。
- 通用实验技术（PCR、测序本身、显微镜本身、"deep learning"、"machine learning"、"clustering"）**不是 Method**。有名字、有代码或可安装的框架/软件才是 Method。

### 10.4 in_scope
- 单细胞/空间技术只用于**验证**（"validated by spatial transcriptomics"），主要结论来自其他手段 → `peripheral`。
- 以单细胞/空间数据为主要证据的应用研究 → `applied`（v1 定义不变）。

### 10.5 关系
- 新增 `COVERS`：P → Method/Platform/AnalysisTask，**仅 `category = Review`**，表示综述系统覆盖了该对象；综述不再用 `USES_*` 表达覆盖。
- `COMPARES`：只标原文**点名的成对比较**；"outperforms N existing methods"且未逐一点名 → 不标，写入 `expected_fulltext: comparison_results`。一篇论文最多 10 条 COMPARES；`evidence` 必须包含比较结果的措辞（outperform / comparable / higher accuracy …），否则 `outcome = unclear`。
- `USES_METHOD` 与 `DERIVED_FROM`：同一对方法若已标 `DERIVED_FROM`（本文方法基于 B），**不再**标 P → USES_METHOD → B。
- `PRODUCES_DATASET`：只用于本文**新产生**的数据；把已有公共数据整理到仓库/门户里算 `USES_DATASET`（门户本身作为新资源时，论文 `category = Data Resource` 时才算 PRODUCES）。
- 配体-受体库、参考图谱（CellPhoneDB 数据库、HCA 参考）作为 `Dataset`；配套分析软件（CellPhoneDB 工具）作为 `Method`，同名时 `norm` 加后缀区分：`CellPhoneDB (database)`。

- 本文工具的**内部子模块**（SPACEL 的 Spoint/Splane/Scube）不单独成实体，只标主工具；子模块作为独立软件发布并单独评测时例外。
- 宿主框架内嵌的新功能（SPATA2 中的新分析模块）：新功能是本文提出的 → PROPOSES 新功能 + 新功能 DERIVED_FROM(adopts_component) 宿主框架。

- 综述（`category = Review`）不标 `USES_METHOD` / `USES_DATASET` / `PERFORMS_TASK` / `COMPARES`；综述覆盖的对象一律用 `COVERS`，引用他人 benchmark 的结论不算本文的 COMPARES（金标准抽检中综述的这些边精度仅 58%）。

### 10.6 Tissue
疾病已隐含组织时不标 Tissue（v1 已有），**除非**论文同时测了正常组织作为研究对象（如"tumor and adjacent normal lung"→ 标 lung）。

### 10.7 gold_priority
`fulltext_gain = 1` 需要 `expected_fulltext` 至少 **2** 类（v1 是 1 类），缓解分数饱和。
