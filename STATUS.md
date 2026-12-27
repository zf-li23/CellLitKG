# 进度

**更新**：2026-12-27 早

详细计划见 [PLAN.md](PLAN.md)。

## 当前阶段：阶段 0 → 阶段 1

- [x] 确定下游任务、扩展领域、仓库名和三级标注体系（见 decisions.md）
- [x] schema v0 和 15 篇试标（`schema/`，`annotations/pilot/`）
- [x] 执行计划（PLAN.md）
- [ ] 阶段 0：建 .venv，语料去重并补发表月份，冻结 schema v1
- [ ] 阶段 1：铜标准（领域级）及自动核实
- [ ] 阶段 2：银标准选文（350 篇 + 50 篇随机对照组）
- [ ] 阶段 3：只给标题的铜标准 → 银标准
- [ ] 阶段 4–6：DeepSeek 流程和概念验证、知识图谱和预测、交接

## 待确认

- 毕设的时间节点（开题、中期、提交、答辩）
- PLAN.md §10 的默认值是否认可

## 标注过程中发现的问题（归一化和 v2 时处理，银标准期间指令不变以保证批次一致）

- "未指定平台"的兜底名称不统一（`Spatial omics (unspecified)`、`scRNA-seq (unspecified)` 等）：在 aliases.tsv 中统一映射
- 受控任务词表缺少单细胞任务（非空间轨迹、CNV/克隆演化、变异检测、肽段鉴定等）：扩展领域前补充
- applied 与 peripheral 的界线：标注者实际执行的规则是"论文自己的空间/单细胞分析产生了分析任务才算 applied，只作验证的算 peripheral"，写进 schema v2
- 一对多比较（"X 和 Y 优于其余方法""优于现有方法"）没有统一写法；schema v2 需要规定
- Platform 的 `modality` 只能填一个值，DSP（RNA + 蛋白）、multiome 之类放不下；v2 改成列表
- 疾病名已经隐含器官时（colitis、psoriasis）要不要标 Tissue，前后标得不一致；综述中"涵盖了某方法"暂时标成 USES_METHOD（low）
- 银标准实际每篇约 900 输出 token（计划 600）
- 综述里点名的方法：有的批次标为 USES_METHOD（low），有的批次不标——v2 统一（建议加 COVERS_METHOD 或一律不标）；预测中综述只作特征，影响有限
- 模态枚举缺"非空间单细胞蛋白组"（CyTOF、流式）和 bulk 检测（CUT&Tag）
- 只在组织层面做、组织内部不分空间的检测（多组织 LC-MS、显微切割后的 bulk RNA-seq）算不算 Platform，没有判定规则
- 词表缺：扰动预测、差异转录本使用、非空间拟时序、批次整合（目前用 OTHER:）
- USES_METHOD 与 DERIVED_FROM(uses_frozen / adopts_component) 的边界需要在 v2 写清
- 配体-受体数据库（CellChatDB）、LIANA+ 等是 Method 还是 Dataset，边界未定；"与 N 种现有方法相比"不点名时 COMPARES 标不出，是 gold_priority 3 分偏多的主因
