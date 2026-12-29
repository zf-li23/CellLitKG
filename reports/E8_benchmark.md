# E8-2 方法自报结果 vs 独立评测结果

命令：`python scripts/eval/case_study.py benchmark`

## 1. 定义

- **自报**：论文 PROPOSES 方法 X，且同篇 COMPARES(X, Y) 的结果为 X 更好（X 在头且 head_better，或 X 在尾且 tail_better），Y 不是本文提出的。
- **独立（Benchmark）**：category = Benchmark 的另一篇论文中 X 与 Y 的 COMPARES 结果，且该论文不提出 X 或 Y；结果统一转成以 X 为视角。
- **第三方（非 Benchmark）**：其他类型、且不提出 X/Y 的论文中的 X–Y 比较，作为次级证据单独列出。
- 来源合并：同一论文同一方法对，按 金标准(DeepSeek 全文) > 银标准(Claude 摘要) > 图谱(DeepSeek 摘要全量) 只取一条。
- 判定：独立结果全部或多数为 X 更好 → 一致；全部为 Y 更好 → 不一致；只有持平/互有胜负 → 部分一致；正反都有 → 证据冲突。

## 2. 数据规模

- 去重后的 COMPARES 边按来源：{'金标准(DeepSeek全文)': 738, '图谱(DeepSeek摘要全量)': 693, '银标准(Claude摘要)': 55}；category=Benchmark 的论文中有 COMPARES 的共 78 篇。
- 自报“X 优于 Y”的方法对：691 对（来自 273 篇论文）。
- Benchmark 判定分布：{'无独立证据': 690, '一致': 1}
- 第三方判定分布：{'无独立证据': 689, '一致': 2}

## 3. 有独立证据的方法对

| X | Y | 自报论文数 | Benchmark证据数 | Benchmark判定 | 第三方非Benchmark证据数 | 第三方判定 |
|---|---|---|---|---|---|---|
| BSNMani | Elastic Net | 1 | 0 | 无独立证据 | 1 | 一致 |
| BSNMani | Lasso | 1 | 0 | 无独立证据 | 1 | 一致 |
| PASTE2 | PASTE | 1 | 1 | 一致 | 0 | 无独立证据 |


## 4. 样例（带 PMID 和 evidence）

| X(提出方) | Y | 自报PMID | 自报evidence | 独立PMID | 独立论文类型 | 独立来源 | 独立结果(以X为视角) | 独立evidence |
|---|---|---|---|---|---|---|---|---|
| BSNMani | Elastic Net | 41282833 | the feature selection by BSNMani significantly outperformed Elastic Net and Lasso methods for prediction performance | 43020055 | Technology | gold | X_better | BSNMani achieves higher accuracy, AUROC, AUPRC, MCC, macro F1 score, precision, and specificity than those achieved by both Lasso and Elast… |
| BSNMani | Lasso | 41282833 | the feature selection by BSNMani significantly outperformed Elastic Net and Lasso methods for prediction performance | 43020055 | Technology | gold | X_better | BSNMani achieves higher accuracy, AUROC, AUPRC, MCC, macro F1 score, precision, and specificity than those achieved by both Lasso and Elast… |
| PASTE2 | PASTE | 37553263 | PASTE2 with the default parameter setting of α = 0.1, which uses both gene expression information and spatial informati… | 39123269 | Benchmark | gold | X_better | PASTE2 exhibited the greatest robustness to these perturbations, followed by PASTE, SPACEL, and GPSA. |


## 5. 方法级汇总：自报占优率 vs Benchmark 占优率（Benchmark 中至少 2 次比较）

方法对级别几乎没有可配对的独立证据，因此再按方法汇总：自报占优率 = 提出 X 的论文中 X 的比较里“X 更好”的比例；Benchmark 占优率 = 不提出 X 的 Benchmark 论文中同一比例（对手不要求相同）。

判定分布：{'部分一致(持平/不明确)': 1, '一致(Benchmark中多数占优)': 1}

| 方法 | 自报比较数 | 自报占优率 | Benchmark比较数 | Benchmark占优 | Benchmark落后 | 持平/互有胜负/不明确 | Benchmark占优率 | 判定 | Benchmark PMID |
|---|---|---|---|---|---|---|---|---|---|
| MICSSS | 2 | 100% | 3 | 0 | 0 | 3 | 0% | 部分一致(持平/不明确) | 34253580 |
| ctSVG | 3 | 67% | 3 | 1 | 0 | 2 | 33% | 一致(Benchmark中多数占优) | 42041225 |


### 5.1 Benchmark 中比较次数最多的方法/平台（≥ 4 次，不要求有自报）

多数常被评测的方法，其提出论文不在空间组学语料中（或摘要没有写出比较结果），所以无法与自报配对。

