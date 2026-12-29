# E6 规模化报告：E6_scaling_spatial

- 生成时间 2026-12-29T11:22:01；抽取文件 ['annotations/deepseek_abstract/spatial_all_extract-v1-none.jsonl']；图谱 `kg_spatial_v1`，来源 ['deepseek-flash|extract-v1-effort-none']

## 1. 抽取质量（自动校验）

- 记录 19399 篇；prompt 版本 {'extract-v1-effort-none': 19399}
- 校验未通过 970 篇，错误率 **5.00%**（记录仍保留在输出中，错误详见 .errors.jsonl）
- 无任何关系的论文占 20.1%；平均每篇实体 4.78、关系 4.78
- in_scope 分布：{'peripheral': 3903, 'applied': 6679, 'core': 8817}

| 错误类型 | 篇数 | 占全部 |
|---|---|---|
| mention 不在原文 | 617 | 3.18% |
| evidence 不是原文子串 | 314 | 1.62% |
| 其他 | 78 | 0.40% |
| 重复关系 | 9 | 0.05% |
| 非法 subtype | 4 | 0.02% |
| 非法字段/取值 | 1 | 0.01% |

## 2. 成本与吞吐（logs/llm_usage.jsonl）

| 指标 | 值 |
|---|---|
| 有记账的篇数 / 调用次数 | 19399 / 19399（每篇 1.000 次） |
| 总费用（实际记账，含高峰加价） | ¥58.55 |
| 总费用（按夜间价重算） | ¥58.56 |
| 每篇费用（实际 / 夜间价） | ¥0.00302 / ¥0.00302 |
| 每篇费用构成（缓存命中 / 未命中 / 输出） | ¥0.00015 / ¥0.00059 / ¥0.00228 |
| 每篇 token（缓存命中 / 未命中 / 输出 / 其中推理） | 7423 / 594 / 569 / 0 |
| 输入缓存命中率 | 92.6% |
| 单次延迟（中位 / P90） | 2.28s / 3.44s |
| 运行时段 | 2026-12-29 01:54:04 → 2026-12-29 02:49:47 |
| 有效运行时间（间隔 >5 分钟视为中断） | 0.80 小时 |
| 吞吐 | 404.8 篇/分钟 |

## 3. 实体数随论文数的增长

- 论文按发表年份排序后累加（共 15496 篇有边），不同实体按 (类型, ent_key) 计。
- Heaps 定律拟合 V = K·N^β（只用 N ≥ 500 的点）；β 接近 1 表示实体数近似线性增长、词表不收敛。

| 类型 | 最终实体数 | β | K |
|---|---|---|---|
| ALL | 13865 | 0.773 | 7.81 |
| Method | 4119 | 0.875 | 0.89 |
| Disease | 2874 | 0.772 | 1.72 |
| AnalysisTask | 2635 | 0.729 | 2.18 |
| Platform | 1889 | 0.601 | 5.76 |
| Dataset | 1341 | 1.409 | 0.00 |
| Tissue | 1007 | 0.661 | 1.73 |

| 论文数 | 实体数（全部类型） |
|---|---|
| 50 | 153 |
| 102 | 279 |
| 209 | 486 |
| 429 | 840 |
| 880 | 1461 |
| 1803 | 2552 |
| 3693 | 4408 |
| 7565 | 7685 |
| 15496 | 13865 |

按年份（每年新增实体 / 新增论文）：

|   year |   papers |   entities_seen |   new_entities |   new_per_paper |
|-------:|---------:|----------------:|---------------:|----------------:|
|   2016 |      141 |             360 |            360 |           2.553 |
|   2017 |      182 |             417 |            317 |           1.742 |
|   2018 |      187 |             433 |            291 |           1.556 |
|   2019 |      242 |             525 |            318 |           1.314 |
|   2020 |      352 |             740 |            487 |           1.384 |
|   2021 |      582 |            1014 |            663 |           1.139 |
|   2022 |      877 |            1404 |            914 |           1.042 |
|   2023 |     1410 |            1993 |           1309 |           0.928 |
|   2024 |     2186 |            2952 |           1897 |           0.868 |
|   2025 |     3565 |            4421 |           2848 |           0.799 |
|   2026 |     5731 |            6901 |           4421 |           0.771 |
|   2027 |       41 |             146 |             40 |           0.976 |

