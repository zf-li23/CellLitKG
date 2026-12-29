# E8-3 实体时间线

命令：`python scripts/eval/case_study.py timeline --entities Visium MERFISH Xenium CODEX cell2location Tangram SpaGCN`

- 数据：`kg_spatial_v1`（tracker 弱标签 + DeepSeek 摘要全量抽取），实体按别名表归一，并去掉 10x / Vizgen / Akoya 厂商前缀；带后缀的变体（Visium HD、Xenium Prime）是不同实体，不计入。
- 论文数 = 与该实体有任一论文级关系（USES_PLATFORM / USES_METHOD / PROPOSES / …）的不同 PMID 数。
- 首次出现年份按 schema §5.4 排除 Review；同时给出含 Review 的年份作对照。
- 共现：同一篇论文中出现的任务 / 组织 / 疾病，按年统计论文数前 3（任务合并了 tracker tags 与 DeepSeek 抽取的 PERFORMS_TASK；组织、疾病只来自 DeepSeek）。语料年份由 tracker 给出，2016 年之前的论文归在 2016。

## 汇总

| 实体 | 论文数 | 首次出现(非Review) | 首次出现(含Review) | 首次出现PMID | 匹配到的写法 |
|---|---|---|---|---|---|
| Visium | 858 | 2016 | 2016 | 27365449,27849009 | Visium; 10x Visium; 10x Genomics Visium |
| MERFISH | 229 | 2016 | 2016 | 27241748,27625426,27911841 | MERFISH; Vizgen MERFISH |
| Xenium | 296 | 2023 | 2023 | 37422469,37577665,37698995 | Xenium; 10x Xenium |
| CODEX | 157 | 2021 | 2020 | 33548142,34093591,34215862 | CODEX / PhenoCycler; CODEX |
| cell2location | 19 | 2022 | 2022 | 35027729,35577954 | cell2location |
| Tangram | 10 | 2021 | 2021 | 34711971 | Tangram |
| SpaGCN | 2 | 2021 | 2021 | 34711970 | SpaGCN |


### 每年论文数

| 实体 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Visium | 2 | 0 | 5 | 2 | 4 | 15 | 48 | 92 | 133 | 221 | 336 |
| MERFISH | 3 | 0 | 1 | 3 | 2 | 7 | 6 | 26 | 29 | 71 | 81 |
| Xenium | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 7 | 16 | 73 | 200 |
| CODEX | 0 | 0 | 0 | 0 | 1 | 10 | 12 | 15 | 32 | 36 | 51 |
| cell2location | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 1 | 3 | 2 | 11 |
| Tangram | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 2 | 0 | 1 | 5 |
| SpaGCN | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 |


## Visium

| 年份 | 论文数 | 任务 top3 | 组织 top3 | 疾病 top3 |
|---|---|---|---|---|
| 2016 | 2 | Spatial Preprocessing(1) | brain(1); gingiva(1) | breast cancer(1); periodontitis(1) |
| 2018 | 5 | Niche & Microenvironment(3); Spatial Domain Identification(3); Cell-Type Deconvolution(2) | female cone(1); gingiva(1); inflorescence(1) | cutaneous melanoma(1); periodontitis(1); prostate cancer(1) |
| 2019 | 2 | Cell Type Annotation & Phenotyping(1); Cell-Type Deconvolution(1); Differential Expression & Pathway Analysis(1) | synovial membrane of synovial joint(1) | rheumatoid arthritis(1); spondyloarthritis(1) |
| 2020 | 4 | Spatial Alignment & Integration(2); Spatial Domain Identification(2); Spatial Integration(2) | - | ductal breast carcinoma in situ(1); invasive ductal breast carcinoma(1); pancreatic ductal adenocarcinoma(1) |
| 2021 | 15 | Spatial Domain Identification(9); Cell-Type Deconvolution(7); Spatial Preprocessing(5) | brain(5); kidney(3); liver(2) | cancer(2); Alzheimer's disease(1); HER2 positive breast cancer(1) |
| 2022 | 48 | Spatial Domain Identification(24); Niche & Microenvironment(15); Cell-Type Deconvolution(15) | brain(5); kidney(5); dorsolateral prefrontal cortex(2) | breast cancer(4); cancer(4); Alzheimer's disease(3) |
| 2023 | 92 | Spatial Domain Identification(43); Niche & Microenvironment(32); Cell-Type Deconvolution(24) | brain(10); kidney(5); pancreas(4) | breast cancer(6); cancer(5); COVID-19(3) |
| 2024 | 133 | Spatial Domain Identification(62); Niche & Microenvironment(55); Cell-Type Deconvolution(42) | brain(9); liver(9); heart(6) | cancer(9); colorectal cancer(6); breast cancer(5) |
| 2025 | 221 | Spatial Domain Identification(111); Niche & Microenvironment(95); Cell-Type Deconvolution(74) | brain(15); dorsolateral prefrontal cortex(13); lung(13) | breast cancer(17); cancer(16); colorectal cancer(15) |
| 2026 | 336 | Niche & Microenvironment(173); Spatial Domain Identification(145); Cell-Cell Communication(120) | brain(30); liver(19); lung(18) | breast cancer(25); colorectal cancer(20); cancer(12) |


