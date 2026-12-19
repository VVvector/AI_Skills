# AI_Skills

存放面向 Trae IDE（及兼容 Agent 框架）的可复用 AI Skills。每个 Skill 由一个 `SKILL.md` 声明能力与调用规范，附带可直接执行的脚本资源，Agent 可按需自动调用。

## Skill 列表

| Skill | 简介 |
|-------|------|
| [git-toolbox](./git-toolbox/SKILL.md) | 封装 git-toolbox 脚本工具集，提供 Git 仓库查询、差异对比、文件搜索、blame 追溯等能力。当用户需要查看 commit、diff、grep、文件列表或追溯代码修改时调用。 |
| [ast-context-prefetch](./ast-context-prefetch/SKILL.md) | 基于 AST/tree-sitter 的动态 context 预取，用于 LLM 代码审查（diff → AST 符号提取 → git grep → 评分渲染）。在构建 patch 审查的 prefetch_context 或移植预取流水线时调用。 |
| [code-review-playbook](./code-review-playbook/SKILL.md) | **推荐入口**。代码评审统一工作法：双层主体（agent 执行 / 人类决策）+ 单条流水线，覆盖 PR 准备、具体 diff/commit/PR 的多阶段深度审查、误报治理与严重度校准、以及 intent-first 团队体系建设；附带规模检查、阶段规划、findings 校验、评论规则挖掘四个脚本。由原 `code-review` 与 `patch-review` 融合而成。 |
| [code-review](./code-review/SKILL.md) | **legacy / 存档**：融合前的团队流程向 skill，以共享心智模型为核心，覆盖 PR 准备、评审反馈与 intent-first 体系建设。保留供回退与方法论溯源。 |
| [patch-review](./patch-review/SKILL.md) | **legacy / 存档**：融合前的单 diff 深度审查 skill（planning → 正交分析 → verification → post-verification → report），含误报治理、证据链与严重度校准。保留供回退与提示词工程溯源。 |

> 三个评审类 Skill 同时存在时，日常使用选 `code-review-playbook`；后两者作为历史版本保留，需要单独验证旧流程或对比方法论时显式点名调用。

## 使用方式

### 在 Trae IDE 中启用

将目标 Skill 目录复制（或软链）到项目的 `.trae/skills/` 下：

```
<your-project>/.trae/skills/<skill-name>/SKILL.md
```

例如启用 git-toolbox：

```powershell
Copy-Item -Recurse "d:\AI\AI_Skills\git-toolbox" "<your-project>\.trae\skills\git-toolbox"
```

Agent 在对话中会根据 `SKILL.md` 的 `description` 自动判断是否调用。

## 约定

- 每个 Skill 独立成目录，`SKILL.md` 为唯一声明入口。
- Skill 仅提供只读/工具能力，避免破坏性副作用。
- 脚本资源统一放在 Skill 目录下的 `scripts/` 子目录；按需加载的参考文档放 `references/`，输出模板与协议文件放 `assets/`。
- 评审类 Skill 遵循"agent 执行、人类决策"：机械可验证的部分交给脚本，需要判断的权衡显式暴露给人类。