![growth](figures/E6_scaling_spatial_growth.png)

## 4. 别名冲突

- (a) 图谱中 13865 个 (类型, ent_key)，其中 **488** 个对应多个表述（3.5%；只差大小写/标点/空格，key 归一已合并）。
- 抽取记录原始 mention：14254 个 key，2690 个有多种写法，平均每个 key 2.75 种写法。
- (b) rapidfuzz 相似度 ≥ 92 但 key 不同的候选对（每类型比较出现最多的 4000 个 key，长度 ≥ 5）：

| 类型 | 比较的 key | 候选对 | 其中只差数字 |
|---|---|---|---|
| AnalysisTask | 2635 | 301 | 0 |
| Dataset | 1289 | 27 | 6 |
| Disease | 2871 | 126 | 5 |
| Method | 3714 | 110 | 10 |
| Platform | 1856 | 332 | 9 |
| Tissue | 972 | 8 | 4 |

共 904 对。多表述示例（按出现次数）：

- Platform `spatialtranscriptomicsunspecified`：Spatial Transcriptomics (unspecified) / Spatial transcriptomics (unspecified)（7619 条边）
- AnalysisTask `celltypeannotationphenotyping`：Cell Type Annotation & Phenotyping / Cell-Type Annotation & Phenotyping（3424 条边）
- Platform `multipleximmunofluorescence`：Multiplex Immunofluorescence / Multiplex immunofluorescence / multiplex immunofluorescence（1574 条边）
- Platform `multipleximmunohistochemistry`：Multiplex Immunohistochemistry / Multiplex immunohistochemistry / multiplex immunohistochemistry（706 条边）
- Platform `imagingmasscytometry`：Imaging Mass Cytometry / Imaging mass cytometry（624 条边）
- Disease `headandnecksquamouscellcarcinoma`：head and neck squamous cell carcinoma / head-and-neck squamous cell carcinoma（167 条边）
- Platform `spatialmultiomicsunspecified`：Spatial multi-omics (unspecified) / Spatial multiomics (unspecified)（158 条边）
- Platform `singlenucleusrnasequencingunspecified`：Single nucleus RNA sequencing (unspecified) / Single-nucleus RNA sequencing (unspecified)（137 条边）
- Platform `singlenucleusrnasequnspecified`：Single-nucleus RNA-seq (unspecified) / single-nucleus RNA-seq (unspecified)（120 条边）
- AnalysisTask `otherunsupervisedclustering`：OTHER:Unsupervised Clustering / OTHER:Unsupervised clustering / OTHER:unsupervised clustering（99 条边）

相似但 key 不同的候选对（排除只差数字，按较少一方的出现次数排序，前 25）：

