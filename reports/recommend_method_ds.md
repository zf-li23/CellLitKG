# 论文级推荐：Method（method_ds）

- 图谱 `kg_spatial_v1`，来源 ['deepseek-flash|extract-v1-effort-none']；候选 = 截至 T 年出现在 ≥2 篇论文里的 Method；真值来源 同一图谱（摘要级）。
- 逻辑回归用 T-1 → T 的查询训练（每个查询采 50 个负例），在 T → T+1 上测试。
- 文本基线的查询文本遮蔽了全部候选实体名（否则摘要直接写出所用方法，等于泄露答案）。

## 截至 2024 年 → 推荐 2025 年论文的 Method
候选 302 个；测试查询 285 篇（平均真值 1.75 个）；训练查询 96 篇。

|                  |   Hit@1 |   Hit@5 |   Hit@10 |   Hit@20 |   R@10 |   R@20 |   MRR |   nDCG@10 |
|:-----------------|--------:|--------:|---------:|---------:|-------:|-------:|------:|----------:|
| 流行度              |   0.077 |   0.337 |    0.47  |    0.565 |  0.316 |  0.426 | 0.203 |     0.182 |
| 近期流行度            |   0.123 |   0.4   |    0.484 |    0.596 |  0.339 |  0.468 | 0.241 |     0.213 |
| 共现（无类型）          |   0.204 |   0.53  |    0.621 |    0.716 |  0.494 |  0.609 | 0.351 |     0.337 |
| TF-IDF 文本（遮蔽候选名） |   0.204 |   0.488 |    0.674 |    0.818 |  0.539 |  0.712 | 0.341 |     0.344 |
| 随机               |   0.004 |   0.028 |    0.06  |    0.119 |  0.037 |  0.073 | 0.029 |     0.017 |
| 带类型共现·LR         |   0.242 |   0.505 |    0.596 |    0.681 |  0.457 |  0.568 | 0.369 |     0.335 |
| 带类型共现+文本·LR      |   0.281 |   0.628 |    0.733 |    0.821 |  0.6   |  0.736 | 0.445 |     0.429 |

带类型 LR 的标准化系数：pop +0.20，recent +0.48，co_all +1.16，co_Platform +0.31，co_AnalysisTask +1.37，co_Tissue -0.06，co_Disease -0.40

示例（带类型共现+文本·LR 的前 5 推荐，★ = 真值）：
- PMID 39107524：背景 imageprocessingfeatureextraction, cancer, her2positivebreastcancer, brightfieldinsituhybridizationunspecified → inForm；μFISH；Digital image analysis；QuPath；★HALO
- PMID 39363651：背景 celltypeannotationphenotyping, otherbacterialquantification, diabetesmellitus, inflammatoryboweldisease, obesity, alimentarypartofgastrointestinalsystem → STAMP；metaFISH；Hybridization chain reaction (HCR)；μFISH；Fluorescence in situ hybridization
- PMID 39527223：背景 othertlsdensityquantification, spatialalignmentintegration, cancer, multipleximmunofluorescenceunspecified → inForm；HALO；Immunoscore；QuPath；MCP-counter

## 截至 2025 年 → 推荐 2026 年论文的 Method
候选 517 个；测试查询 536 篇（平均真值 1.85 个）；训练查询 285 篇。

|                  |   Hit@1 |   Hit@5 |   Hit@10 |   Hit@20 |   R@10 |   R@20 |   MRR |   nDCG@10 |
|:-----------------|--------:|--------:|---------:|---------:|-------:|-------:|------:|----------:|
| 流行度              |   0.211 |   0.396 |    0.494 |    0.595 |  0.343 |  0.457 | 0.301 |     0.247 |
| 近期流行度            |   0.211 |   0.396 |    0.463 |    0.606 |  0.323 |  0.486 | 0.305 |     0.245 |
| 共现（无类型）          |   0.269 |   0.474 |    0.565 |    0.675 |  0.425 |  0.544 | 0.369 |     0.322 |
| TF-IDF 文本（遮蔽候选名） |   0.177 |   0.41  |    0.595 |    0.75  |  0.445 |  0.626 | 0.298 |     0.289 |
| 随机               |   0.004 |   0.019 |    0.041 |    0.065 |  0.026 |  0.04  | 0.022 |     0.014 |
| 带类型共现·LR         |   0.284 |   0.481 |    0.582 |    0.677 |  0.445 |  0.55  | 0.382 |     0.336 |
| 带类型共现+文本·LR      |   0.326 |   0.567 |    0.692 |    0.793 |  0.544 |  0.681 | 0.441 |     0.402 |

带类型 LR 的标准化系数：pop +0.29，recent +0.19，co_all +1.04，co_Platform +0.54，co_AnalysisTask +1.61，co_Tissue -0.30，co_Disease -0.31

示例（带类型共现+文本·LR 的前 5 推荐，★ = 真值）：
- PMID 40241579：背景 celltypedeconvolution, differentialexpressionpathwayanalysis, generegulationcoexpression, brainmetastasis, triplenegativebreastcarcinoma, spatialtranscriptomicsunspecified → CIBERSORT；CellChat；WGCNA；Seurat；xCell
- PMID 40590856：背景 cellcellcommunicationinteraction, metabolicdysfunctionassociatedsteatohepatitis, spatialtranscriptomicsunspecified, hepaticperiportalzone → CellChat；Seurat；WGCNA；CIBERSORT；GSVA
- PMID 40621801：背景 spatialdomainidentification, sinonasalnutcarcinoma, visium, nasalcavity → Seurat；CellChat；CIBERSORT；QuPath；LASSO Cox regression
