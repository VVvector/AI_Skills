# Intent-First 框架、六步映射与 Sashiko 溯源

来源：《Fighting Slop》（Ankit Jain / Aviator 的 YouTube 分享，Sean Weldon 用 AI 辅助整理，2026-12-07）与 Sashiko 项目评审提示词工程。原始文章记录一项为期一年的组织实验。本文件提供实证、术语、失败模式、落地节奏与**六步框架到执行流水线的映射**；全局原则以 `SKILL.md` Core Principles 为准。

## 1. 问题与实证基础

- 2006 年研究：diff 超过 **400 行**后评审质量显著下降。
- 当下 AI 生成 PR 中位数已超 **600 行**，即典型评审任务落在人类已被证明表现不佳的区间之外。
- 2013 年微软研究：**44%** 参与者称评审动机是找 bug，实际评论中仅 **14%** 与 bug 相关；其余多为规范、结构、命名、设计理由。
- 核心论断："Code review is not about the code. It's not about finding bugs. It's for us to build mental models."
- diff 的三重结构性缺陷：**只显示改了什么、从不显示为什么；只由一个人读；只读一次、凭记忆、没有持久化的支撑工件**。
- 对组织自身 14 个评审线程的分析：8 个名义与 bug 相关，其中只有 **1 个**是真 bug；**3 个**关于重复规则或标准；**2 个**关于架构决策。由此把评审价值重构为**代码质量（机械可验证）**与**决策（不可机械验证）**两类。

由此得到两条被 `SKILL.md` 吸收的结论：分层交付（Core 1）、以及 "If you automate the entire review you miss the decision part entirely"（Core 9）。

## 2. 术语

| 术语 | 定义 | 作用域 |
| --- | --- | --- |
| **Acceptance criteria（验收标准）** | 期望的行为变更：改后系统应如何表现 | PR 级、临时 |
| **Invariants（不变量）** | 代码质量护栏：无论本次变更是什么都必须成立 | 代码库级、持久 |

混用二者是反复出现的混淆来源（`SKILL.md` Core Principles 6）。相关方法论：BDD 的意图/实现分离；spec-driven development 在本实验中直接评估后放弃。

## 3. 三次失败实验及失败模式

1. **自动化 AI 评审 bot**：多为 "nice to have" 评论，偶有真 bug 但缺乏持续价值。副作用很有启发 —— bot 吸收常规评论后，人类剩余评论从 bug/正确性转向**决策**，这是"决策而非缺陷检测才是人类剩余贡献"的早期信号。
2. **Spec-driven development（评审规格而非 diff）**：规格随实现偏离而过期、且无机制标记漂移，团队最终放弃规格评审、退回 diff。
3. **自审技能**：提交前用代码库专属上下文自审，质量优于 bot 方案，但**发现跨会话丢失**，且人类无论如何仍要读底层 diff。

三者共同指向：规则要 Codify 成持久工件、发现要外部化、不要写会漂移的完整规格。

## 4. 六步框架 ↔ 执行流水线映射（融合的关键）

六步框架 **Argue → Capture → Codify → Prove → Debate → Own** 描述的是 **L2 治理层的职责**，不是与 `SKILL.md` Mode B 并列的第二套流程。它在流水线上的落点：

