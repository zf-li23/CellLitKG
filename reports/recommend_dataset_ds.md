# 论文级推荐：Dataset（dataset_ds）

- 图谱 `kg_spatial_v1`，来源 ['deepseek-flash|extract-v1-effort-none']；候选 = 截至 T 年出现在 ≥2 篇论文里的 Dataset；真值来源 同一图谱（摘要级）。
- 逻辑回归用 T-1 → T 的查询训练（每个查询采 50 个负例），在 T → T+1 上测试。
- 文本基线的查询文本遮蔽了全部候选实体名（否则摘要直接写出所用方法，等于泄露答案）。

## 截至 2024 年 → 推荐 2025 年论文的 Dataset
候选 41 个；测试查询 176 篇（平均真值 1.40 个）；训练查询 73 篇。

|                  |   Hit@1 |   Hit@5 |   Hit@10 |   Hit@20 |   R@10 |   R@20 |   MRR |   nDCG@10 |
|:-----------------|--------:|--------:|---------:|---------:|-------:|-------:|------:|----------:|
| 流行度              |   0.42  |   0.79  |    0.818 |    0.835 |  0.799 |  0.827 | 0.6   |     0.608 |
| 近期流行度            |   0.42  |   0.79  |    0.824 |    0.852 |  0.804 |  0.842 | 0.601 |     0.61  |
| 共现（无类型）          |   0.438 |   0.812 |    0.915 |    0.949 |  0.904 |  0.946 | 0.615 |     0.659 |
| TF-IDF 文本（遮蔽候选名） |   0.261 |   0.807 |    0.898 |    0.983 |  0.878 |  0.98  | 0.479 |     0.556 |
| 随机               |   0.017 |   0.182 |    0.341 |    0.619 |  0.271 |  0.527 | 0.116 |     0.119 |
| 带类型共现·LR         |   0.42  |   0.778 |    0.824 |    0.96  |  0.811 |  0.95  | 0.602 |     0.614 |
| 带类型共现+文本·LR      |   0.42  |   0.818 |    0.875 |    0.977 |  0.856 |  0.973 | 0.608 |     0.636 |

带类型 LR 的标准化系数：pop -0.91，recent +2.25，co_all +0.08，co_Platform -0.03，co_AnalysisTask +0.01，co_Tissue +0.20，co_Disease +0.18，co_Method +0.02

示例（带类型共现+文本·LR 的前 5 推荐，★ = 真值）：
- PMID 39773329：背景 biomarkerprognosis, differentialexpressionpathwayanalysis, serousovariancarcinoma, singlecellrnasequnspecified, spatialtranscriptomicsunspecified → ★TCGA；GEO；The Cancer Genome Atlas；Gene Expression Omnibus；ICGC
- PMID 39780278：背景 biomarkerprognosis, celltypeannotationphenotyping, otherclusteranalysis, prostateadenocarcinoma, randomforest, xgboost → The Cancer Genome Atlas；TCGA；Gene Expression Omnibus；GEO；GEO datasets
- PMID 39863086：背景 otherspatialproteomicsprofiling, breastcancer, invasiveductalbreastcarcinoma, triplenegativebreastcarcinoma, massspectrometryimagingproteomicsunspecified, tissuemicroarray → The Cancer Genome Atlas；★TCGA；Gene Expression Omnibus；GEO；METABRIC

## 截至 2025 年 → 推荐 2026 年论文的 Dataset
候选 92 个；测试查询 431 篇（平均真值 1.44 个）；训练查询 176 篇。

|                  |   Hit@1 |   Hit@5 |   Hit@10 |   Hit@20 |   R@10 |   R@20 |   MRR |   nDCG@10 |
|:-----------------|--------:|--------:|---------:|---------:|-------:|-------:|------:|----------:|
| 流行度              |   0.323 |   0.545 |    0.624 |    0.782 |  0.574 |  0.727 | 0.442 |     0.43  |
| 近期流行度            |   0.323 |   0.545 |    0.624 |    0.768 |  0.568 |  0.716 | 0.443 |     0.429 |
| 共现（无类型）          |   0.306 |   0.664 |    0.826 |    0.914 |  0.77  |  0.885 | 0.468 |     0.503 |
| TF-IDF 文本（遮蔽候选名） |   0.204 |   0.606 |    0.807 |    0.94  |  0.708 |  0.891 | 0.378 |     0.429 |
| 随机               |   0.016 |   0.1   |    0.169 |    0.309 |  0.125 |  0.234 | 0.076 |     0.06  |
| 带类型共现·LR         |   0.316 |   0.61  |    0.749 |    0.828 |  0.688 |  0.789 | 0.457 |     0.474 |
| 带类型共现+文本·LR      |   0.309 |   0.68  |    0.828 |    0.91  |  0.777 |  0.87  | 0.477 |     0.517 |

带类型 LR 的标准化系数：pop -0.11，recent +1.13，co_all +0.16，co_Platform -0.02，co_AnalysisTask -0.02，co_Tissue +0.31，co_Disease +0.61，co_Method -0.02

示例（带类型共现+文本·LR 的前 5 推荐，★ = 真值）：
- PMID 40415319：背景 generegulationcoexpression, nichemicroenvironment, hepatocellularcarcinoma, spatialtranscriptomicsunspecified → The Cancer Genome Atlas；TCGA；GEO；Gene Expression Omnibus；★TCGA LIHC
- PMID 40976828：背景 biomarkerprognosis, clinicalresponseprediction, generegulationcoexpression, lungadenocarcinoma, scrnaseq, spatialtranscriptomicsunspecified → TCGA；★The Cancer Genome Atlas；GEO；★Gene Expression Omnibus；TCGA LUAD
- PMID 41005615：背景 otherbioinformaticsanalysis, othermendelianrandomization, othersinglecellandspatialtranscriptomicsanalysis, vitiligo, scrnasequnspecified, spatialtranscriptomicsunspecified → TCGA；The Cancer Genome Atlas；Gene Expression Omnibus；GEO；GTEx
