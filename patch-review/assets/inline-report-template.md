# 内联评审报告模板（默认输出）

来源：`projects/zephyr/prompts/report-template.md`、`projects/linux/prompts/inline-template.md`（396 行）、`src/workflows/gcc_patch_review.rs:1215-1234`。

## 格式规则（硬性）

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

## 输出骨架

```text
- [CRITICAL] <short problem description naming file and symbol>
  <trigger and evidence, wrapped at 78 characters, continuation lines
  indented by 2 spaces>

- [HIGH] <...>
  <...>

- [MEDIUM] <...>
  <...>

- [LOW] <...>
  <...>
```

- 严重度用全大写方括号：`[CRITICAL]` / `[HIGH]` / `[MEDIUM]` / `[LOW]`。
- 已存在的问题在描述开头标 `(pre-existing)`。
- 每条必须写明触发条件与证据，不写"建议加个检查以防万一"这类防御性编程请求。
- 无 findings 时只输出一行 `No issues found.`。
- speculative 发现仍要输出，描述中标明推测性质与缺哪一重证据。

## 降级策略

若逐字引用大段 diff 触发引用过滤（Sashiko 的 `RecitationPolicy::FallbackToFreeForm`），改用固定降级指令：只保留 Commit / Author / Subject 头 + 每条 finding 一句 `> ` 上下文行，不引用完整代码块，其余格式规则不变。

## 校验

报告生成前先运行 `scripts/validate_findings.py` 校验结构化结果；格式本身按上述规则自查（78 字符折行、无 markdown、无行号、按严重度排序）。
