# 人工协作评审实践与 agent 适用性边界

来源：《Code Review Essentials for Software Teams》（Blake Smith, 2015-02-09）。本文件提供 2015 篇的**细节、示例与话术**，以及每条规则在 agent 执行下的适用性判定。全局原则只在 `SKILL.md` 的 Core Principles 定义一次，本文件不另立一套。

## 0. 读法：先确定层次

| 层 | 主体 | 关注 |
| --- | --- | --- |
| L1 执行层 | AI agent 与确定性工具 | 采集证据、分类发现、校验规则、生成结构化材料 |
| L2 治理层 | 人类团队 | 共享心智模型、设计共识、决策与权衡、责任与所有权 |

2015 篇通篇隐含"评审者是人"。其**心智模型论断在 L2 完全成立**（正是 2026 篇的实证核心）；失效的是把人类心理学规则当作 L1 中 agent 的行为规范。"心智模型"始终指人类的理解。

## 1. 价值层级（需求的金字塔）

1. 帮团队成员随系统演进更新自己的心智模型 —— **最关键**："你不能安全地改动一个你不理解的系统。"
2. 确保变更正确解决了问题。
3. 打开关于设计优劣的讨论。
4. 在进生产前抓住 bug。
5. 保持代码风格与组织一致 —— 位于塔顶，应自动化。

**心智模型示例**：Bob 给账务子系统提 PR，Amy 评审时更新了对该系统的认知、可以就不懂的地方提问，Bob 也在解释设计决策中把知识教出去。一个月后 Amy 要改这块，心智模型已是最新，省下重新读代码拼图的时间。

在 agent 场景，本层级按 `SKILL.md` Core Principles 2 作为**分工线**使用：下半层归机器，上半层归人类 Debate。不得当作 agent 的注意力优先级。

## 2. 提 PR 前的四问自查

- **这是现在该做的事吗？** 客户、内部与各方的需要总在竞争；优先级由人类或 roadmap 数据判断。
- **团队是否已认同这个方向？** 若无，先做设计讨论再动手；agent 无法达成共识，只检查 ADR / 设计讨论 / 批准痕迹等**可验证引用**。
- **怎么拆成易评审、易理解的小块？** 作者偏好"手术刀式开发"，把"砍刀"留给删除成块死代码。拆解 + 可测的三重收益：降低风险、更易推理、倒逼更好的设计。在 600+ 行 agent PR 下降级为按逻辑单元分批提交 / 按验收标准分批验证。
- **打算怎么测试它、保证正确性？** 哪怕有 QA，交付可用软件仍是开发者的责任；责任主体在 agent 场景显式为人类（`SKILL.md` Core Principles 9）。此问强化为 Prove：生成执行计划、采集截图 / 日志 / traces。

提前回答可避免写完几天代码却因根本性设计缺陷或团队分歧被拒，或因无人能验证正确性而卡住。

## 3. PR 描述：坏例子与好例子

提交者必须主动提供引导：写清楚改了什么、为什么改、以及光读代码得不到的相关信息。

### 坏例子

```text
Title: Fix uninitialized memory bug
Description:

This is the bug Bob and I talked about earlier. I had
trouble with the compiler but managed to make this work. Let me
know what you guys think.
```

问题：标题含糊且引出更多疑问 —— bug 在哪、有多紧急、和 Bob 聊的是哪个 bug、编译器上遇到什么麻烦。既无背景也无变更说明，评审者得先扎进代码做脑力体操才有资格谈设计。

### 好例子

```text
Title: Fix process crash on startup from uninitialized memory [#54633]
Description:

This bug was causing process crashes on boot due to a memory
initialization error in our statistics Counter class. I talked this
over with Bob, and we both agree the crashes are a rare edge case
that don't warrant a hot-fix release. Here's a summary of the
changes:

  - Moved the underlying int variable into the class initializer
    to prevent ununitialized memory in the Counter.
  - Reworked the Counter interface to simplify caller conditional
    logic and prevent further off-by-one counting problems.
  - Added a unit test that exposes the crash

Testing: I've verified the test suite still passes, and verified
manually that the crash doesn't happen locally.
```

改进点：描述性标题 + issue 编号给出上下文与严重程度；指出问题位置；高层变更摘要在看代码前给一张心智地图（"评审者不该对看到的东西感到意外"）；说明已执行的测试。

**agent 时代的两处改写**（对应 `SKILL.md` Core Principles 3、4）：
- 这些字段的价值不再是"减轻评审者脑力负担 / 让点 merge 极其容易"，而是 Capture（意图 / 验收标准）与 Prove（证据）的机器可消费输入，以及 L2 更新认知的材料。人类批准动作不能被优化掉。
- 好例子里的"我和 Bob 聊过、一致认为不必 hotfix"是**隐性共识**：agent 无法验证，容易当成事实照单全收甚至幻觉放大。须替换为 issue / ADR / 决策记录 ID，否则标记待人工确认。实际模板见 `assets/pr-description-template.md`。

