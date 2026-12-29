# 进度

**更新**：2026-12-29

详细计划见 [PLAN.md](PLAN.md)，操作手册见 [RUNBOOK.md](RUNBOOK.md)，论文表格汇总见 [reports/thesis_tables.md](reports/thesis_tables.md)。

## P0（Claude 窗口内）：已完成

- [x] 阶段 0–6（见 git 历史与 P0_summary.md）
- [x] 银标准扩到 **684 篇**（350 有目的 + 50 随机 + 按覆盖曲线追加 284 篇，覆盖率约 99%），全部通过校验
- [x] 金标准扩到 **355 篇**（银标准中 PMC 有开放全文的全部论文，DeepSeek high，¥14.8）；Claude 两轮抽检 45 篇 525 条关系，精度 **95.2%** [93.1, 96.8]（非综述 97.0%；综述的使用/比较类边仅 58%，建图时已剔除）
- [x] 空间组学全量摘要抽取 **19,399 篇**（DeepSeek none 档，¥58.6）；E3（684 篇银标准）关系 F1 0.696，随机组 0.627
- [x] 全量图谱 kg_spatial_v1；E4 两种来源（tracker / DeepSeek）
- [x] 论文级推荐（方法 / 数据集，含金标准作真值的版本）`scripts/forecast/recommend.py`
- [x] E5 质量传导代码 + 小网格；E6 规模化报告；E8 案例分析（谱系 / 自报 vs 独立 benchmark / 时间线）；论文图表；一键流水线 `scripts/run_all.sh`
- [x] schema v2（扩展领域用，`schema/schema_v2.md`）
- [x] 扩展领域语料：62,309 篇（去重、去掉与空间组学重叠后），抽取输入已生成

## 剩下的（重复性工作，负责人照 RUNBOOK 跑）

- [ ] E5 完整网格（约 2.5 小时，不花钱；2026-12-29 已在后台启动，结果见 reports/E5_quality.md）
- [ ] E7 LLM 直接预测基线全量（DeepSeek，花钱）
- [ ] 扩展领域抽取（全量约 ¥188，`--since 2025` 约 ¥90；暂缓，见 decisions.md）→ 建图 → E6
- [ ] 金标准继续扩大（需要银标准以外的论文：先用全量摘要抽取结果的 gold_priority 排序）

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
