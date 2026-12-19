# 不变量（Invariant）条目模板

用于 Mode C 的 Codify 阶段。每条不变量必须带归属人 —— "without an owner, rules go stale"。
区别于验收标准：验收标准描述本次 PR 的行为变更（PR 级、临时）；不变量是代码库级、持久的质量护栏。

---

id: INV-<编号>
rule: <一句话规则描述：必须成立的属性>
scope: <作用范围：路径/模块/语言/全局>
verification:
  method: <deterministic | model-based | human-judgment>
  command: <脚本或检查命令；model-based 填提示词/检查器标识>
  shadow_mode: true | false        # 新规则先与既有流程并行验证，再提升为阻塞式 CI
provenance:
  source: <来源评审评论/PR 链接、编号>
  mined_from: <历史评论语料范围，如"最近 1000 条评论">
  occurrences: <该问题在语料中重复出现的次数>
owner: <团队或个人；不得留空>
status: candidate | shadow | enforced | retired
created: <YYYY-MM-DD>
last_reviewed: <YYYY-MM-DD>
notes: <例外情况、已知局限、为何无法确定性表达（若为 human-judgment）>

---

## 生命周期

1. **candidate** — 由历史评论挖掘产生（reduce-extract-classify-distill）。
2. **shadow** — 与既有流程并行运行，不阻塞合并；积累置信度。
3. **enforced** — 转为阻塞式 CI 检查（如 AST grep 等确定性脚本）。
4. **retired** — 规则过时或不再适用时由 owner 显式退役。

预期只有约三成规则能干净地转成确定性检查（实验中 64 条里 19 条成功）；其余应明确标记为 human-judgment，并保留在周期性决策复盘中，不要强行自动化。

**所有权**：owner 必须是人类。agent 可维护条目、采集证据、提出候选规则，但不能拥有规则、护栏或代码，也不承担错误（Own）。规则库是外部化的组织记忆，不得依赖任何主体跨会话记住。
