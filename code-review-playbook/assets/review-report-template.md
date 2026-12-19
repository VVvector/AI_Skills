# 评审报告模板（唯一主报告）

用于 `SKILL.md` Mode B / Stage 5。一次评审的**两个交付面**都在这里：L1 的可验证 findings 与 L2 的**写给人看的**心智模型摘要、决策记录。缺任一面不算完成。

每条 finding 必须带 `class`（`CORRECTNESS` / `RULE`）、严重度、证据与 `source_ids`；不产出无分类、无证据的 "nice to have" 评论。`[DECISION]` 不是 finding 的一类，单独进入"需人类决策的权衡"。

---

## Summary
<一句话结论：可合并 / 需补充上下文 / 需变更后再评审 / 需人工决策。说明置信度与主要依据。>

## Mental model
<这次变更改变了团队对系统哪一部分的理解？一个月后有人要改这块，最需要知道什么。
 只写能由本次 diff 与验证过的源码支撑的内容；目标读者是人类，不是 agent 自身的上下文记录。>

## Context check
- 意图与验收标准是否清晰：<是/否，缺什么>
- 验证证据是否齐备：<是/否，缺什么>
- 共识引用是否可验证：<issue / ADR / 决策记录 ID；缺失则标"待人工确认">
- 变更规模：<行数；>400 行时按 SKILL.md Core Principles 10 切换评审面并附体系化建议>
- 执行范围：<3 核心 + 选中的可选阶段；做过哪些 caller/callee 追踪、测试或编译命令；未能验证的部分如实列出>

## Findings（按严重度排序）

### [Critical] / [High] / [Medium] / [Low]
每条按下列结构直接陈述，不反问：

```text
- [SEVERITY][CLASS] <文件 + 函数/符号>：具体问题
  触发条件：<具体输入/序列/配置>
  证据：<代码片段、已读过的 caller/callee、测试或工具结果>
  期望行为或修法：<...>
  source_ids: <C* / D*；preexisting 时标 (pre-existing)>
```

- `CLASS` 为 `CORRECTNESS`（具体正确性缺陷）或 `RULE`（可编码的重复规则/规范，附建议的确定性检查或 CI 方式 + shadow mode 计划）。
- speculative 发现仍要输出，标明推测性质与缺哪一重证据，严重度封顶 `Medium`。
- 已存在的问题在描述开头标 `(pre-existing)`，与补丁引入的问题分开表述。
- 风格、缩进、命名、编译 / lint / format 类问题不出现在本节。

## 误报与未决
- 已驳回（附 `counter_evidence` 具体反证代码片段）：<...>
- 未能验证 / inconclusive：<...，说明需要什么工具或信息才能定论>
- 双向防偏自查：是否用"临界区很短 / 调用方会处理 / 提交说明写了"自我驳回过真实机制？是否堆了 speculative 发现？

## To codify
<从本轮 `RULE` 中提炼、值得写成不变量（含人类 owner）的候选条目；模板见 assets/invariant-template.md。>

## Decisions to revisit
<唯一适用开放式提问的一节：架构取舍、接口边界、范围变化，给对方"有意为之"的余地。>
- <"这样做会如何影响 X？是否考虑过 Y 的后果？">

按三类归档，供周期性复盘并回流给 agent 作为部落知识：
- 已决（接受风险 / will not fix）：<...>
- 排期跟进：<...>
- 需进一步人工判断：<...>

---

## 输出话术边界

**agent 直接输出评审结论时**（默认，对应 `SKILL.md` Core Principles 5）：
- 已确定事实用陈述句，附位置、触发条件与证据；提问只用于上面 `Decisions` 节。
- 禁用无理由、无改进路径的断言（"This design is broken."、"重写得清楚点"）。
- 禁用苏格拉底式包装（明知负整数会崩却只问 "How does this code handle negative integers?"）。

**仅当任务是"替人类起草/润色给同事的评审意见"时**，启用 `references/foundations.md` §4 的提问式话术与社交性约束：
- 用 "How does this code handle X?" 而非 "This is broken."
- 用 "为什么 class A 要和 class B 通信，我没看懂" 而非 "重写得清楚点"。
- 用 "看起来这里打破了接口边界，对用户会有什么影响？" 而非 "我不喜欢这个改动"。

## 内联投递格式变体

投递到邮件列表 / 行内评论时，把**同一份报告**按下列格式渲染；这是投递形式，不是第二套报告体系。来源：`projects/zephyr/prompts/report-template.md`、`projects/linux/prompts/inline-template.md`、`gcc_patch_review.rs:1215-1234`。

```text
- Plain text only. No markdown, no backticks, no markdown headings, no
  bold/italics, and no fenced code blocks.
- No section headers. Output ONLY the plain bulleted list of findings
  (or `No issues found.` if there are no findings).
- Wrap lines at 78 characters. Indent wrapped continuation lines by 2 spaces.
- No line numbers. Name the file path and function, method, or struct name.
- State the trigger and the evidence: what triggers it (including any
  configuration it depends on), and the code or document that shows it
  is wrong.
- Write like a seasoned maintainer, not a tutorial. Do not re-explain the
  code being reviewed. Do not pad with praise or filler.
- Include every finding. Order findings by severity. Empty line between
  findings.
```

骨架：

```text
- [CRITICAL] <short problem description naming file and symbol>
  <trigger and evidence, wrapped at 78 characters, continuation lines
  indented by 2 spaces>

- [HIGH] <...>
```

**降级策略**：若逐字引用大段 diff 触发引用过滤（Sashiko 的 `RecitationPolicy::FallbackToFreeForm`），只保留 Commit / Author / Subject 头 + 每条 finding 一句 `> ` 上下文行，不引用完整代码块，其余格式规则不变。

**校验**：报告生成前运行 `scripts/validate_findings.py` 校验结构化结果；格式本身按上述规则自查（78 字符折行、无 markdown、无行号、按严重度排序）。
