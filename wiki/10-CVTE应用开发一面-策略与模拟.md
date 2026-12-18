# 10 · CVTE 应用开发一面：风格、策略与模拟

> 来源：CVTE 应用开发工程师一面 10 题。先看风格，再映射到你的项目，最后是定制模拟题。

## 一、CVTE 应用开发面试风格

- **纯项目深挖，不考八股/算法**：10 题全是 Agent 架构、并行工具调用、失败/超时/顺序、耗时、上下文、AI Coding、架构演进。
- **追问链**：背景 → 实现 → 效果 → 线上退化怎么查 → 为什么这么决策。
- **看重工程判断力**：不是“做过什么功能”，而是“为什么这么拆、失败怎么办、怎么量化、怎么回归”。
- **高频词**：Skills、ReAct、多工具并行、裁决 Agent、上下文、AI Coding、架构演进。
- **诚实度**：没做过就承认，再给设计思路；编造“10 并发/双 Agent”会被追问穿。

## 二、面经里的能力 vs 你的项目（先对齐，别硬装）

| 面经提到的 | 你的速办智库项目 | 结论 |
|---|---|---|
| 单轮 ReAct 多工具并行（最大 10 并发） | `AiAgentOrchestrator` 是 **for 循环串行**执行 tool calls | 没有；可讲“如果要并行我会怎么做” |
| 分类器 + 专家工作流 + 兜底 Agent | 单一 orchestrator + 工具注册表 | 没有 |
| 自主调用 Skills | `AiToolRegistry` 固定注册 18 个工具，无 Skills 动态发现 | 没有；可讲差异 |
| 双 Agent + 裁决 Agent | 没有 | 没有 |
| 工具失败/超时 | `AiToolResult` 有 `ok/code/retryable`；executor 捕获异常；没有自动重试 | 有基础，无并行超时 |
| 上下文管理 | `MAX_CONTEXT_MESSAGES=12`；工具结果 `toModelText(6000)`；session state 存 lastFilters | 有 |
| 预算控制 | `maxSteps`、`maxToolCallsPerTurn`、`maxTurnSeconds`；剩余时间不足跳过 summarize；web_search 每轮一次 | 有 |
| 评测/耗时 | 有 tool call log、usage、traceId；没有专门的 Agent 耗时基准 | 部分有 |

**真实可讲的数字**：
- 18 个工具（`tool/impl`）
- 单轮最多 `maxSteps` 次模型调用、`maxToolCallsPerTurn` 次工具调用、`maxTurnSeconds` 总时限
- 工具结果回灌模型前截断 `6000` 字符
- 上下文最多 12 条历史消息
- turn 锁 TTL = `maxSteps × modelTimeout + 30s`，防止同一会话并发双 turn
- 免费额度用 Redis 原子占位 `reserveChat`，避免并发超发

## 三、10 题怎么答（不编造版）

### Q1 新 Agent 场景哪些模块可复用

> 可复用：Agent 运行时（`AiAgentOrchestrator` 的循环/预算、`AiToolRegistry`、`AiToolExecutor` 的参数校验与日志、`AiToolResult` 信封）、会话（Redis 热状态 + MySQL 归档）、额度、审计、SSE。
> 不用动：模型调用、鉴权、会话存储、审计、额度。
> 微调：工具集、System Prompt、意图/路由、知识库范围、评测集。
> 我们项目换场景主要是换工具和 Prompt，`AiToolRegistry` 启动时校验同名冲突，`AiToolExecutor` 统一参数校验/错误/耗时，不需要改主循环。

### Q2 多工具并行 10 并发

> 我们目前是串行：模型一次返回多个 tool call，循环里逐个执行，主要因为工具共享会话状态、且需要控制总预算。如果要做并行，我会用有界线程池 + 信号量（并发上限 10），每个工具独立超时，结果按 `tool_call_id` 回填；总预算 `maxTurnSeconds` 仍由 orchestrator 控制，超预算取消剩余任务。

### Q3 并行结果的顺序

> 不按完成顺序拼，按模型返回的 tool call 原始顺序拼。用 `Map<toolCallId, Result>` 收结果，全部完成后按原始 calls 顺序构造 tool messages；流式进度可以先到先推，但最终上下文有序。