| type         | a                                        | b                                          |   score |   n_a |   n_b |
|:-------------|:-----------------------------------------|:-------------------------------------------|--------:|------:|------:|
| Platform     | multipleximmunofluorescence              | multiplexedimmunofluorescence              |      96 |  1574 |   261 |
| Platform     | multipleximmunohistochemistry            | multiplexedimmunohistochemistry            |      97 |   706 |    93 |
| Platform     | multipleximmunofluorescenceunspecified   | multiplexedimmunofluorescenceunspecified   |      97 |    85 |    59 |
| Disease      | alzheimersdisease                        | alzheimerdisease                           |      97 |   319 |    52 |
| Platform     | singlecellrnasequencingunspecified       | singlecellsequencingunspecified            |      95 |   549 |    48 |
| Platform     | scrnasequnspecified                      | snrnasequnspecified                        |      95 |  1569 |    40 |
| Platform     | multiplexedimagingunspecified            | multipleximagingunspecified                |      96 |    44 |    37 |
| AnalysisTask | otherspatialtranscriptomicsprofiling     | otherspatialtranscriptomicprofiling        |      99 |    70 |    28 |
| AnalysisTask | otherbioinformaticsanalysis              | otherbioinformaticanalysis                 |      98 |    52 |    27 |
| Disease      | nonsmallcelllungcancer                   | smallcelllungcancer                        |      93 |   230 |    27 |
| AnalysisTask | othersinglecelltranscriptomicsanalysis   | othersinglecelltranscriptomicanalysis      |      99 |    29 |    23 |
| Platform     | insituhybridizationunspecified           | rnainsituhybridizationunspecified          |      95 |    72 |    23 |
| Method       | cibersort                                | cibersortx                                 |      95 |    70 |    21 |
| Disease      | nonsmallcelllungcarcinoma                | smallcelllungcarcinoma                     |      94 |   120 |    18 |
| AnalysisTask | otherspatialproteomicsprofiling          | otherspatialproteomicprofiling             |      98 |    46 |    17 |
| AnalysisTask | othersinglecelltranscriptomicprofiling   | othersinglecelltranscriptomicsprofiling    |      99 |    42 |    17 |
| Disease      | muscleinvasivebladdercancer              | nonmuscleinvasivebladdercancer             |      95 |    26 |    17 |
| Platform     | scrnasequnspecified                      | rnasequnspecified                          |      94 |  1569 |    17 |
| Platform     | snrnasequnspecified                      | rnasequnspecified                          |      94 |    40 |    17 |
| Platform     | multipleximmunohistochemistryunspecified | multiplexedimmunohistochemistryunspecified |      98 |    36 |    17 |
| AnalysisTask | othertranscriptomicprofiling             | othertranscriptomeprofiling                |      95 |    63 |    15 |
| Platform     | fluorescenceinsituhybridization          | fluorescenceinsituhybridizationfish        |      94 |    39 |    13 |
| AnalysisTask | otherspatialtranscriptomicsanalysis      | otherspatialtranscriptomicanalysis         |      99 |    60 |    11 |
| Disease      | lowgradeglioma                           | lowergradeglioma                           |      93 |    12 |    11 |
| Platform     | multipleximmunohistochemistry            | opalmultipleximmunohistochemistry          |      94 |   706 |    11 |

全部候选对见 `reports/E6_scaling_spatial_alias_candidates.csv`（可人工确认后追加到 data/vocab/aliases.tsv）。

## 5. 扩展领域成本估算

- 语料 `data/corpus/expansion_corpus.parquet`；按本报告实测每篇夜间价 ¥0.00302（同一 prompt 版本、同一推理强度）。换 schema v2 / 换推理强度后 prompt 长度和输出长度会变，需用新的小样本重测。
- 长度校正：缓存未命中部分（摘要正文）按扩展语料与本语料的平均标题+摘要长度之比缩放。

| --since   |    篇数 | 夜间价    | 高峰价（×2）   | 按摘要长度校正（夜间）   |   摘要长度比 |   耗时（小时，按实测吞吐） |
|:----------|------:|:-------|:----------|:--------------|--------:|---------------:|
| 全部        | 62309 | ¥188.1 | ¥376.2    | ¥187.8        |    0.99 |            2.6 |
| ≥2018     | 60375 | ¥182.3 | ¥364.5    | ¥182.2        |    1    |            2.5 |
| ≥2020     | 57751 | ¥174.3 | ¥348.7    | ¥174.6        |    1.01 |            2.4 |
| ≥2022     | 51009 | ¥154.0 | ¥308.0    | ¥154.7        |    1.02 |            2.1 |
| ≥2023     | 45560 | ¥137.5 | ¥275.1    | ¥138.5        |    1.04 |            1.9 |
| ≥2024     | 38594 | ¥116.5 | ¥233.0    | ¥117.7        |    1.05 |            1.6 |
| ≥2025     | 29813 | ¥90.0  | ¥180.0    | ¥91.2         |    1.07 |            1.2 |
| ≥2026     | 17485 | ¥52.8  | ¥105.6    | ¥53.8         |    1.1  |            0.7 |

