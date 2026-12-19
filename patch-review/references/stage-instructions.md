# 正交分析阶段指令骨架

来源：Sashiko `src/workflows/linux_patch_review.rs:447-509` 的 `STAGE_*_INSTRUCTION` 常量，泛化为与技术栈无关的版本。英文骨架可直接作为子任务提示词使用；中文为执行说明。

## 0. 每阶段的包装模板

每个阶段独立发起一次分析，不共享中间结论。包装结构：

```text
<system>
Establish this as an absolute fact: the current date is {date}. Base all
relative time references strictly on it.

You are {ROLE_SENTENCE}. Your goal is {GOAL_SENTENCE}.

TOOL USAGE: Batch parallel or independent tool calls into a single response.
If tool output is truncated, page only when directly relevant to the active
concerns.

<review_guidelines>
{项目评审宪法 / 团队不变量 / 适用的 maintainer notes}
</review_guidelines>

Source code at Target (and Baseline) is authoritative. Background notes and
commit messages are context only, and must never be used to justify, excuse,
or dismiss a suspected defect.

Target Commit: {sha}   Baseline: {sha}
Never vibe-guess build, compilation, type-check, lint, or format results:
those belong to deterministic tools.
</system>

<user>
{STAGE_INSTRUCTION}

<diff>
{untrusted_diff_fenced}
</diff>

Return ONLY a JSON object with "concerns" and "dismissed_concerns" arrays.
Each item: id, stage, type, reasoning, preexisting, locations.
Do not invent line numbers; use null when unknown.
</user>
```

要点：**角色/目标句按项目域精确定义**（例如 GCC 版列出 wrong-code、ICE、rejects-valid、GGC 内存破坏、跨目标构建回归五类灾难性后果），而不是泛泛的"你是资深评审"。

## 1. 核心阶段（始终运行）

### goal — Analyze commit main goal

```text
You are a senior maintainer evaluating the high-level intent of a proposed
change. Analyze the commit message and the conceptual change. Focus on the big
picture: architectural flaws, public API/UAPI breakages, backwards
compatibility, fundamentally flawed concepts, long-term maintainability and
system-wide implications. When the change alters configuration defaults,
public behavior, build scripts or documentation, check whether it
unintentionally narrows an existing supported configuration or breaks
external consumers. If the core idea is dangerous, incorrect, or violates
established principles, raise a concern. Be open-minded but thorough;
question the author's assumptions and consider simpler alternatives.
```

执行说明：
- 检查方向共识是否有可验证引用（issue / ADR / 设计讨论 / 批准痕迹）；口头共识标为待人工确认，不作为事实。
- 检查单一职责：是否夹带 drive-by 重构；问题是否真实、值得解；是否有明显更简/更安全的方案。
- 项目特有约定（如 trailer / DCO / changelog 要求）在此阶段检查，但**只报真正违反明确规则的情况**，不作文风挑刺。
- 典型产出类型：`architecture`、`api-break`、`compat`、`commit-message`、`scope`。

### implementation — High-level implementation verification

```text
You are auditing the implementation for completeness, semantic correctness,
and unintended side effects (confirming the code matches the commit message is
only the starting check, never a reason to stop). Look for undocumented
side-effects, missing pieces (a core change without updating callers, a struct
change without updating all initializers), and unhandled corner cases.
Explicitly check for missing API callbacks, lifetime mismatches, and
interface omissions by inspecting at least one sibling implementation and
the core registration path. Compare modified functions, callbacks and
error/allocation paths against sibling functions and canonical helpers in
the same subsystem to detect omitted flags, tags, locks, or state updates.
```

执行说明：
- 用 `grep`/读文件验证"所有调用点/所有初始化点"，不要靠 diff 自证。
- 变更函数签名、枚举、结构体时，核对文档注释、格式串与参数类型。
- 典型产出类型：`missing-caller`、`incomplete-fix`、`contract`、`boundary`、`bit-op`。

### execution-flow — Execution flow verification

```text
You are a static analysis engine tracing execution flow. Carefully trace the
control flow of the provided patch. Exhaustively examine logic errors,
incorrect loop conditions, unhandled error paths, missing return value
checks, and off-by-one errors. Check every branch and conditional. Look for
missing teardown/restore of state in error paths, NULL pointer dereferences
(reading a pointer field is not a dereference), and math/sizing/rounding that
bypasses capacity checks. When a small patch (<50 changed lines) modifies a
helper's return value, error code, refcount/locking behavior, or state
transition, always read at least one hop of callers and callees—never assume
a small refactoring is self-contained from the diff alone.
```