## 4. 建设性反馈：话术对照

**适用条件**：本节属人类心理学约束，**仅在任务明确为"替人类起草 / 润色给同事的评审意见"时启用**（决策树中的 Mode B 变体）。agent 直接输出评审结论时一律用 `SKILL.md` Core Principles 5 的直接陈述式。

### 避免

- "This design is broken." —— 为什么坏？怎么改更好？伤害信心、挫伤自尊。
- "I don't like this change." —— 为什么不喜欢？想要什么？
- "Can you rewrite this to be more clear?" —— 评论本身就不清楚，没有给出向前的路径。

### 改为提问式

- "How does this code handle negative integers?" —— 具体，让开发者自己想清楚结果，也可能暴露测试缺口或范围定义不清。
- "This section is confusing to me, I don't understand why class A is talking to class B" —— 推动设计清晰度。
- "It looks like you broke an interface boundary here. How will that affect the user?" —— 指出问题同时给对方"有意为之"的余地，让他推演后果或给出理由。

**创意写作类比**：说"我不喜欢这个人物"有害；说"第一章他还温暖有同情心，现在又冷又冰，不像个真人"才变成可定位问题的具体反馈。

程序员容易把评审当成证明自己聪明的场合。目标是多一双眼睛发现关键问题，同时让队友在修问题的过程中提升能力。

## 5. 风格问题（Style Points）

括号位置、命名、缩进、空格该管，但位于金字塔顶端。若团队 90% 时间花在挑缩进和变量名，就是在浪费时间做本该自动化的事：**写一份 style guide，在 check-in 时强制检查**。一致、地道的风格确实让代码库更易读；但若全部评审耗在这些简单任务上，要自问是不是在回避"保持团队心智对齐、思考高层设计"这件更难也更重要的工作。

agent 场景更绝对：agent 根本不产出风格类评论，全部进 Codify / CI（`SKILL.md` Core Principles 7）。

## 6. 适用性边界总表

| 2015 规则 | 判定 | agent 场景的改写 |
| --- | --- | --- |
| 提问式反馈、"给对方有意为之的余地" | **失效**（人类心理学） | 已确定缺陷直接给位置 + 事实 + 触发条件 + 期望行为 + 证据；提问只留 L2 决策权衡与 Mode B 变体 |
| "别让队友做多余脑力活"、"不该感到意外"、"让点 merge 极易" | **保留，换理由** | 结构化字段是 Capture / Prove 的机器可消费输入与人类更新认知的材料 |
| "改动太大同事眼神发直，只得到风格挑刺" | **失效**（阅读疲劳观察） | 400 行阈值从认知上限变为**分工切换信号**，见 `SKILL.md` Core Principles 10 |
| "别把评审当证明自己更聪明的场合" | **失效但出现替代风险** | 动机约束消失，改为约束输出量：每条发现必须分类 + 附证据 |
| Bob / Amy 的心智模型延续性 | **需外部化** | 决策库、不变量库、周期性复盘；不得依赖任何主体跨会话记忆 |
| 结构化 PR 描述、四问的"怎么测试" | **保留且价值上升** | Capture / Prove 的输入；后者强化为证据采集 |
| 价值层级金字塔 | **改为分工线** | 下半层归机器，上半层归人类 Debate |
| "团队是否已认同方向" | **换理由** | agent 只检查共识证据与可验证引用 |
| "拆成小块" | **降级** | 按验收标准分批验证 / 按逻辑单元分批提交 |
| 风格写 style guide 并在 check-in 强制 | **加强** | agent 不产出风格评论，全部进 Codify / CI，先 shadow mode 再阻塞 |
| 好例子里的隐性共识 | **反转** | 要求 issue / ADR / 决策记录 ID，否则待人工确认 |
| "交付可用软件是开发者的责任" | **明确主体** | 人类拥有规则与护栏（Own），agent 只产出证据与规则 |
| "让点 merge 极其容易" | **反转** | 人类批准动作不自动化；目标为证据充分到可快速决策 |
| ——（2015 时代无对应） | **新增** | "If you automate the entire review you miss the decision part entirely." |

### 检查清单

把任何 2015 篇规则写进 agent 指令前依次自问：

1. 依赖"评审者会累 / 有情绪 / 需要被尊重 / 需要成长"吗？→ 是则只适用于协助人类撰写评论。
2. 产出可持久化、可机器校验的工件吗？→ 是则保留并更换理由。
3. 默认"有人会记住"吗？→ 是则改为外部化工件。
4. 默认"有人会承担后果"吗？→ 是则明确人类为责任主体。
5. 结论是否已确定？→ 是则直接陈述，不用反问包装。
