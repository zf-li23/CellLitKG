# 论文级推荐：Method（method_ds_goldtruth）

- 图谱 `kg_spatial_v1`，来源 ['deepseek-flash|extract-v1-effort-none']；候选 = 截至 T 年出现在 ≥2 篇论文里的 Method；真值来源 `annotations/gold/gold_extract-v1.jsonl`。
- 逻辑回归用 T-1 → T 的查询训练（每个查询采 50 个负例），在 T → T+1 上测试。
- 文本基线的查询文本遮蔽了全部候选实体名（否则摘要直接写出所用方法，等于泄露答案）。

## 截至 2024 年 → 推荐 2025 年论文的 Method
候选 301 个；测试查询 59 篇（平均真值 3.86 个）；训练查询 94 篇。

|                  |   Hit@1 |   Hit@5 |   Hit@10 |   Hit@20 |   R@10 |   R@20 |   MRR |   nDCG@10 |
|:-----------------|--------:|--------:|---------:|---------:|-------:|-------:|------:|----------:|
| 流行度              |   0.034 |   0.644 |    0.712 |    0.746 |  0.292 |  0.358 | 0.343 |     0.233 |
| 近期流行度            |   0.593 |   0.627 |    0.729 |    0.763 |  0.328 |  0.451 | 0.621 |     0.353 |
| 共现（无类型）          |   0.203 |   0.492 |    0.627 |    0.814 |  0.327 |  0.496 | 0.345 |     0.258 |
| TF-IDF 文本（遮蔽候选名） |   0.085 |   0.339 |    0.576 |    0.712 |  0.248 |  0.385 | 0.238 |     0.181 |
| 随机               |   0     |   0.017 |    0.085 |    0.254 |  0.022 |  0.069 | 0.041 |     0.013 |
| 带类型共现·LR         |   0.305 |   0.644 |    0.746 |    0.763 |  0.362 |  0.479 | 0.449 |     0.307 |
| 带类型共现+文本·LR      |   0.237 |   0.661 |    0.78  |    0.847 |  0.397 |  0.514 | 0.409 |     0.308 |

带类型 LR 的标准化系数：pop +0.23，recent +0.45，co_all +1.15，co_Platform +0.41，co_AnalysisTask +1.37，co_Tissue -0.03，co_Disease -0.45

示例（带类型共现+文本·LR 的前 5 推荐，★ = 真值）：
- PMID 39804726：背景 differentialexpressionpathwayanalysis, spatialdomainidentification, spatialtrajectoryinference, breastcancer, starmap, stereoseq → ★SEDR；stLearn；Seurat；Graph Attention Network；★Scanpy
- PMID 39956823：背景 nichemicroenvironment, liverfailure, triplenegativebreastcarcinoma, spatialproteomicsunspecified, spatialtranscriptomicsunspecified, liver → CellChat；Seurat；CellPhoneDB；laser capture microdissection；SPOTlight
- PMID 39975274：背景 datasimulation, othercasecontrolspatialfeatureassociation, dementia, rheumatoidarthritis, ulcerativecolitis, codexphenocycler → support vector machine；pRoloc；SPADE；cell2location；Seurat

## 截至 2025 年 → 推荐 2026 年论文的 Method
候选 513 个；测试查询 81 篇（平均真值 4.47 个）；训练查询 285 篇。

|                  |   Hit@1 |   Hit@5 |   Hit@10 |   Hit@20 |   R@10 |   R@20 |   MRR |   nDCG@10 |
|:-----------------|--------:|--------:|---------:|---------:|-------:|-------:|------:|----------:|
| 流行度              |   0.136 |   0.556 |    0.605 |    0.642 |  0.188 |  0.264 | 0.33  |     0.178 |
| 近期流行度            |   0.136 |   0.556 |    0.642 |    0.642 |  0.234 |  0.265 | 0.334 |     0.202 |
| 共现（无类型）          |   0.185 |   0.444 |    0.593 |    0.667 |  0.217 |  0.302 | 0.317 |     0.191 |
| TF-IDF 文本（遮蔽候选名） |   0.111 |   0.383 |    0.556 |    0.778 |  0.194 |  0.358 | 0.253 |     0.153 |
| 随机               |   0     |   0     |    0.037 |    0.099 |  0.005 |  0.028 | 0.019 |     0.003 |
| 带类型共现·LR         |   0.21  |   0.556 |    0.617 |    0.691 |  0.24  |  0.316 | 0.364 |     0.221 |
| 带类型共现+文本·LR      |   0.235 |   0.642 |    0.728 |    0.852 |  0.309 |  0.457 | 0.405 |     0.268 |

带类型 LR 的标准化系数：pop +0.32，recent +0.21，co_all +1.02，co_Platform +0.50，co_AnalysisTask +1.25，co_Tissue -0.15，co_Disease -0.20

示例（带类型共现+文本·LR 的前 5 推荐，★ = 真值）：
- PMID 40493888：背景 cellcellcommunicationinteraction, generegulationcoexpression, multiomicsintegration, spatialtrajectoryinference, spatialepigenomicsunspecified, spatialtranscriptomicsunspecified → ★CellChat；WGCNA；★Seurat；★SCENIC；hdWGCNA
- PMID 41243712：背景 celltypeannotationphenotyping, nichemicroenvironment, spatialalignmentintegration, scrnasequnspecified, spatialtranscriptomicsunspecified → Seurat；CellChat；★scGPT；escheR；SpaIM
- PMID 41495736：背景 biomarkerprognosis, cellcellcommunicationinteraction, spatialdomainidentification, nonsmallcelllungcarcinoma, multipleximmunofluorescence, xenium → ★CellChat；robust cell-type decomposition；CIBERSORT；★Seurat；WGCNA
