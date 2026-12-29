# 论文级推荐：Method（method_ds）

- 图谱 `kg_spatial_v1`，来源 ['deepseek-flash|extract-v1-effort-none']；候选 = 截至 T 年出现在 ≥2 篇论文里的 Method；真值来源 同一图谱（摘要级）。
- 逻辑回归用 T-1 → T 的查询训练（每个查询采 50 个负例），在 T → T+1 上测试。
- 文本基线的查询文本遮蔽了全部候选实体名（否则摘要直接写出所用方法，等于泄露答案）。

## 截至 2024 年 → 推荐 2025 年论文的 Method
候选 301 个；测试查询 285 篇（平均真值 1.75 个）；训练查询 94 篇。

|                  |   Hit@1 |   Hit@5 |   Hit@10 |   Hit@20 |   R@10 |   R@20 |   MRR |   nDCG@10 |
|:-----------------|--------:|--------:|---------:|---------:|-------:|-------:|------:|----------:|
| 流行度              |   0.077 |   0.337 |    0.47  |    0.565 |  0.316 |  0.426 | 0.203 |     0.182 |
| 近期流行度            |   0.123 |   0.4   |    0.484 |    0.596 |  0.339 |  0.468 | 0.241 |     0.213 |
| 共现（无类型）          |   0.218 |   0.523 |    0.625 |    0.716 |  0.492 |  0.611 | 0.359 |     0.341 |
| TF-IDF 文本（遮蔽候选名） |   0.2   |   0.488 |    0.681 |    0.818 |  0.546 |  0.712 | 0.341 |     0.345 |
| 随机               |   0.004 |   0.028 |    0.035 |    0.077 |  0.018 |  0.048 | 0.024 |     0.011 |
| 带类型共现·LR         |   0.267 |   0.509 |    0.6   |    0.688 |  0.462 |  0.573 | 0.384 |     0.344 |
| 带类型共现+文本·LR      |   0.291 |   0.614 |    0.73  |    0.818 |  0.592 |  0.734 | 0.448 |     0.429 |

带类型 LR 的标准化系数：pop +0.23，recent +0.45，co_all +1.15，co_Platform +0.41，co_AnalysisTask +1.37，co_Tissue -0.03，co_Disease -0.45

示例（带类型共现+文本·LR 的前 5 推荐，★ = 真值）：
- PMID 39107524：背景 imageprocessingfeatureextraction, cancer, her2positivebreastcancer, brightfieldinsituhybridizationunspecified → inForm；μFISH；Digital image analysis；QuPath；★HALO
- PMID 39363651：背景 celltypeannotationphenotyping, otherbacterialquantification, diabetesmellitus, inflammatoryboweldisease, obesity, alimentarypartofgastrointestinalsystem → STAMP；metaFISH；Hybridization chain reaction (HCR)；μFISH；Seurat
- PMID 39527223：背景 othertlsdensityquantification, spatialalignmentintegration, cancer, multipleximmunofluorescenceunspecified → inForm；HALO；QuPath；MCP-counter；Seurat

## 截至 2025 年 → 推荐 2026 年论文的 Method
候选 513 个；测试查询 533 篇（平均真值 1.85 个）；训练查询 285 篇。

|                  |   Hit@1 |   Hit@5 |   Hit@10 |   Hit@20 |   R@10 |   R@20 |   MRR |   nDCG@10 |
|:-----------------|--------:|--------:|---------:|---------:|-------:|-------:|------:|----------:|
| 流行度              |   0.212 |   0.398 |    0.497 |    0.598 |  0.345 |  0.459 | 0.303 |     0.248 |
| 近期流行度            |   0.212 |   0.398 |    0.465 |    0.61  |  0.325 |  0.488 | 0.306 |     0.246 |
| 共现（无类型）          |   0.272 |   0.478 |    0.563 |    0.674 |  0.423 |  0.543 | 0.372 |     0.324 |
| TF-IDF 文本（遮蔽候选名） |   0.174 |   0.411 |    0.597 |    0.754 |  0.443 |  0.632 | 0.298 |     0.287 |
| 随机               |   0.002 |   0.009 |    0.019 |    0.045 |  0.012 |  0.027 | 0.016 |     0.006 |
| 带类型共现·LR         |   0.283 |   0.486 |    0.58  |    0.674 |  0.442 |  0.549 | 0.382 |     0.335 |
| 带类型共现+文本·LR      |   0.332 |   0.57  |    0.694 |    0.799 |  0.544 |  0.687 | 0.444 |     0.404 |

带类型 LR 的标准化系数：pop +0.32，recent +0.15，co_all +1.02，co_Platform +0.73，co_AnalysisTask +1.35，co_Tissue -0.36，co_Disease -0.19

示例（带类型共现+文本·LR 的前 5 推荐，★ = 真值）：
- PMID 40241579：背景 celltypedeconvolution, differentialexpressionpathwayanalysis, generegulationcoexpression, brainmetastasis, triplenegativebreastcarcinoma, spatialtranscriptomicsunspecified → CIBERSORT；CellChat；WGCNA；Seurat；RCTD
- PMID 40590856：背景 cellcellcommunicationinteraction, metabolicdysfunctionassociatedsteatohepatitis, spatialtranscriptomicsunspecified, hepaticperiportalzone → CellChat；Seurat；WGCNA；CIBERSORT；GSVA
- PMID 40621801：背景 spatialdomainidentification, sinonasalnutcarcinoma, visium, nasalcavity → Seurat；CellChat；CIBERSORT；QuPath；LASSO Cox regression
