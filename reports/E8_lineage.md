# E8-1 方法衍生谱系：VirtualCell 参考子图 vs 抽取的 DERIVED_FROM 边

命令：`python scripts/eval/case_study.py lineage`

## 1. 参考子图的构建

- 来源：VirtualCell 85 篇模型笔记（英文版）的 “## 5. Related work” 段；`evo_tree.json` 只有节点和年份坐标，没有父子边。
- 抽取规则（脚本 `build_lineage()`）：取每条要点开头被链接的模型名，对要点正文按优先级匹配关键词决定 subtype：`uses_frozen`(frozen / does not retrain) > `continual_pretrain`(initial weights / initialises / continual pretraining) > `reimplements`(transplants / direct application) > `extends`(direct predecessor / parent / lineage / builds on) > `adopts_component`(adopts / reuses / borrows / inherits / source of …)；没有任何关键词的要点（只是对照、baseline、同期工作）不收。
- 方向：默认“当前笔记的模型 DERIVED_FROM 被链接模型”；句中出现 successor / follow-up / a direct extension / as a predecessor，或“reuses <当前模型>'s …”时反向（method=`rule+flip`）。只沿用评测方案/基准（provides the benchmark、DeepCDR 协议）的不收；另有 4 条规则误抽经人工剔除（见脚本 `MANUAL_DROP`）。
- 结果存于 `data/vocab/virtualcell_lineage.tsv`，共 85 条边、92 个模型（含笔记外的模型如 BERT、scVI、CLIP）。`method` 列标明来源：{'rule': 81, 'rule+flip': 4}（`manual` 为人工补充，其余均为脚本规则抽取，未逐条人工核对）。
- subtype 分布：{'adopts_component': 49, 'extends': 20, 'reimplements': 6, 'uses_frozen': 6, 'continual_pretrain': 4}

## 2. 节点覆盖：参考子图中的模型在空间组学语料中出现了多少

92 个模型中，有 34 个至少在一个来源中被提及为实体（图谱为 1.9 万篇空间组学摘要；银/金标准为子集），其中 4 个是同名歧义（见备注），实际出现的只有 30 个。

| 模型 | 图谱论文数 | 银标准论文数 | 金标准论文数 | 备注 | 任一 |
|---|---|---|---|---|---|
| cell2location | 20 | 7 | 26 |  | 53 |
| X-Cell | 13 | 0 | 3 | 语料中为 xCell（免疫浸润反卷积工具） | 16 |
| scVI | 2 | 1 | 13 |  | 16 |
| scGPT | 4 | 2 | 8 |  | 14 |
| Geneformer | 3 | 2 | 4 |  | 9 |
| gimVI | 2 | 2 | 5 |  | 9 |
| ST-Align | 2 | 1 | 5 | 语料中为 STalign（空间配准工具） | 8 |
| UNI | 4 | 1 | 2 |  | 7 |
| Nicheformer | 1 | 1 | 3 |  | 5 |
| stFormer | 2 | 2 | 0 | 语料中混有同名的 STFormer 模型 | 4 |
| STPath | 2 | 1 | 1 |  | 4 |
| STORM | 4 | 0 | 0 | 语料中多为 STORM 超分辨显微或同名空间方法 | 4 |
| OmiCLIP | 3 | 1 | 0 |  | 4 |
| KRONOS | 1 | 1 | 1 |  | 3 |
| scTranslator | 2 | 1 | 0 |  | 3 |
| GeneCompass | 1 | 1 | 1 |  | 3 |
| GenePT | 1 | 1 | 1 |  | 3 |
| scBERT | 1 | 1 | 0 |  | 2 |
| Novae | 1 | 1 | 0 |  | 2 |
| SpatialFusion | 1 | 1 | 0 |  | 2 |
| UCE | 0 | 1 | 1 |  | 2 |
| totalVI | 0 | 0 | 2 |  | 2 |
| C2S-Scale | 0 | 0 | 1 |  | 1 |
| BERT | 1 | 0 | 0 |  | 1 |
| Enformer | 1 | 0 | 0 |  | 1 |
| CellPLM | 0 | 0 | 1 |  | 1 |
| SATURN | 0 | 0 | 1 |  | 1 |
| Performer | 1 | 0 | 0 |  | 1 |
| Cell2Sentence | 0 | 0 | 1 |  | 1 |
| Gigapath | 0 | 0 | 1 |  | 1 |
| Seurat v4 | 0 | 0 | 1 |  | 1 |
| SToFM | 0 | 0 | 1 |  | 1 |
| scFoundation | 0 | 1 | 0 |  | 1 |
| scCello | 0 | 0 | 1 |  | 1 |


