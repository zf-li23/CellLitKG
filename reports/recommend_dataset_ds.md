# 论文级推荐：Dataset（dataset_ds）

- 图谱 `kg_spatial_v1`，来源 ['deepseek-flash|extract-v1-effort-none']；候选 = 截至 T 年出现在 ≥2 篇论文里的 Dataset；真值来源 同一图谱（摘要级）。
- 逻辑回归用 T-1 → T 的查询训练（每个查询采 50 个负例），在 T → T+1 上测试。
- 文本基线的查询文本遮蔽了全部候选实体名（否则摘要直接写出所用方法，等于泄露答案）。

## 截至 2024 年 → 推荐 2025 年论文的 Dataset
候选 40 个；测试查询 175 篇（平均真值 1.40 个）；训练查询 73 篇。

|                  |   Hit@1 |   Hit@5 |   Hit@10 |   Hit@20 |   R@10 |   R@20 |   MRR |   nDCG@10 |
|:-----------------|--------:|--------:|---------:|---------:|-------:|-------:|------:|----------:|
| 流行度              |   0.423 |   0.794 |    0.823 |    0.84  |  0.803 |  0.831 | 0.603 |     0.612 |
| 近期流行度            |   0.423 |   0.794 |    0.829 |    0.857 |  0.809 |  0.847 | 0.604 |     0.613 |
| 共现（无类型）          |   0.446 |   0.811 |    0.914 |    0.949 |  0.903 |  0.946 | 0.62  |     0.663 |
| TF-IDF 文本（遮蔽候选名） |   0.257 |   0.794 |    0.897 |    0.983 |  0.878 |  0.98  | 0.474 |     0.552 |
| 随机               |   0.034 |   0.183 |    0.309 |    0.56  |  0.243 |  0.468 | 0.129 |     0.121 |
| 带类型共现·LR         |   0.423 |   0.783 |    0.823 |    0.954 |  0.81  |  0.944 | 0.604 |     0.616 |
| 带类型共现+文本·LR      |   0.417 |   0.817 |    0.874 |    0.977 |  0.855 |  0.975 | 0.606 |     0.634 |

带类型 LR 的标准化系数：pop -0.91，recent +2.25，co_all +0.08，co_Platform -0.03，co_AnalysisTask +0.01，co_Tissue +0.20，co_Disease +0.18，co_Method +0.02

示例（带类型共现+文本·LR 的前 5 推荐，★ = 真值）：
- PMID 39773329：背景 biomarkerprognosis, differentialexpressionpathwayanalysis, serousovariancarcinoma, singlecellrnasequnspecified, spatialtranscriptomicsunspecified → ★TCGA；GEO；The Cancer Genome Atlas；Gene Expression Omnibus；ICGC
- PMID 39780278：背景 biomarkerprognosis, celltypeannotationphenotyping, otherclusteranalysis, prostateadenocarcinoma, randomforest, xgboost → The Cancer Genome Atlas；TCGA；Gene Expression Omnibus；GEO；GEO datasets
- PMID 39863086：背景 otherspatialproteomicsprofiling, breastcancer, invasiveductalbreastcarcinoma, triplenegativebreastcarcinoma, massspectrometryimagingproteomicsunspecified, tissuemicroarray → The Cancer Genome Atlas；★TCGA；Gene Expression Omnibus；GEO；METABRIC

## 截至 2025 年 → 推荐 2026 年论文的 Dataset
候选 92 个；测试查询 431 篇（平均真值 1.44 个）；训练查询 175 篇。

|                  |   Hit@1 |   Hit@5 |   Hit@10 |   Hit@20 |   R@10 |   R@20 |   MRR |   nDCG@10 |
|:-----------------|--------:|--------:|---------:|---------:|-------:|-------:|------:|----------:|
| 流行度              |   0.323 |   0.545 |    0.624 |    0.782 |  0.574 |  0.727 | 0.442 |     0.43  |
| 近期流行度            |   0.323 |   0.545 |    0.624 |    0.768 |  0.568 |  0.716 | 0.443 |     0.429 |
| 共现（无类型）          |   0.306 |   0.664 |    0.826 |    0.916 |  0.77  |  0.887 | 0.468 |     0.503 |
| TF-IDF 文本（遮蔽候选名） |   0.204 |   0.601 |    0.807 |    0.94  |  0.708 |  0.891 | 0.377 |     0.428 |
| 随机               |   0.012 |   0.081 |    0.151 |    0.269 |  0.121 |  0.215 | 0.069 |     0.059 |
| 带类型共现·LR         |   0.309 |   0.603 |    0.747 |    0.831 |  0.684 |  0.791 | 0.451 |     0.468 |
| 带类型共现+文本·LR      |   0.309 |   0.68  |    0.828 |    0.907 |  0.775 |  0.868 | 0.477 |     0.515 |

带类型 LR 的标准化系数：pop -0.11，recent +1.14，co_all +0.16，co_Platform -0.03，co_AnalysisTask -0.02，co_Tissue +0.06，co_Disease +0.62，co_Method -0.00

示例（带类型共现+文本·LR 的前 5 推荐，★ = 真值）：
- PMID 40415319：背景 generegulationcoexpression, nichemicroenvironment, hepatocellularcarcinoma, spatialtranscriptomicsunspecified → TCGA；The Cancer Genome Atlas；GEO；Gene Expression Omnibus；★TCGA LIHC
- PMID 40976828：背景 biomarkerprognosis, clinicalresponseprediction, generegulationcoexpression, lungadenocarcinoma, scrnaseq, spatialtranscriptomicsunspecified → TCGA；★The Cancer Genome Atlas；GEO；★Gene Expression Omnibus；TCGA LUAD
- PMID 41005615：背景 otherbioinformaticsanalysis, othermendelianrandomization, othersinglecellandspatialtranscriptomicsanalysis, vitiligo, scrnasequnspecified, spatialtranscriptomicsunspecified → TCGA；The Cancer Genome Atlas；Gene Expression Omnibus；GEO；GTEx
