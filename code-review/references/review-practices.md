# 人工协作评审实践（源自《Code Review Essentials for Software Teams》，Blake Smith, 2015-02-09）

本文件供执行 Mode A / Mode B 时按需加载，提供具体话术、示例与自查清单。

## 1. 价值层级（需求的金字塔）

代码评审的五个作用，按重要性排序：

1. 帮团队成员随系统演进更新自己的心智模型 —— **最关键**。"你不能安全地改动一个你不理解的系统。"
2. 确保变更正确解决了问题。
3. 打开关于设计优劣的讨论。
4. 在进生产前抓住 bug。
5. 保持代码风格与组织一致 —— 位于塔顶，应自动化。

**心智模型示例**：Bob 给账务子系统提 PR，Amy 评审时更新了对该系统的认知、可以就不懂的地方提问，Bob 也在解释设计决策中把知识教出去。一个月后 Amy 要改这块，心智模型已是最新，省下重新读代码拼图的时间，把精力放在更高层的抽象与设计上。

## 2. 提 PR 前的四问自查

- **"这是现在该做的事吗？"** 客户、内部团队与其他方的需求总在竞争；迭代/sprint 规划会议也帮助校准优先级。
- **"团队是否已经认同这个改动是对的？"** 若没有，先用邮件或当面开设计讨论；在人们就设计达成一致后再改，PR 更容易被接受。
- **"怎么把这个变更拆成易于评审、易于理解的小块？"** 小改动更容易思考和理解，好的讨论来自团队能快速理解变更。改动过大，同事眼神发直，可能只得到几条风格挑刺。
- **"我打算怎么测试它、保证正确性？"** 哪怕有 QA 部门，交付可用的高质量软件仍是开发者的责任。易测的软件通常更解耦、分成更小块、更易推理；所有变更都要有测试计划。

提前回答这些问题，可避免写完几天代码却因根本性设计缺陷或团队分歧被拒，或因无人能验证正确性而卡住。拆解 + 可测的收益：降低风险、更易推理、倒逼更好的设计。作者偏好"手术刀式开发"（scalpel driven development），把"砍刀"留给删除大块死代码。

## 3. PR 描述：坏例子与好例子

评审者的大脑处在完全不同的上下文（可能在系统另一部分、甚至完全不同的工作上），因此提交者必须主动提供引导：写清楚改了什么、为什么改、以及光读代码得不到的相关信息。

### 坏例子

```
Title: Fix uninitialized memory bug
Description:

This is the bug Bob and I talked about earlier. I had
trouble with the compiler but managed to make this work. Let me
know what you guys think.
```

问题：标题含糊且引出更多疑问 —— bug 在哪、变更有多紧急、和 Bob 聊的是哪个 bug、编译器上遇到什么麻烦。既没有问题的上下文，也没有变更的说明。若 PR 很长，评审者得先扎进代码做脑力体操才能获得上下文，才有资格思考这个变更如何融入系统的整体设计。

### 好例子

```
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

改进点：
- 描述性标题给出简短上下文，让人愿意点开邮件看下去；评审者立刻知道这是进程崩溃（通常很严重），并有 bug 单号可查细节。
- 描述指出问题发生的位置，并给出严重程度的判断（与 Bob 确认属罕见边界情况，不必发 hotfix）。
- 变更摘要列出高层结构改动，让评审者在看代码前就有一张心智地图 —— **评审者不该对看到的东西感到意外**。
- 说明已执行的测试，让评审者相信变更经过充分思考与验证、可以合并。目标是"让评审者点 merge 变得极其容易"。

## 4. 建设性反馈：话术对照

### 避免

- "This design is broken." —— 为什么坏？怎么改更好？这类断言伤害信心、挫伤自尊。
- "I don't like this change." —— 为什么不喜欢？想要什么？可以不喜欢，但必须讲清思路并给出改进线索。
- "Can you rewrite this to be more clear?" —— 现在哪里有问题？该怎么重写？哪里不清楚？评论本身就是不清楚的，没有给出向前的路径。

### 改为提问式

- "How does this code handle negative integers?" —— 具体，让开发者自己想清楚结果。评审者也许已知这段在负整数下会崩，但让开发者自己领悟更好；这类问题也可能暴露测试缺口或范围定义不清。
- "This section is confusing to me, I don't understand why class A is talking to class B" —— 当描述不足、代码结构不清晰时，推动设计清晰度与更干净的代码。
- "It looks like you broke an interface boundary here. How will that affect the user?" —— 指出发现的问题，同时给对方"你是有意为之"的余地，让他自己推演打破边界的隐含后果，或给出决策理由、或选择修改。

**创意写作类比**：写作小组里说"我不喜欢这个人物"是有害的；改成"第一章里他还温暖有同情心，现在又冷又冰，不像个真人"就变成可澄清、可定位问题的具体反馈。

程序员天生喜欢发现并指出问题，容易把评审当成证明自己聪明的场合。不要这样做：评审是为了让更多眼睛看一遍变更、找出关键问题，同时**鼓励团队成员在修问题的过程中提升能力**。

## 5. 风格问题（Style Points）

括号位置、变量/函数名、缩进、空格应该处理，但不是好评审的核心目的（位于金字塔顶端）。若团队 90% 时间花在挑缩进和命名，就是在浪费时间做本该自动化的事：**写一份 style guide，在 check-in 时强制缩进与空格检查**，把时间留给更高价值的问题。

这不等于否定统一风格 —— 一致、地道的风格是让代码库易读易理解的最简单手段之一。但若评审全部耗在这类简单任务上，要自问是不是在回避"保持团队心智对齐、思考高层设计"这件更难也更重要的工作。

## 6. 适用性边界（当评审者是 AI agent 时）

本文件描述的是**以人类评审者为前提**的实践。执行 `SKILL.md` 的主体是 agent，因此：

- **治理层仍成立**：第 1 节"评审的首要功能是共享心智模型"正是 2026 篇实证支持的核心论断。但"心智模型"指人类的理解，agent 的职责是产出让人类更新认知、可持久化的材料。
- **第 4 节的提问式话术属于人类心理学约束**：仅在任务明确为"替人类起草/润色给同事的评审意见"时适用。agent 直接输出评审结论时，已确定缺陷应直接陈述并附证据，提问只用于需人类判断的决策；否则会造成 2026 篇所记录的 AI bot "nice to have" 评论式失效。
- **第 3 节的理由需更换**："别让队友做多余的脑力活"、"评审者不该感到意外"、"让点 merge 变得极其容易"依赖人类上下文切换成本。结构化描述在 agent 场景下的价值是提供 Capture/Prove 的机器可消费输入。
- **第 3 节好例子中的隐性共识需警惕**："我和 Bob 聊过、一致认为不必 hotfix" 这类口头共识 agent 无法验证，须替换为 issue / ADR / 决策记录 ID，否则标记待人工确认。
- **第 2 节的"拆成小块"与第 5 节的风格自动化**：前者在 600+ 行 agent PR 下降级为按验收标准分批验证；后者加强为"agent 根本不产出风格类评论，全部进 CI"。

完整逐条对照与改写依据见 `references/agent-reviewer-adaptation.md`。