## 3. 边对比

匹配方式：两端都按 `data/vocab/aliases.tsv` 归一后取 key（小写、仅字母数字），要求方向一致才算命中。“条件覆盖率”只以两端模型都在语料中出现过的参考边为分母，衡量“有机会被抽到”时的召回。

| 来源 | 参考边数 | 命中 | 方向相反 | 边覆盖率 | 两端均被提及的参考边 | 条件覆盖率(两端均被提及) | 同篇共现的参考边 | 条件覆盖率(同篇共现) | subtype一致 |
|---|---|---|---|---|---|---|---|---|---|
| 合并 | 85 | 2 | 0 | 2.4% | 20 | 10.0% | 7 | 28.6% | 2/2 |
| 图谱(DeepSeek摘要全量) | 85 | 0 | 0 | 0.0% | 20 | 0.0% | 7 | 0.0% | 0/0 |
| 银标准(Claude摘要) | 85 | 0 | 0 | 0.0% | 20 | 0.0% | 7 | 0.0% | 0/0 |
| 金标准(DeepSeek全文) | 85 | 2 | 0 | 2.4% | 20 | 10.0% | 7 | 28.6% | 2/2 |


### 3.1 命中的参考边

| head | tail | ref_subtype | 抽取subtype | src | pmid | evidence |
|---|---|---|---|---|---|---|
| C2S-Scale | Cell2Sentence | extends | extends | gold | 41394628 | C2S-Scale is the latest model in the Cell2Sentence series, trained on over 57 million single cells [44] |
| Nicheformer | Geneformer | adopts_component | adopts_component | gold | 41168487 | we use a tokenization strategy similar to the one in Geneformer |


### 3.2 方向相反

（无）


### 3.3 遗漏的参考边（两端均在语料中被提及，但没有抽到 DERIVED_FROM）

| head | tail | ref_subtype | 同篇共现 |
|---|---|---|---|
| scGPT | Geneformer | extends | 5 |
| CellPLM | scVI | adopts_component | 1 |
| GeneCompass | Geneformer | extends | 1 |
| STPath | Gigapath | uses_frozen | 1 |
| STPath | UNI | uses_frozen | 1 |
| KRONOS | DINOv2 | adopts_component | 0 |
| OmiCLIP | Cell2Sentence | adopts_component | 0 |
| Novae | scGPT | adopts_component | 0 |
| SATURN | scVI | adopts_component | 0 |
| KRONOS | UNI | adopts_component | 0 |
| OmiCLIP | GenePT | adopts_component | 0 |
| SToFM | Geneformer | adopts_component | 0 |
| UCE | SATURN | extends | 0 |
| SpatialFusion | scGPT | uses_frozen | 0 |
| scBERT | BERT | reimplements | 0 |
| scBERT | Performer | reimplements | 0 |
| scCello | Geneformer | adopts_component | 0 |
| scTranslator | scBERT | adopts_component | 0 |

（同篇共现 = 两端在同一篇论文中都被抽为实体的论文数；为 0 说明两者从未在同一篇论文里同时出现，抽不到边是预期内的。）


其余 65 条遗漏边至少有一端从未在语料中出现，属于语料覆盖问题而非抽取问题。


### 3.4 抽取侧：涉及 VirtualCell 模型的 DERIVED_FROM 边

所有来源中共 299 条 DERIVED_FROM 边，其中任一端是参考子图/VirtualCell 模型的有 20 条；两端都是的有 4 条。