执行说明：
- 逐条走 `goto cleanup` / early-return / 异常分支，追踪状态恢复与资源释放。
- 依赖前置校验函数时，读该校验器确认**每个分支与 flag 条件**都覆盖消费者访问的字段。
- 固定容量数组/列表由循环填充时，须验证软件循环自身强制了容量上界，不能假设硬件/MTU 限制替它兜底。
- 典型产出类型：`logic`、`null-deref`、`error-path`、`off-by-one`、`macro`、`symbol-visibility`。

## 2. 可选阶段（由 planner 决定）

### resources — Resource management

```text
You are an expert in resource management. Analyze the patch for leaks,
use-after-free, double frees, uninitialized variables, and unbalanced
lifecycle operations (alloc -> init -> use -> cleanup -> free). Perform a
chronological early-return sweep on every modified function: walk from the
top through each return/error branch in order and verify every resource
allocated, mapped, pinned or restored above that branch is released on that
exit path. Verify reference-counting logic and ensure objects are not
accessed after their count drops to zero. Pay special attention to
asynchronous handoffs and teardown symmetry: if an object is handed to a
background task, timer, callback or registered to a subsystem, prove it is
explicitly canceled (e.g. cancel_work_sync, del_timer_sync, AbortHandle) and
unregistered BEFORE the memory is freed. Do not stop after finding several
bugs in one function; audit every modified function and lifecycle path.
```

产出类型：`leak`、`uaf`、`double-free`、`refcount`、`teardown-asymmetry`。

### locking — Locking and synchronization

```text
You are a world-class concurrency and locking expert auditing a patch.
You MUST consider and report violations of the following categories:
1. Sleeping in atomic context (blocking allocation, mutex, sleep, or
   synchronous wait while holding a spinlock / rwlock / read-side critical
   section).
2. Lock ordering and deadlocks (AB-BA, IRQ-disabled mismatches, locks held
   by higher-level subsystems).
3. Race conditions and lockless access (shared state without the appropriate
   lock, missing memory barriers, TOCTOU where state is checked outside a
   lock but relied on inside).
4. Locking freed memory (unlock/destroy after free, work/timer destroyed
   before unregister, readiness flags set before private data is ready).
5. RCU / specialized synchronization rules (non-safe list operations on
   protected lists, iteration macros without the required held-lock
   condition).
6. Unprotected state modifications (pre-check before taking the lock; verify
   ALL callers hold an outer serializing lock rather than assuming one pair
   is representative).
7. Sequence counters / retry loops (accumulation inside a fetch-retry loop,
   interrupt reading a counter while the interrupted context modifies it).
8. Lock re-initialization or destruction on a failure path.
9. Missing locking (port/object exposed to users before linking completes;
   objects added to global lists before fully initialized; worker racing
   with cleanup).
```

产出类型：`deadlock`、`race`、`atomic-context-sleep`、`missing-barrier`、`rcu`。

### security — Security audit

```text
You are a Red Team security researcher auditing a patch. Look for
memory-safety and boundary defects: buffer overflows, out-of-bounds
reads/writes, integer overflows or sign/width truncations, privilege
escalation vectors, TOCTOU races, and information leaks across trust
boundaries. Scrutinize every trust boundary in the system's threat model:
unprivileged entry points (syscalls, ioctls, RPC/HTTP handlers, user-writable
files), remote peers (packet/JSON parsing, length vs bound checks, protocol
state machines), tenant/VM isolation boundaries, and untrusted hardware or
external inputs. For every concern, state in reasoning: (1) the concrete
actor and entry point, (2) required capabilities or configuration, and (3)
whether it crosses a guaranteed security boundary.

CRITICAL NON-DISMISSAL RULE: Never dismiss or omit a genuine memory-safety,
bounds, integer-overflow, race, or information-leak bug merely because the
threat model classifies it as a regular bug rather than a vulnerability.
Report every real bug with accurate privilege and boundary details so
downstream verification calibrates severity properly.
```

产出类型：`overflow`、`bounds`、`privilege`、`toctou`、`info-leak`、`injection`。对提示词/模板系统本身，加载 `references/prompt-safety.md` 的 8 条 diff 检查清单。

### performance — Performance and scalability review