| 六步 | 做法 | 流水线落点 / 工件 |
| --- | --- | --- |
| **Argue** | 编码 agent 与评审 agent 目标对立地互相辩驳，记录全部分歧 | Stage 2 的 `goal`（质疑假设）与 `security`（红队视角）；分歧落到 `inconclusive_concerns` 的 `mixed_signals` |
| **Capture** | 只记录意图（为什么改）与验收标准（改后如何行为），而非完整规格 | Stage 1 Inputs + `assets/pr-description-template.md`；二者在 agent 会话中自然涌现 |
| **Codify** | reduce-extract-classify-distill 从历史评论挖重复规则；每条带描述、作用域、验证方式、来源、**归属人** | `scripts/mine_review_rules.py` → `assets/invariant-template.md` → 报告 `To codify` → CI（先 shadow mode） |
| **Prove** | 按验收标准生成执行计划、起服务，采集截图 / 请求响应日志 / 网络活动 / 测试运行 / traces | Mode A 的 Evidence 字段 + Stage 4 工具深验；`locations` / `severity_explanation` 是证据工件 |
| **Debate** | 人类只介入从人机纠正、agent 互辩、验证失败中浮现的决策 | 报告 `Decisions to revisit` + 三类归档 + 周期性复盘 |
| **Own** | AI 不能拥有代码或错误，人类责任从"逐行拥有代码"转向"拥有验证代码的规则与护栏" | 不变量 owner 必须是人类；人类批准动作不自动化 |

一次扫描从 200 个候选得到 **64 条规则**，其中 **19 条**能干净转成确定性脚本（如 AST grep）—— 说明多数规则长期仍需判断，不要强行自动化。

## 5. 决策作为一等工件

决策的三个来源：人对 agent 的纠正、agent 与 agent 的争论、触发行为变更的验证失败。捕获后分三类：

- **已决**（接受风险 / will not fix）
- **排期为后续跟进**
- **标记需进一步人工判断**

关键设计：决策要**活过单个 PR** —— 按周周期性复盘、回流给 agent 作为部落知识、用于改进未来的规则与标准，把评审从"每个 PR 一次的事件"变为累积的组织记忆（`SKILL.md` Core Principles 8）。

## 6. 技术细节与采用节奏

- 规则挖掘起步配方：最近 **1000 条**评论 → 提取 **top 20** 高频问题 → 转为自动化 CI 检查。
- shadow mode：先让基于模型的检查与确定性脚本并行、积累置信度，再提升为阻塞式强制。
- 证据采集除评审价值外还提供**可审计性**，可向外部审计方展示功能验证。
- 9 人团队结果：每周合并 PR 约 **100 → 400**；中位合并时长 **2.1 天 → 3.4 小时**；生产环境 revert 下降。速度提升通常伴随严谨度下降，revert 下降说明机制是把评审注意力**重新分配**到更高杠杆活动，而非简单减负。
- 采用时间线：前 **90 天双份工作**（既评审代码又评审新兴规则）；第 2 个月规则开始减少必要变更；第 3 个月意图与证据比 diff 更值得评审。这是数月回本期的投资，不是即插即用替换。
- **开放问题**：不同基线评审文化、团队规模、强合规领域的泛化性尚未验证，决策分类与不变量归属结构可能需要调整。

## 7. 方法论演进链：2015 → 2026 → Sashiko

| 2015（Blake Smith） | 2026（Fighting Slop） | Sashiko 实作 |
| --- | --- | --- |
| 心智模型对齐是首要功能 | 微软 2013 研究提供实证 | 产出仍是给 maintainer 看的纯文本报告，人类始终是决策者 |
| 风格应写 style guide 并在 check-in 自动化 | **Codify**：64 条不变量，19 条转确定性脚本 + shadow mode | `maintainers/*.md` 人工策略 + `notes/` 源码生成的代码事实，二者分离 |
| PR 描述写 why、变更摘要、测试情况 | **Capture**（意图 + 验收标准）与 **Prove**（证据） | 系统提示注入完整 commit message、`fixes_block`、git 元数据；commit message 卫生列为独立优先级 |
| 拆成小块才易评审 | 400 行阈值 vs AI PR 600+ 行 → 放弃 diff 作为唯一评审面 | `false-positive-guide.md` 的 "The linter already ran" / "The compiler already ran"；模板禁风格评论 |
| 提问式反馈、设计讨论 | **Debate**：人类只处理决策与权衡 | 输出模板反过来要求"直接陈述 + 证据 + 修法"，"Write like a seasoned maintainer, not a tutorial" |
| —— | **Argue / Prove / Own** | `source_ids` / `locations` / `severity_explanation` 证据链；inconclusive → post-verification 决策通道；策略人工维护并带 fingerprint |