| src | pmid | head | tail | subtype | evidence |
|---|---|---|---|---|---|
| kg | 28924672 | OligoSTORM | STORM | adopts_component | meld the Oligopaint technology for fluorescent in situ hybridization (FISH) with, respectively, Stochastic Optical Reconstruction Microscop… |
| kg | 40321764 | Loki | OmiCLIP | extends | Building on OmiCLIP, our Loki platform offers five key functions |
| kg | 40442373 | Loki | OmiCLIP | extends | Building on OmiCLIP, our Loki platform offers five key functions |
| kg | 41234485 | SegDecon | cell2location | extends | refines cell-type deconvolution through tailored Gamma priors in a modified cell2location model |
| kg | 42696754 | Gene-Chronos | Geneformer | uses_frozen | built on a frozen pretrained Geneformer backbone |
| kg | 43129780 | AdvDINO | DINOv2 | extends | integrates a gradient reversal layer into the DINOv2 architecture to promote domain-invariant feature learning |
| silver | 41601479 | SpaLLM | GenePT | uses_frozen | leverages pre-computed GenePT embeddings from NCBI gene summaries |
| silver | 40236180 | Lloki | scGPT | uses_frozen | enabling single-cell foundation models such as scGPT to generate unified features |
| gold | 41601479 | SpaLLM | GenePT | adopts_component | Our approach leverages pre-computed GenePT embeddings from NCBI gene summaries to create biologically-informed gene representations. |
| gold | 41243712 | CELLama | all-MiniLM-L12-v2 | uses_frozen | The widely used sentence transformer model for natural language embedding was utilized without additional training. |
| gold | 41394628 | TissueNarrator | Cell2Sentence | extends | We extended the rank-based gene representation introduced in Cell2Sentence (C2S) [16] to provide a compact and expressive format for LLM-ba… |
| gold | 41394628 | TissueNarrator | Qwen3-4B-Base | continual_pretrain | We fine-tune the Qwen3–4B-Base model [40] using the Unsloth framework [41]. |
| gold | 41394628 | C2S-Scale | Cell2Sentence | extends | C2S-Scale is the latest model in the Cell2Sentence series, trained on over 57 million single cells [44] |
| gold | 41168487 | Nicheformer | Geneformer | adopts_component | we use a tokenization strategy similar to the one in Geneformer |
| gold | 41279640 | Spateo-VI | scVI | adopts_component | Our model follows the single-cell variational inference (scVI)74 framework, using a variational autoencoder (VAE)98 to model gene expressio… |
| gold | 40236180 | Lloki-FP | scGPT | uses_frozen | we leverage scGPT [13] to embed data into a shared feature space |
| gold | 37090640 | STalign | LDDMM | adopts_component | builds on recent developments in Large Deformation Diffeomorphic Metric Mapping4,5 (LDDMM) to align ST datasets using image varifolds |
| gold | 41084016 | Recognize | Seurat v4 | uses_frozen | utilizes Seurat v4 [101] as the backend |
| gold | 42709043 | Cell2location | scVI | adopts_component | utilizing an underlying variational autoencoder from scVI [26] |
| gold | 41427348 | SpatialMeta | STAlign | adopts_component | SpatialMeta (53), which introduced an Alignment Module based on STAlign (7) applied to the spatial coordinates |


## 4. 结论与局限

- 空间组学语料（以平台和应用研究为主）中单细胞基础模型出现得很少，参考子图的大部分节点在语料中没有出现，因此边覆盖率主要受语料限制；条件覆盖率更能反映抽取本身的召回。
- 同篇共现的参考边多来自第三方论文（如把 scGPT、Geneformer 同时作为基线），衍生关系通常只在衍生方自己的论文中陈述；衍生方论文本身（scGPT、UCE、scBERT 等）大多不在空间组学语料中，这是遗漏的主因。命中的两条都来自金标准全文，摘要级来源为 0。
- 抽取侧另有若干参考子图之外、但与参考节点相连的合理衍生边（如 Cell2location ← scVI、TissueNarrator ← Cell2Sentence、Loki ← OmiCLIP），说明全文抽取可以补充 VirtualCell 笔记未覆盖的空间组学方向谱系。
- 参考子图由关键词规则抽取，subtype 判定和方向翻转都可能出错（尤其是一句话同时描述“沿用”和“对照”的要点），正式使用前需要人工核对 `virtualcell_lineage.tsv`。
- 抽取侧的 DERIVED_FROM 绝大多数是平台/技术之间的衍生（如 seqFISH+ ← seqFISH、Slide-seqV2 ← Slide-seq），与 VirtualCell 的基础模型谱系几乎不重叠；若要正式评测方法谱系抽取，需要在扩展领域（单细胞 + 空间）语料上重做。