### Q4 部分失败

> 每个工具返回统一信封 `{ok, code, message, retryable}`。失败项把错误文本回灌给模型，其他结果照常使用；只对 `retryable=true` 且幂等的工具做有限重试；全部失败走兜底回答。工具调用日志落库，便于复盘。

### Q5 超时

> 每个工具设独立超时，超时返回 `TOOL_TIMEOUT`，标记 retryable；orchestrator 用剩余时间判断，时间不够就跳过昂贵工具（我们代码里 `remainingMs < 12s` 跳过 `summarize_notice`）；模型调用本身也有 timeout；超时后取消在飞任务，不让线程挂住。

### Q6 耗时效果与线上退化

> 量化看 P50/P95/P99 总耗时、首 token、工具耗时、模型耗时、工具调用次数、失败率。线上退化排查：按 traceId 看最长 span，对比版本/配置/模型/依赖；看是不是工具变慢、重试变多、超时、并发上来、慢查询；用回归集复跑。
> 我们项目目前没有“优化前后”的基准，只有 tool call log 和 usage；如果面试官问，要说明这是计划要补的。

### Q7 上下文管理

> 历史消息只取最近 12 条；工具结果回灌前 `toModelText(6000)` 截断；会话状态单独存 `lastFilters/lastSearchResults/lastNoticeRef`，不重复塞进历史；同一轮 `web_search` 只允许一次，`maxToolCalls` 有上限；失败结果带 retryable，避免模型无限重试同一个无效工具。

### Q8 AI Coding 流程

> 需求拆解 → 读现有代码/规范（AGENTS.md/CLAUDE.md）→ 让 AI 先给方案 → 小步改 → 编译/单测 → 自审 diff → 运行验证 → 提交。AI 负责生成和检索，我负责边界、取舍和最终验收。

### Q9 AI Coding 踩坑

> 常见：漏实现/占位 TODO、边界没处理、并发/幂等、内存泄漏、权限/越权、测试假通过、依赖/配置错误。验证：单测/集成测试、代码评审、静态检查、压测、日志；逐条看 diff，最小复现。
> 可讲项目例子：支付回调先落库再下单、幂等；Redis 重建双检；超时/重试预算。

### Q10 架构演进（分类器+工作流 → Skills → 双 Agent+裁决）

> 这个演进我没在项目里做过；我的项目是单 orchestrator + 工具注册表。我的理解是：分类器+工作流适合边界清晰、可枚举的场景，成本低但覆盖有限；Skills 把能力做成可发现、可组合，灵活但要做权限/预算；双 Agent+裁决增加交叉验证，适合高风险结论，但延迟和成本翻倍。选型看准确率要求、延迟预算、成本、可评测性。

## 四、你的定制模拟题（按你的简历改）

1. 速办智库 AI 问答里，哪些模块可以复用到新的 Agent 场景？哪些要改？
2. 你的单轮工具调用是串行还是并行？耗时怎么控？如果要做并行怎么设计？
3. 并行工具结果有顺序要求怎么保证？
4. 部分工具失败/超时怎么处理？
5. 工具结果太长、上下文怎么裁剪？怎么防模型重复调用无效工具？
6. 你怎么量化一次优化？线上偶发变慢怎么定位？
7. 你项目里的 Agent 架构为什么是单 orchestrator？如果演进成多 Agent，你会怎么拆？
8. 你日常用 AI Coding 的完整流程？
9. AI Coding 踩过什么坑，怎么验证？
10. 你简历里 AI 部分和实际项目边界是什么？（防止被追问穿）

## 五、面试策略

1. **先给架构图**：模型 → orchestrator → tool registry/executor → 工具 → session/额度/审计 → SSE。
2. **只讲做过的**：并行/双 Agent/Skills 没做过，就说“没做过 + 我会怎么设计”。
3. **数字要背**：18 工具、maxSteps/maxToolCalls/maxTurnSeconds、6000 字符、12 条、turn 锁 TTL。
4. **准备 2 个失败故事**：回调时序/幂等、超时/重试预算。
5. **AI Coding 准备 2 个坑**：漏实现/测试假通过/权限。
6. **反问**：团队 Agent 架构、评测集、上线流程。