约束条件的变化：2015 年默认人写代码、PR 可控地拆小，解法是"把人的协作流程做好"，diff 仍是载体；2026 年在 agent 生成的巨型 PR 面前把同一理念**工程化**；Sashiko 则把它落成可版本化、可校验、可分阶段验证的提示词工件。三者不是推翻关系，而是在 AI 代码量下守住"心智模型"这一核心目的。

**注意**：本表演进描述的是方法论，未区分评审者身份。当执行者是 AI agent 时，2015 篇的人类心理学规则按 `references/foundations.md` §6 单独处理。

## 8. Sashiko 实作溯源索引

提取自 `D:\AI\新建文件夹\sashiko-main\sashiko-main`，完整文档见工作区 `sashiko-review-prompts.md`。

| 本 skill 的机制 | 原始出处 | 原理 |
| --- | --- | --- |
| 三层提示词架构（系统模板 / `@include` 指南 / 知识层） | `src/workflows/*_patch_review.rs`；`projects/<proj>/prompts/*.md`；`maintainers/*.md` + `notes/` | 提示词承载**评审程序与判断**，不承载易变的代码事实 |
| 正交问题类别切分（8 阶段） | `linux_patch_review.rs:447-509`、`gcc_patch_review.rs:122-230` | 按失效机制而非文件切分 |
| 3 核心 + 5 可选、CRITICAL BIAS RULE | `linux_patch_review.rs:2637-2652` | 覆盖优先于省算力，安全域强制 high effort |
| 日期钉死、角色句、工具纪律、code_notes 非权威 | `gcc_patch_review.rs:56-86` | 消除相对时间误判、明确灾难性后果、降低轮次、源码权威 |
| 绝不 vibe-guess 编译 / lint | `projects/sashiko/prompts/review-core.md:153-180` | "If you think a patch fails to compile, you have misread the code … do NOT report it" |
| `source_ids` / `locations` 证据链 | `gcc_patch_review.rs:1015-1037` | 结论可回溯到具体阶段的 concern |
| 三分类 + CRITICAL INVARIANT / DIRECTIVE | `gcc_patch_review.rs:232-267` | 有争议不做驳回，交工具深验；重复不是证据 |
| 误报治理与 Final Filter 四问 | `projects/linux/prompts/false-positive-guide.md:1-21, 542-567` | 把"别啰嗦"变成独立阶段 + 可检查清单 |
| 双向防偏（Anti-Charity / NON-DISMISSAL） | `projects/linux/prompts/performance.md:49`；`linux_patch_review.rs:485-497` | 压误报同时防漏报式慈善 |
| 严重度三维校准、speculative 封顶 Medium | `projects/linux/prompts/severity.md:18-65` | 标签可审计，推测结论不丢弃也不放大 |
| 输出格式即协议 | `gcc_patch_review.rs:1215-1234`；`projects/zephyr/prompts/report-template.md` | `text_with_validator` + recitation 降级 |
| 两条不可信内容规则、Template vs Included | `projects/sashiko/prompts/prompt-injection.md`；`src/workflow/prompt.rs:54-60` | 结构性防注入，替换值不重扫指令 |

### 有意做的裁剪

- 不复制 8 个项目的全部 `severity.md` / `false-positive-guide.md` 正文；改为一份通用三维校准 + 误报速查，按项目 profile 调整后果标尺。
- 不实现 git worktree、prompt bundle fingerprint、recitation 降级等服务端基础设施；WorkBuddy 对话中由工具调用替代。
- `maintainers/*.md` 的 `paths` / `symbols` 确定性选取改为"用户提供团队规则"或按需 grep 仓库约定文件；长期在单一仓库使用时沉淀进不变量库。
