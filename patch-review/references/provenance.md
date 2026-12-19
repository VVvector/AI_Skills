# 设计来源与原理对照

本 skill 移植自 Sashiko 项目（`D:\AI\新建文件夹\sashiko-main\sashiko-main`）的评审提示词体系；完整提取文档见工作区 `sashiko-review-prompts.md`。下表用于回溯与扩展：遇到"为什么这样规定"时查这里。

## 1. 三层提示词架构

| Sashiko 层 | 载体 | 本 skill 的对应 |
| --- | --- | --- |
| 系统提示模板 | `src/workflows/*_patch_review.rs` 的 `*_system_prompt()` | `stage-instructions.md` §0 包装模板 |
| 指南文件 | `projects/<proj>/prompts/*.md`，靠 `@include(...)` / `@includes` 注入 | `references/` 按阶段按需加载 |
| 知识层 | `maintainers/*.md`（人工策略，`+++` front matter 的 `paths`/`symbols`）+ `notes/`（源码生成并验证的代码事实） | Inputs 表中的团队不变量与 code notes；**本 skill 不内置具体项目知识** |

关键分工（`projects/sashiko/prompts/README.md:18-21`）：提示词承载**评审程序与判断**，不承载易变的代码事实。`projects/linux/prompts/README.md:20-22` 说得更直接。

## 2. 流水线

`build.rs` → `PROMPT_BUNDLE_FILES`（fingerprint revision）→ `$XDG_DATA_HOME/.../<namespace>/` → `PromptTemplate::render_for_model` → 每阶段 system + user prompt。

阶段与注入关系（`sashiko-review-prompts.md` 2.1）：planning → 正交分析 → dedup → verification（注入 `false-positive-guide.md` + `severity.md`）→ post-verification（工具深验）→ report（模板 + 确定性 validator）。本 skill 把 dedup 并入 Stage 3，把 validator 落为 `scripts/validate_findings.py`。

## 3. 逐条原理对照

| 本 skill 的机制 | 原始出处 | 原理 |
| --- | --- | --- |
| 正交问题类别切分 | `linux_patch_review.rs:447-509`（8 个 `STAGE_*_INSTRUCTION`）；`gcc_patch_review.rs:122-230` | 按失效机制而非文件切分，避免一个阶段同时承担多种判断 |
| 3 核心 + 5 可选、CRITICAL BIAS RULE | `linux_patch_review.rs:2637-2652` | 覆盖优先于省算力；安全域强制 high effort |
| 日期钉死、角色句、工具纪律、code_notes 非权威 | `gcc_patch_review.rs:56-86` | 消除相对时间误判、明确灾难性后果、降低轮次、源码权威 |
| 绝不 vibe-guess 编译/lint | `projects/sashiko/prompts/review-core.md:153-180` | "If you think a patch fails to compile, you have misread the code … do NOT report it" |
| 证据链 `source_ids` / `locations` | `gcc_patch_review.rs:1015-1037` | 任何结论可回溯到具体阶段的 concern |
| 三分类 + CRITICAL INVARIANT / DIRECTIVE | `gcc_patch_review.rs:232-267` | 有争议不做驳回，交工具深验；重复不是证据 |
| 误报治理与 Final Filter 四问 | `projects/linux/prompts/false-positive-guide.md:1-21, 542-567` | 把"别啰嗦"变成独立阶段 + 可检查清单 |
| 双向防偏（Anti-Charity / NON-DISMISSAL） | `projects/linux/prompts/performance.md:49`；`linux_patch_review.rs:485-497` | 压误报同时防漏报式慈善 |
| 严重度三维校准、speculative 封顶 Medium | `projects/linux/prompts/severity.md:18-65` | 标签可审计，推测结论不丢弃也不放大 |
| 输出格式即协议 | `gcc_patch_review.rs:1215-1234`；`projects/zephyr/prompts/report-template.md` | `text_with_validator` + recitation 降级；本 skill 用 `validate_findings.py` + 模板 |
| 两条不可信内容规则、Template vs Included | `prompt-injection.md`；`src/workflow/prompt.rs:54-60` | 结构性防注入，替换值不重扫指令 |

## 4. 与本 skill 之前两篇文章的一致处

- 2015（Blake Smith）：风格/缩进归自动化 → Sashiko 的 "The linter already ran" 与模板禁风格评论；PR 描述写 why → 完整 commit message 注入与 commit message 卫生；提问式反馈 → 模板反过来要求"直接陈述 + 证据 + 修法"。
- 2026（Fighting Slop）：Codify → `maintainers/*.md` 人工版不变量库；Prove/Debate/Own → `locations`/`severity_explanation`/`source_ids` 证据工件、inconclusive → post-verification 决策通道、策略由人工维护并带 fingerprint。

Sashiko 的路线是"把评审判断工程化为可版本化、可校验、可分阶段验证的工件"，但产出仍是给 maintainer 看的纯文本报告——**人类始终是决策者**。本 skill 保留这一身份设定，并沿用 `code-review` skill 的 `Reviewer Identity` 结论：agent 执行、人类持有心智模型与决策权，2015 篇的人类社交话术在 agent 直接输出时不适用。

## 5. 有意做的裁剪

- 不复制 8 个项目的全部 `severity.md` / `false-positive-guide.md` 正文；改为一份通用三维校准 + 15 类误报速查，并要求按项目 profile 调整后果标尺。
- 不实现 git worktree、prompt bundle fingerprint、recitation 降级等运行时基础设施；这些属于服务端能力，WorkBuddy 对话中由工具调用替代。
- `maintainers/*.md` 的 `paths`/`symbols` 确定性选取改为"用户提供团队规则"或按需 grep 仓库约定文件；若在具体仓库长期使用，可把这些规则沉淀进 `code-review` skill 的不变量库。