全期富集最高的共现实体（共现论文数 ≥ 5，lift = 共现比例 / 全语料比例）：

| 类型 | 实体 | 共现论文数 | 富集倍数(lift) |
|---|---|---|---|
| 任务 | Gene Imputation | 75 | 5.3 |
| 任务 | Spatial Preprocessing | 114 | 4.4 |
| 任务 | Gene Imputation & Resolution Enhancement | 39 | 4.0 |
| 组织 | femur | 6 | 16.5 |
| 组织 | dorsolateral prefrontal cortex | 34 | 10.0 |
| 组织 | gingiva | 5 | 5.5 |
| 疾病 | fibrosis | 5 | 2.6 |
| 疾病 | breast cancer | 58 | 2.2 |
| 疾病 | Crohn disease | 5 | 2.2 |


## MERFISH

| 年份 | 论文数 | 任务 top3 | 组织 top3 | 疾病 top3 |
|---|---|---|---|---|
| 2016 | 3 | Image-Based Analysis(3); Spatial Preprocessing(1) | brain(1) | - |
| 2018 | 1 | Cell Type Annotation & Phenotyping(1); Image-Based Analysis(1) | - | - |
| 2019 | 3 | Image-Based Analysis(3); Differential Expression & Pathway Analysis(1); Image Processing & Feature Extraction(1) | - | - |
| 2020 | 2 | Image Processing & Feature Extraction(1); Image-Based Analysis(1) | - | - |
| 2021 | 7 | Spatial Domain Identification(4); Image-Based Analysis(3); Cell Type Annotation & Phenotyping(3) | primary motor cortex(2); brain(1); fetal liver(1) | cancer(1) |
| 2022 | 6 | Cell Type Annotation & Phenotyping(2); Cell-Cell Communication(2); Gene Imputation(2) | brain(1) | Alzheimer's disease(1); cancer(1) |
| 2023 | 26 | Image-Based Analysis(9); Benchmarking & Evaluation(8); Spatial Domain Identification(7) | brain(5); frontal cortex(1); hypothalamic preoptic region(1) | cancer(4); Alzheimer disease(1); Chronic pain(1) |
| 2024 | 29 | Image-Based Analysis(13); Spatial Integration(10); Spatial Domain Identification(8) | brain(6); liver(3); embryo(2) | cancer(4); Chronic pain(1); Parkinson's disease(1) |
| 2025 | 71 | Spatial Domain Identification(30); Image-Based Analysis(29); Niche & Microenvironment(21) | brain(17); embryo(5); heart(5) | breast cancer(7); cancer(4); Alzheimer's disease(3) |
| 2026 | 81 | Niche & Microenvironment(30); Spatial Domain Identification(30); Benchmarking & Evaluation(25) | brain(17); collection of basal ganglia(5); liver(5) | breast cancer(5); cancer(4); melanoma(3) |


全期富集最高的共现实体（共现论文数 ≥ 5，lift = 共现比例 / 全语料比例）：

| 类型 | 实体 | 共现论文数 | 富集倍数(lift) |
|---|---|---|---|
| 任务 | Spatial Data Simulation | 9 | 6.7 |
| 任务 | Gene Imputation | 19 | 5.0 |
| 任务 | Image-Based Analysis | 88 | 4.4 |
| 组织 | collection of basal ganglia | 5 | 27.5 |
| 组织 | olfactory bulb | 5 | 7.0 |
| 组织 | embryo | 9 | 5.5 |
| 疾病 | melanoma | 5 | 1.9 |
| 疾病 | breast cancer | 12 | 1.7 |
| 疾病 | Alzheimer's disease | 6 | 1.6 |


## Xenium

