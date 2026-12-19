# 去重、验证分类与严重度校准

来源：Sashiko `src/workflows/gcc_patch_review.rs:232-267`（`STAGE_VERIFICATION_INSTRUCTION`）、`:1015-1037`（阶段 user prompt）、`projects/linux/prompts/false-positive-guide.md`、`projects/*/prompts/severity.md`。

本文件是 `SKILL.md` Mode B / Stage 3 的**执行细节**：全局原则（证据等级、直接陈述、不可判断确定性事务、双层交付）以 `SKILL.md` Core Principles 为唯一定义，此处只给出算法、准入条件与清单，不重复原则全文。

## 1. 核心原则（改变偏置）

> It is critical this prompt is fully processed in a careful, systematic way.
> It is used during the false positive section of the review, where avoiding
> false positives is of utmost importance. Shift all bias away from efficient
> processing.
>
> **Core Principle: If you cannot prove an issue exists with concrete evidence
> in at least one execution path, do not report it.**
>
> Corollary: for deadlocks, infinite waits, crashes, and data corruption,
> "concrete evidence" means proving the code path is **structurally possible**,
> not proving it will definitely execute on every run. Do not dismiss such
> bugs as "unlikely in practice."

双向防偏：既压误报，也防漏报式慈善。`Missed bugs also waste everyone's time`；`Anti-Charity Rule: NEVER self-dismiss real mechanisms into dismissed_concerns`。

## 2. Step 1 — Deduplication and Boundary Preservation

- 只合并**同一根因 + 同一函数/机制**的项；不同函数、不同失效机制不得合并（哪怕描述相似）。
- 合并时保留最具体的细节：精确名称、路径、触发输入、目标配置/flags、后果。
- `Do not invent line numbers; use null when unknown`。
- `preexisting` 判定：补丁引入/修改/触发/暴露/依赖该路径，或属于 **incomplete symmetric fix**（只修了兄弟函数/运算符之一），一律 `false`；已存在于基线且补丁前即可触发，才 `true`。若主要缺陷位置在 diff 之外，须先查基线再定 `false`。

## 3. Step 2 — 三分类

| 类别 | 输出数组 | 准入条件 |
| --- | --- | --- |
| 1a Well-Justified Concerns | `findings` | 目标 diff / 预取上下文 / locations 内有自足代码证据；无竞争性 dismissal；无对未见代码的未验证假设；无"系列后续补丁会解决"的可能 |
| 1b Well-Justified Dismissals | `dismissed_concerns` | 有**具体反证代码片段**（同函数内的 guard、类型/模式检查），且不属于下列 Disqualifiers |
| 2 Inconclusive | `inconclusive_concerns` | 其余全部，交给 post-verification 用工具深验 |

Disqualifiers（不构成 1b 的说辞）：single-caller / happy-path-only 证明、downstream-recovery 说辞、duplicate-call、asymmetry、stale-state 辩解、"提交说明里写了"、"调用方应该会处理"、"临界区很短"、"teardown 很少发生"。

**CRITICAL INVARIANT**: `Never place any item that was raised as a concern into dismissed_concerns in this stage.` 有争议一律走 `inconclusive_concerns`。

**CRITICAL REVIEW DIRECTIVE**: 驳回必须基于代码中的具体证据；同时**审查每一条孤立的 dismissed_concern**，若它用未验证假设驳回了看似合理的问题，以 `"signal_reason": "speculative_dismissal"` 提升为 `inconclusive_concerns`。

**Repetition is NOT justification**: 多个阶段反复提到同一问题不构成 1a/1b，必须有具体代码证明。

2 类细分信号：`mixed_signals`（concern 与 dismissal 冲突）、`speculative_dismissal`、`speculative_concern`、`series_interaction`（补丁系列内其他版本/历史反馈 `PC*`/`PD*` 交互）。

## 4. 血缘与定位协议

```text
LINEAGE REQUIREMENT ('source_ids'): Every output object MUST include a
non-empty "source_ids" array, and every input "C*" and "D*" ID MUST appear in
at least one output item's "source_ids".
```

- 每个输出项：`id`、`source_ids`、`type`、`reasoning`、`severity`（findings）、`severity_explanation`（findings）、`speculative`（可选）、`preexisting`、`locations`、`signal_reason`（inconclusive）。
- `locations`：`file`、`function_or_symbol`、`line`、`code_snippet`、`side`=`PARENT`/`REVISION`、`why_this_location_matters`。
- `source_ids` + `locations` + `severity_explanation` 构成可追溯证据链：任何结论都能回到某个分析阶段的具体 concern。