| 方法/平台 | Benchmark比较数 | 占优 | 落后 | 持平/互有胜负/不明确 | Benchmark论文数 | 语料中有自报 |
|---|---|---|---|---|---|---|
| Xenium | 26 | 5 | 1 | 20 | 10 | 否 |
| cell2location | 22 | 13 | 1 | 8 | 8 | 否 |
| CosMx | 16 | 0 | 1 | 15 | 6 | 否 |
| RCTD | 16 | 4 | 5 | 7 | 10 | 否 |
| Visium HD | 10 | 0 | 0 | 10 | 3 | 否 |
| SpatialDWLS | 9 | 0 | 4 | 5 | 5 | 否 |
| MERFISH | 8 | 0 | 1 | 7 | 4 | 否 |
| QuPath | 7 | 2 | 0 | 5 | 5 | 否 |
| Tangram | 7 | 0 | 3 | 4 | 4 | 否 |
| gimVI | 6 | 3 | 0 | 3 | 2 | 否 |
| Visium | 6 | 0 | 1 | 5 | 3 | 否 |
| NNLS | 6 | 4 | 2 | 0 | 1 | 否 |
| Multiplex immunofluorescence | 5 | 0 | 0 | 5 | 4 | 否 |
| HALO | 5 | 3 | 0 | 2 | 3 | 否 |
| SingleR | 5 | 4 | 0 | 1 | 1 | 否 |
| SRTsim | 5 | 2 | 0 | 3 | 1 | 否 |
| CARD | 5 | 2 | 1 | 2 | 3 | 否 |
| GeoMx Digital Spatial Profiler | 5 | 0 | 0 | 5 | 3 | 否 |
| Seurat | 5 | 0 | 3 | 2 | 3 | 否 |
| STANCE | 5 | 0 | 0 | 5 | 1 | 否 |
| Celina | 5 | 1 | 0 | 4 | 1 | 否 |
| MERSCOPE | 5 | 0 | 4 | 1 | 2 | 否 |
| Visium v1 | 5 | 0 | 1 | 4 | 1 | 否 |
| TMT-MS2 | 4 | 0 | 0 | 4 | 2 | 否 |
| SpaGE | 4 | 0 | 2 | 2 | 2 | 否 |


## 6. Benchmark 论文中最常被比较的方法对

（不要求有自报对应；用于看独立评测集中在哪些方法上。）

| 方法对 | 论文数 | PMID |
|---|---|---|
| cell2location vs RCTD | 7 | 35577954,36515467,38601476,38787371 |
| CosMx vs Xenium | 6 | 39763763,39877088,41006245,41107232 |
| cell2location vs SpatialDWLS | 4 | 35577954,36515467,38601476,40662813 |
| CosMx vs MERFISH | 3 | 39763763,39877088,41006245 |
| Visium HD vs Xenium | 3 | 40713820,41107232,41526977 |
| MERFISH vs Xenium | 3 | 39763763,39877088,41006245 |
| RCTD vs SpatialDWLS | 3 | 35577954,36515467,38601476 |
| GraphST vs STAGATE | 2 | 40966657,42188057 |
| Chromogenic immunohistochemistry vs Multiplexed immunofluorescence | 2 | 32717786,34266881 |
| CosMx vs Visium HD | 2 | 41107232,41526977 |
| CellProfiler vs variational autoencoder | 2 | 40766882,42300999 |
| CARD vs cell2location | 2 | 36941264,42949539 |
| HALO vs QuPath | 2 | 40475470,41005710 |
| MERSCOPE vs Xenium | 2 | 40542418,41266321 |
| gimVI vs Tangram | 2 | 35577954,36562244 |


## 7. 结论与局限

- 绝大多数自报的方法对在语料中找不到独立评测：Benchmark 论文数量少，而且摘要里通常只写总体结论，不列出两两比较。反过来，Benchmark 中被评测最多的方法（cell2location、RCTD、Tangram 等）其提出论文多不在空间组学语料中或没有被抽到 PROPOSES，因此自报与独立评测的交集很小；这是语料与抽取覆盖的结构性限制，不能据此推断自报结果整体是否得到复现。
- 金标准（全文）给出的 COMPARES 远多于摘要，但只覆盖 355 篇；独立证据主要来自全文抽取，扩大全文覆盖（尤其是 Benchmark 论文的全文）是提高这一案例可用性的关键。
- outcome 是 LLM 对原文措辞的归纳，指标、数据集未对齐；“一致/不一致”只表示两篇论文在同一方法对上的结论方向是否相同，不代表任何一方的结果更可信。
- 方法名靠别名表归一，变体（如 Seurat v3 / Seurat）未合并时会漏配。