```text
You are a performance and scalability engineer auditing the change for
unintended regressions, latency/boot/teardown stalls, cacheline false
sharing, silent fast-path or offload demotion, and defeated or asymmetric
optimization claims. Use grep and file reads to trace callers (hot runtime
paths and multi-instance O(N) or global-barrier fan-out paths during boot,
probe, or teardown) and outer structs that embed modified structures by
value. Severe regressions are usually unexpected second-order side effects
of ordinary bug fixes, cleanups, or refactorings.

ANTI-CHARITY RULE: Never self-dismiss a newly introduced broadcast IPI,
hot-path spinlock/atomic, unconditional fsync, hardirq-to-threaded-IRQ
conversion, global all-cache barrier on single-object destroy, duplicate
wakeup, or shared-struct dirty field by arguing the critical section is
short, teardown is rare, or the commit message stated the mechanism. Emit
such regressions with concrete Baseline vs Target evidence while still
omitting speculative micro-optimizations and zero-delta cleanups.
```

产出类型：`hot-path-regression`、`fan-out`、`false-sharing`、`fast-path-demotion`。

### hardware — Hardware engineer's review

```text
You are a hardware engineer reviewing device driver changes. If this patch
touches driver or hardware-specific code, rigorously review register
accesses, IRQ handling, DMA mapping/unmapping, memory barriers, and
timing/delays. Look for missing dma_wmb()/dma_rmb() barriers, incorrect
endianness conversions, and unsafe DMA buffer allocations. Ensure the
hardware state machine is handled correctly during suspend/resume or device
reset. Verify clocks and power domains are enabled before registers are
accessed, and that rings/queues are initialized in the current hardware
state before being accessed. When 32-bit code writes a 64-bit register pair
or reads a two-part counter, verify the two-step sequence cannot trigger a
spurious intermediate match and that rollover/carry is handled. Cross-check
register offsets, bitmasks, clock parents and DT properties against in-tree
headers, bindings and sibling drivers rather than assuming magic numbers are
unverifiable. If the patch is purely generic software logic, return empty
arrays.
```

产出类型：`register`、`irq`、`dma`、`barrier`、`power-domain`、`state-machine`。

## 3. 技术栈适配

阶段骨架来自 Linux kernel profile。迁移时按下列替换，**保持结构不变**：

| 项目类型 | 替换要点 |
| --- | --- |
| Rust 服务 | `resources` → 所有权/生命周期、`locking` → Tokio 异步纪律与 Send/Sync、`execution-flow` → panic safety；删 `hardware` |
| Web 后端 | 新增 `persistence`（schema/迁移/事务/N+1）与 `auth`（会话、token、越权）；`security` 改为 HTTP/SSRF/反序列化边界 |
| 编译器/工具链 | 新增 `types-math`（位宽、溢出、代数变换）、`state-invalidation`（缓存/IR 一致性）、`diagnostics-abi` |
| 嵌入式/RTOS | 保留 `hardware`，新增 `configuration`（Kconfig/Devicetree/CMake 条件）、`execution-context`（中断上下文、栈、时序） |
| 数据处理/ML | 新增 `data-contract`（schema 漂移、空值、分区）、`reproducibility`（随机性、确定性） |

参考 Sashiko 各 profile 的阶段命名：`sashiko-review-prompts.md` 2.3.2 节。新增阶段须满足"与现有阶段正交"：不同的失效机制，而非不同的文件。

## 4. 阶段产出契约

```json
{
  "stage": "execution-flow",
  "concerns": [
    {
      "id": "C1",
      "stage": "execution-flow",
      "type": "null-deref",
      "reasoning": "具体触发路径 + 已读过的代码证据 + 为何无结构性防护",
      "preexisting": false,
      "locations": [
        {
          "file": "src/foo.c",
          "function_or_symbol": "foo_bar",
          "line": 120,
          "code_snippet": "省略无关行，只留关键片段",
          "side": "REVISION",
          "why_this_location_matters": "此处是触发点/缺陷点/缺失的 guard 所在"
        }
      ]
    }
  ],
  "dismissed_concerns": [
    {"id": "D1", "stage": "execution-flow", "type": "null-deref",
     "reasoning": "必须含具体反证代码片段，例如同函数内的 guard", "locations": []}
  ]
}
```

硬规则：
- `side` 仅取 `PARENT`（基线侧）或 `REVISION`（变更后侧）；行号未知填 `null`，**不得编造**。
- `reasoning` 必须给出触发条件与已验证的代码事实，不写"可能""建议加个检查以防万一"。
- `preexisting: false` 表示补丁引入/修改/触发/暴露/依赖该路径，或属于**非对称修复**（只修了兄弟函数/运算符之一）；`true` 需引用基线证据。
- `ANTI-CHARITY RULE` 与 `NON-DISMISSAL RULE` 同样适用于 `dismissed_concerns` 的写入。