## 5. Final Filter 四问

```text
Before adding to report, think about the regression and ask:
1. Do I have proof, not just suspicion? [ yes / no ]
   - Code snippets showing all components required to trigger the bug count
     as proof ONLY if the conditions are also proven possible.
   - Existing WARN_ON()/BUG_ON()/assertions don't count as proof.
   - For deadlocks/hangs: showing a wait has no timeout and no alternative
     wake condition IS proof.
2. Would an expert see this as a real issue? [ yes / no ]
3. Is this worth the maintainer's time? [ yes / no ]
4. Am I suggesting defensive programming, or reporting a concrete bug?
   - "add a NULL check here for safety" -> discard
   - "this wait_event has no timeout and no fallback wake" -> report
If you didn't answer yes to all 4 questions, investigate further or discard.
```

## 6. 15 类常见误报模式（速查）

防御性编程请求 · API 误用假设 · 不可验证假设 · 注释式豁免 · 锁误报 · UAF 混淆 · 资源泄漏误解 · 顺序变更 · 竞态 · 性能权衡 · 主观评审模式 · 未初始化变量 · 隐式守卫 · 补丁系列交互 · 子系统指南幻觉检查。

补充的高频类别（Sashiko 自审版）：**The linter already ran** / **The compiler already ran — never vibe-guess build bugs** / `unwrap` 与 `expect` 不自动等于 bug / **Symmetrical Proof Bar**（不许假设调用方没处理）/ 提示词与指令文本本身 / 平台明确列为 non-goal 的兼容性问题。

`Before you report` 五问（自审版）：哪个文件哪个函数？什么具体输入/序列触发？可观察后果是什么？读了什么代码排除"其实安全"的明显理由？多补丁系列里在最终提交是否仍存在？答不上就标 `speculative`、封顶 `Medium` 并说明哪一问答不上。

## 7. 严重度：三维校准后再打标

`severity_explanation` **开头**必须写清三维，使标签可审计：

1. **Consequence and blast radius** —— 静默持久数据损坏、任意内存破坏、整机 panic/死锁、子系统特性失效、错误路径上有界泄漏、wrong errno、测试工具内失败……
2. **Actor, privilege, and trust boundary** —— 谁触发、需要什么能力/配置、是否跨过威胁模型保证的边界。区分 "Security boundary crossed"（非特权本地用户、远程对端、不可信租户/VM guest、敌意外设）与 "Outside the vulnerability boundary"（需 root / `CAP_SYS_ADMIN`、仅 debugfs/staging/experimental 配置、挂载伪造镜像、物理改造设备）：**Never escalate these to Critical on security grounds, and never drop them**。
3. **Likelihood, trigger preconditions, and confidence** —— 具体路径与前置条件叠加（如 `CAP_SYS_ADMIN` + debugfs + 窄竞态窗口）时降为 `Medium`/`Low`。**Speculative findings are still reported, never silently dropped**；标记 speculative 并封顶 `Medium`（或 `Low`）。

四级：`Critical` 灾难性生产故障与真正的安全漏洞；`High` 高置信、破坏真实工作负载/常规管理；`Medium` 影响可控或触发条件冷、speculative 上限；`Low` 非生产次要问题、极小概率边界、debug-only 路径、强制约定要求。

**不要继承探索阶段给出的最坏情况严重度**：`do NOT inherit an exploratory stage's worst-case severity claim unchecked`。

## 8. 特殊情形

- `Fixes:` / `Signed-off-by:` 类 trailer：只有在明确规则与确定性上下文证明格式/身份错误时报告；不与功能缺陷合并。
- commit message 文风：只报事实矛盾、隐瞒功能/ABI 变更、违反明确规则；"可以解释更多"属主观偏好，丢弃。
- 测试代码、host build 工具、断言与警告、revert、stable backport、子系统明确排除的目录：按项目 profile 处理，通常降权或不报。
- `preexisting: true` 的 finding：报告时在描述开头标 `(pre-existing)`，不占用补丁作者的修复责任。

## 9. 收尾准则

> Prefer one proven finding to three speculative ones. Every false positive
> spends the author's trust.

同时记住 `Reports without a clear proof waste everyone's time` 与 `Missed bugs also waste everyone's time` 是并列约束：proof 的含义是"证明代码路径存在且无结构性防护"，不是"证明每次执行都必然触发"。