| 年份 | 论文数 | 任务 top3 | 组织 top3 | 疾病 top3 |
|---|---|---|---|---|
| 2023 | 7 | Benchmarking & Evaluation(4); Multi-Omics Integration(3); Niche & Microenvironment(3) | brain(1) | cancer(4); glioblastoma(1); malignant glioma(1) |
| 2024 | 16 | Spatial Domain Identification(6); Image-Based Analysis(5); Cell Type Annotation & Phenotyping(5) | brain(3); dorsolateral prefrontal cortex(2); heart(1) | cancer(3); breast cancer(1); diabetes mellitus(1) |
| 2025 | 73 | Spatial Domain Identification(31); Image-Based Analysis(30); Niche & Microenvironment(23) | kidney(7); skin(6); brain(5) | breast cancer(7); cancer(4); glioblastoma(3) |
| 2026 | 200 | Niche & Microenvironment(118); Spatial Domain Identification(75); Cell-Cell Communication(58) | brain(17); lung(13); liver(10) | cancer(18); breast cancer(17); colorectal cancer(14) |


全期富集最高的共现实体（共现论文数 ≥ 5，lift = 共现比例 / 全语料比例）：

| 类型 | 实体 | 共现论文数 | 富集倍数(lift) |
|---|---|---|---|
| 任务 | Spatial Registration & Alignment | 5 | 6.0 |
| 任务 | Cell Segmentation | 35 | 5.1 |
| 任务 | Gene Imputation | 24 | 4.9 |
| 组织 | synovial membrane of synovial joint | 6 | 5.8 |
| 组织 | dorsolateral prefrontal cortex | 5 | 4.3 |
| 组织 | colon | 7 | 3.0 |
| 疾病 | type 2 diabetes mellitus | 5 | 7.4 |
| 疾病 | breast cancer | 25 | 2.8 |
| 疾病 | ovarian cancer | 5 | 2.6 |


## CODEX

| 年份 | 论文数 | 任务 top3 | 组织 top3 | 疾病 top3 |
|---|---|---|---|---|
| 2020 | 1 | Cell Phenotyping(1); Spatial Neighborhood & Niche(1) | - | - |
| 2021 | 10 | Cell Phenotyping(8); Cell Type Annotation & Phenotyping(5); Spatial Neighborhood & Niche(4) | kidney(2); tonsil(2); colon(1) | Cutaneous T-cell lymphoma(2); cancer(2); Ebola virus disease(1) |
| 2022 | 12 | Cell Phenotyping(6); Benchmarking & Evaluation(5); Cell Type Annotation & Phenotyping(4) | kidney(2); liver(1) | cancer(3); autoimmune disease(1); colorectal cancer(1) |
| 2023 | 15 | Cell Phenotyping(10); Cell Type Annotation & Phenotyping(8); Cell-Cell Interaction(6) | lung(2); breast(1); endometrium(1) | cancer(2); COVID-19(1); esophageal squamous cell carcinoma(1) |
| 2024 | 32 | Cell Phenotyping(26); Cell Type Annotation & Phenotyping(19); Spatial Neighborhood & Niche(14) | lymph node(3); brain(2); corpus callosum(2) | cancer(4); lymphoma(3); head-and-neck squamous cell carcinoma(2) |
| 2025 | 36 | Cell Phenotyping(22); Niche & Microenvironment(16); Spatial Neighborhood & Niche(15) | lung(4); bone marrow(2); skin(2) | cancer(3); ovarian cancer(3); colorectal cancer(3) |
| 2026 | 51 | Cell Phenotyping(28); Niche & Microenvironment(28); Spatial Neighborhood & Niche(25) | liver(6); bone marrow(3); kidney(3) | cancer(6); colorectal cancer(3); breast cancer(2) |


全期富集最高的共现实体（共现论文数 ≥ 5，lift = 共现比例 / 全语料比例）：

| 类型 | 实体 | 共现论文数 | 富集倍数(lift) |
|---|---|---|---|
| 任务 | Antibody Panel Design & Validation | 15 | 6.1 |
| 任务 | Cell-Type Annotation & Deconvolution | 15 | 5.6 |
| 任务 | Cell-Cell Interaction | 49 | 4.8 |
| 组织 | tonsil | 7 | 12.6 |
| 组织 | bone marrow | 5 | 5.3 |
| 组织 | lymph node | 7 | 5.0 |
| 疾病 | melanoma | 7 | 3.8 |
| 疾病 | colorectal cancer | 7 | 1.5 |
| 疾病 | hepatocellular carcinoma | 5 | 1.2 |


