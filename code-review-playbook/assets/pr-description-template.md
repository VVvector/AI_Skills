# PR 描述模板

复制下方骨架填写。语言跟随仓库或团队要求；中文团队改用中文。
要求：描述性标题 + issue 编号、问题位置与严重程度、为什么改、验收标准、高层变更摘要、测试与证据、共识引用 ID。
理由见 `SKILL.md` Core Principles 3、4：这些字段是 Capture（意图 / 验收标准）与 Prove（证据）的机器可消费输入，也是 L2 更新认知的材料；结构化程度决定后续可校验性，而非"减轻评审者脑力负担"。

---

Title: <具体行为/结果> [#<issue-id>]

Description:

## Why
<问题出在哪里，为什么需要这个变更；与谁确认过方向；严重程度与是否需要 hotfix。
 对应 Capture：意图（为什么改）。>

## Acceptance criteria
<改后系统应如何表现，可验证的行为条目。注意：这是 PR 级、临时的，不要写成代码库级的风格规则。>
- [ ] <行为 1>
- [ ] <行为 2>

## Changes
<高层结构性改动摘要，在看代码前给评审者一张心智地图，不逐文件复述 diff。>
- <改动 1>
- <改动 2>
- <改动 3>

## Evidence
<测试计划与结果：测试套件、新增用例、手工验证、截图/请求响应日志/traces 的位置。>
- Test suite: <结果>
- Manual verification: <结果>
- Artifacts: <链接或路径>

## Consensus references
<设计共识的可验证引用：issue / ADR / 决策记录 ID。
 不要只写"我和 X 聊过、我们一致认为…"这类口头共识；无引用时标注"待人工确认"，
 因为 agent 评审者无法验证其真实性，也不会把它当作可推理的事实。>

## Decisions / Follow-ups
<本次接受的权衡、明确不修的风险、排期跟进项；供周期性复盘回流。>

---

提交前四问自查见 `references/foundations.md` §2；变更规模阈值与分工切换规则见 `SKILL.md` Core Principles 10；口径共识的证据等级见 Core Principles 4。
