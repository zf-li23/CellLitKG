# 论文级推荐：Method（method_ds_goldtruth）

- 图谱 `kg_spatial_v1`，来源 ['deepseek-flash|extract-v1-effort-none']；候选 = 截至 T 年出现在 ≥2 篇论文里的 Method；真值来源 `annotations/gold/gold_extract-v1.jsonl`。
- 逻辑回归用 T-1 → T 的查询训练（每个查询采 50 个负例），在 T → T+1 上测试。
- 文本基线的查询文本遮蔽了全部候选实体名（否则摘要直接写出所用方法，等于泄露答案）。

## 截至 2024 年 → 推荐 2025 年论文的 Method
候选 302 个；测试查询 59 篇（平均真值 3.95 个）；训练查询 96 篇。

|                  |   Hit@1 |   Hit@5 |   Hit@10 |   Hit@20 |   R@10 |   R@20 |   MRR |   nDCG@10 |
|:-----------------|--------:|--------:|---------:|---------:|-------:|-------:|------:|----------:|
| 流行度              |   0.034 |   0.644 |    0.712 |    0.746 |  0.285 |  0.351 | 0.342 |     0.229 |
| 近期流行度            |   0.593 |   0.627 |    0.729 |    0.763 |  0.321 |  0.441 | 0.621 |     0.347 |
| 共现（无类型）          |   0.203 |   0.492 |    0.644 |    0.814 |  0.335 |  0.487 | 0.347 |     0.26  |
| TF-IDF 文本（遮蔽候选名） |   0.085 |   0.373 |    0.576 |    0.729 |  0.242 |  0.383 | 0.241 |     0.18  |
| 随机               |   0.017 |   0.068 |    0.085 |    0.203 |  0.021 |  0.062 | 0.053 |     0.017 |
| 带类型共现·LR         |   0.288 |   0.678 |    0.746 |    0.78  |  0.355 |  0.473 | 0.449 |     0.304 |
| 带类型共现+文本·LR      |   0.237 |   0.644 |    0.78  |    0.847 |  0.388 |  0.506 | 0.41  |     0.308 |

带类型 LR 的标准化系数：pop +0.20，recent +0.48，co_all +1.16，co_Platform +0.31，co_AnalysisTask +1.37，co_Tissue -0.06，co_Disease -0.40

示例（带类型共现+文本·LR 的前 5 推荐，★ = 真值）：
- PMID 39804726：背景 differentialexpressionpathwayanalysis, spatialdomainidentification, spatialtrajectoryinference, breastcancer, starmap, stereoseq → ★SEDR；stLearn；Graph Attention Network；Seurat；★Scanpy
- PMID 39956823：背景 nichemicroenvironment, liverfailure, triplenegativebreastcarcinoma, spatialproteomicsunspecified, spatialtranscriptomicsunspecified, liver → CellChat；Seurat；SPOTlight；CellPhoneDB；SMASH
- PMID 39975274：背景 datasimulation, othercasecontrolspatialfeatureassociation, dementia, rheumatoidarthritis, ulcerativecolitis, codexphenocycler → SPADE；ConDecon；cell2location；Seurat；SPIRAL

## 截至 2025 年 → 推荐 2026 年论文的 Method
候选 517 个；测试查询 81 篇（平均真值 4.48 个）；训练查询 285 篇。

|                  |   Hit@1 |   Hit@5 |   Hit@10 |   Hit@20 |   R@10 |   R@20 |   MRR |   nDCG@10 |
|:-----------------|--------:|--------:|---------:|---------:|-------:|-------:|------:|----------:|
| 流行度              |   0.136 |   0.556 |    0.605 |    0.642 |  0.186 |  0.263 | 0.33  |     0.177 |
| 近期流行度            |   0.136 |   0.556 |    0.642 |    0.642 |  0.233 |  0.263 | 0.333 |     0.2   |
| 共现（无类型）          |   0.198 |   0.457 |    0.593 |    0.654 |  0.215 |  0.293 | 0.323 |     0.191 |
| TF-IDF 文本（遮蔽候选名） |   0.099 |   0.383 |    0.543 |    0.778 |  0.189 |  0.36  | 0.248 |     0.148 |
| 随机               |   0     |   0.049 |    0.099 |    0.148 |  0.023 |  0.043 | 0.034 |     0.013 |
| 带类型共现·LR         |   0.235 |   0.58  |    0.617 |    0.679 |  0.236 |  0.305 | 0.378 |     0.223 |
| 带类型共现+文本·LR      |   0.235 |   0.654 |    0.716 |    0.84  |  0.303 |  0.45  | 0.412 |     0.272 |

带类型 LR 的标准化系数：pop +0.30，recent +0.20，co_all +0.95，co_Platform +0.60，co_AnalysisTask +1.50，co_Tissue -0.28，co_Disease -0.31

示例（带类型共现+文本·LR 的前 5 推荐，★ = 真值）：
- PMID 40493888：背景 cellcellcommunicationinteraction, generegulationcoexpression, multiomicsintegration, spatialtrajectoryinference, spatialepigenomicsunspecified, spatialtranscriptomicsunspecified → ★CellChat；WGCNA；★Seurat；★SCENIC；hdWGCNA
- PMID 41243712：背景 celltypeannotationphenotyping, nichemicroenvironment, spatialalignmentintegration, scrnasequnspecified, spatialtranscriptomicsunspecified → Seurat；CellChat；★scGPT；escheR；SpaIM
- PMID 41495736：背景 biomarkerprognosis, cellcellcommunicationinteraction, spatialdomainidentification, nonsmallcelllungcarcinoma, multipleximmunofluorescence, xenium → ★CellChat；★Seurat；CIBERSORT；robust cell-type decomposition；WGCNA
