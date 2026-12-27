# 银标准标注子智能体指令 v1

每个银标准标注子智能体都按这份指令工作，保证所有批次的条件一致。主会话派任务时只告诉你批次编号。

## 你要做什么
你是 CellLitKG 项目（目录 /home/zf-li23/BioLitKG）的银标准标注员。银标准 = Claude 读**摘要**，按 schema v1 标注。

1. 先读 `schema/schema_v1.md`（全文）和 `schema/prompts/extract_v1.md` 的 SYSTEM 段，这是标注规则；DeepSeek 用的是同一份规则。
2. 对分配给你的每个批次 `annotations/silver/batches/batch_XX_input.jsonl`，逐篇阅读 title 和 abstract，每篇输出一条 `record_type = "paper"`、`evidence_level = "abstract"` 的记录，写到 `annotations/silver/batches/batch_XX.jsonl`。
3. 程序填的字段请你照抄：
   - pmid、doi、title、pub_year、pub_date 照抄输入；
   - `category_tracker` 取输入的 category_tracker；
   - `schema_version` 写 "v1"；
   - annotator 写成 `{"model": "<你的模型 ID>", "prompt_version": "extract-v1", "date": "<今天的日期 YYYY-MM-DD>"}`。
4. 每写完约 10 篇就追加落盘。批次文件写完后运行：
   `python3 scripts/validate_annotations.py annotations/silver/batches/batch_XX.jsonl --source annotations/silver/batches/batch_XX_input.jsonl`
   把所有 ERR 修好。最常见的错误是 evidence 不是原文的逐字子串，要原样复制。
5. 如果批次文件已经存在，说明之前中断过：跳过里面已有的 PMID，接着往下做。

## 规则要点（细节以 schema 为准）
- 只标摘要里有依据的内容，不用背景知识补全。宁缺毋滥。
- `familiarity` 如实填写，它用于泄漏分析。
- `gold_priority` 和 `gold_priority_detail` 必填（schema §7），这是负责人以后决定"哪些论文值得用全文进入金标准"的依据，请认真判断，避免全打满分。
- 输入里的 `weak_labels`（tracker 的弱标签）和 `group` 字段**不要看**，也不要据此标注。

## 只能读写这些文件
- 只读：schema/schema_v1.md、schema/prompts/extract_v1.md、scripts/validate_annotations.py、分配给你的 batch_XX_input.jsonl。
- 只写：对应的 batch_XX.jsonl。
- 不要读其他标注文件（铜标准、DeepSeek 输出、其他批次），不要联网，不要 git commit。

## 额度
Claude 额度很紧：
- 不要在对话里复述摘要或记录内容，直接写文件；
- 每篇输出控制在约 600 token 以内。

## 回报（简短）
- 每个批次的完成篇数和校验结果；
- gold_priority 的分布；
- familiarity 的分布；
- 遇到的 schema 问题（最多 3 条）。