## cell2location

| 年份 | 论文数 | 任务 top3 | 组织 top3 | 疾病 top3 |
|---|---|---|---|---|
| 2022 | 2 | Cell-Type Deconvolution(2); Spatial Integration(2); Benchmarking & Evaluation(1) | brain(1); gut(1); hypothalamus(1) | - |
| 2023 | 1 | Benchmarking & Evaluation(1); Cell-Type Deconvolution(1) | - | - |
| 2024 | 3 | Benchmarking & Evaluation(3); Cell-Type Deconvolution(3); Data Simulation(1) | dorsolateral prefrontal cortex(1); liver(1); primary motor cortex(1) | amyotrophic lateral sclerosis(1); cardiovascular disorder(1); chronic kidney disease(1) |
| 2025 | 2 | Cell-Type Deconvolution(2); Benchmarking & Evaluation(1); Cell-Cell Communication & Interaction(1) | - | colorectal cancer(1) |
| 2026 | 11 | Cell-Type Deconvolution(11); Cell-Cell Communication(6); Biomarker & Prognosis(5) | brain(1); salivary gland(1); stomach(1) | adenoid cystic carcinoma(1); breast cancer(1); colorectal cancer(1) |


全期富集最高的共现实体（共现论文数 ≥ 5，lift = 共现比例 / 全语料比例）：

| 类型 | 实体 | 共现论文数 | 富集倍数(lift) |
|---|---|---|---|
| 任务 | Cell-Type Deconvolution | 19 | 10.2 |
| 任务 | Benchmarking & Evaluation | 8 | 5.8 |
| 任务 | Spatial Trajectory Inference | 5 | 4.9 |


## Tangram

| 年份 | 论文数 | 任务 top3 | 组织 top3 | 疾病 top3 |
|---|---|---|---|---|
| 2021 | 1 | Image-Based Analysis(1); Multi-Omics Integration(1); Spatial Alignment & Integration(1) | brain(1) | - |
| 2022 | 1 | Benchmarking & Evaluation(1); Cell-Type Deconvolution(1); Gene Imputation(1) | - | - |
| 2023 | 2 | Benchmarking & Evaluation(2); Cell Phenotyping(1); Cell Type Annotation & Phenotyping(1) | - | - |
| 2025 | 1 | Benchmarking & Evaluation(1); Cross-Modal Prediction(1); Data Simulation(1) | mouse(1) | - |
| 2026 | 5 | Biomarker & Prognosis(3); Preprocessing & QC(3); Spatial Alignment & Integration(3) | ascending aorta(1) | aortic aneurysm(1); breast cancer brain metastasis(1); cancer(1) |


全期富集最高的共现实体（共现论文数 ≥ 5，lift = 共现比例 / 全语料比例）：

| 类型 | 实体 | 共现论文数 | 富集倍数(lift) |
|---|---|---|---|
| 任务 | Spatial Alignment & Integration | 6 | 11.4 |


## SpaGCN

| 年份 | 论文数 | 任务 top3 | 组织 top3 | 疾病 top3 |
|---|---|---|---|---|
| 2021 | 1 | Differential Expression & Pathway Analysis(1); Spatial Domain Identification(1); Spatially Variable Genes(1) | - | - |
| 2026 | 1 | Cell Type Annotation & Phenotyping(1); Spatial Domain Identification(1); Spatial Statistics(1) | prostate(1) | prostate cancer(1) |


全期富集最高的共现实体（共现论文数 ≥ 5，lift = 共现比例 / 全语料比例）：

（无）



![每年论文数](figures/E8_timeline_counts.png)


## 局限

- 年份来自 tracker（不是 PubMed 电子出版日期），语料的起点年份之前的论文被归入起点年，因此早期平台（如 MERFISH、CODEX）的“首次出现”受语料截断影响，只代表语料内的首次出现。
- tracker 把 2016 年的 Spatial Transcriptomics（Ståhl et al., Visium 的前身）等论文标成 Visium，所以 Visium 的“首次出现”早于其 2019 年商业化，这是弱标签口径问题；MERFISH、CODEX 的早期年份同理受 tracker 标签与语料起点影响。
- 计算方法（cell2location、Tangram、SpaGCN）只能来自 DeepSeek 摘要抽取，摘要中常不写所用软件，论文数显著低估；平台还有 tracker 弱标签补充，两类实体的绝对数不可直接比较。
- 2026 年之后的少量记录（语料中年份异常的论文）已排除。
