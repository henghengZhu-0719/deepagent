# Deep Agents：概念、架构与最佳实践

## 一、引言

近年来，AI Agent（智能代理）领域经历了从简单反应式循环到深度结构化运行时的范式转变。2026 年 3 月，LangChain 公司正式发布了 **Deep Agents**——一种基于 LangChain 和 LangGraph 构建的结构化代理运行时框架（structured runtime），专为处理长期运行、多步推理的复杂代理任务而设计 [1][2]。这一框架代表了 AI Agent 技术从"感知-行动"简单循环迈向具备深度推理、显示规划、上下文隔离和自我验证能力的下一代智能体的关键演进。本报告将从概念定义、架构设计和最佳实践三个维度，对这一技术做全面深入的剖析。

## 二、Deep Agents 的核心概念与定义

### 2.1 什么是 Deep Agents

Deep Agents 被官方定义为一个 **"agent harness"（代理套件）** ——即在模型周围构建的一套工具系统，用于优化任务性能、token 效率和延迟等目标 [2]。与传统的 Agent 框架不同，Deep Agents 不仅仅是一个"思考→行动"的循环，而是一个具有完整运行时环境的智能体操作系统，它配备了三项核心能力 [1]：

1. **规划工具（Planning Tool）** — 使用结构化任务列表（todo list）来管理复杂目标，将大任务分解为可执行的步骤序列
2. **文件系统后端（Filesystem Backend）** — 提供持久化存储能力，支持文件读写、内容检索和上下文卸载，实现数据在代理生命周期中的有效管理
3. **子代理生成能力（Subagent Spawning）** — 可以创建专门的子代理来执行特定任务，每个子代理拥有独立的上下文环境，有效解决上下文膨胀问题

### 2.2 Harness Engineering：核心理念

LangChain 提出的 **Harness Engineering**（套件工程）概念是 Deep Agents 的设计哲学基石。其核心思想是：**为模型构建外围工具系统，以优化任务性能、token 效率、延迟等目标** [2]。Harness 的可调旋钮包括系统提示词（system prompt）、工具选择、执行流程、中间件配置等。LangChain 的研究表明，通过 Harness 工程优化——保持模型不变——可以将编码代理在 Terminal Bench 2.0 基准测试中的表现从 Top 30 提升至 Top 5（52.8% → 66.5%）[2]。这一结果说明，在许多场景下，模型周边的工具和流程设计比模型本身的选择更能决定最终效果。

### 2.3 Deep Agents 的关键特征

**深度推理（Deep Reasoning）**：Deep Agents 支持多级推理预算配置。以 `gpt-5.2-codex` 为例，模型提供 `low`、`medium`、`high`、`xhigh` 四种推理模式。LangChain 发现，"推理三明治"策略——规划阶段使用高推理量、执行阶段适度推理、验证阶段再使用高推理量——能够显著提升任务表现 [2]。这种策略的本质是对有限推理资源在不同阶段做最优分配。

**多步规划（Multi-Step Planning）**：Deep Agents 内置 `write_todos` 规划工具，用于创建和管理结构化的任务列表。代理在启动时接收规划提示词（Planning Prompt），指导其将复杂目标分解为可管理的步骤序列 [1][4]。这不同于传统代理的隐式规划——Deep Agents 的规划是显式的、可观察和可干预的。

**自我反思与验证（Self-Verification）**：这是 Deep Agents 最关键的改进之一。研究发现，代理最常见的失败模式并非能力不足，而是"写完代码→自我确认看起来没问题→停止"的确认偏误 [2]。Deep Agents 通过强制 Build-Verify 循环来打破这一模式：规划→构建→验证→修复。具体机制包括 `PreCompletionChecklistMiddleware`（在代理退出前拦截并提醒执行验证步骤）和测试驱动开发建议。

**子代理与上下文隔离（Subagents & Context Isolation）**：子代理是 Deep Agents 解决上下文膨胀问题的核心机制 [1][4]。主代理将复杂任务委托给子代理，子代理拥有独立的上下文环境，自主执行直到完成，只返回最终结果。这避免了中间过程的细节污染主代理的上下文窗口，使得 Deep Agents 能够处理超出单次上下文窗口限制的长链条任务。

**循环检测（Loop Detection）**：通过 `LoopDetectionMiddleware` 追踪每个文件的编辑次数，在 N 次编辑后提醒代理重新考虑方法，避免"死亡循环"（doom loops）——即代理对同一错误方案反复做微小变体的修改 [2]。

### 2.4 与传统代理的区别

| 维度 | 传统代理（ReAct、Reflexion 等） | Deep Agents |
|------|-------------------------------|-------------|
| **架构基础** | 简单的感知-行动循环（思考→行动→观察） | 结构化运行时，包含规划、执行、验证的多阶段管线 |
| **规划能力** | 缺乏显式规划，规划隐含在推理步骤中 | 内置显式规划工具，可观察和可干预的任务分解 |
| **上下文管理** | 上下文不断累积，无有效压缩机制 | 自动卸载、摘要压缩、子代理隔离、长期记忆 |
| **子代理支持** | 无原生支持 | 内建子代理生成能力，支持并行执行和上下文隔离 |
| **自我验证** | 依赖模型自身的反思（如 Reflexion） | 强制 Build-Verify 循环，中间件拦截确保验证 |
| **循环检测** | 无 | 内置循环检测中间件，自动识别并提醒 |
| **持久化** | 通常无持久化存储 | 内置虚拟文件系统，支持文件和状态持久化 |
| **可配置性** | 较低 | 高度可配置的 profile、middleware、topology |

传统代理（如 ReAct）的核心模式是"思考→行动→观察"的单循环，适合简单、短链路的任务，但在长期、复杂任务中容易出现上下文膨胀、死循环等问题 [4]。Deep Agents 则是一个具有完整运行时环境的代理系统，涵盖了从规划到执行的完整生命周期。

## 三、Deep Agents 的架构设计

### 3.1 核心架构组件

Deep Agents 的架构由四大核心支柱组成，它们协同工作以支持复杂的多步推理任务：

**模型层（Model Layer）**：提供基础的推理和生成能力。Deep Agents 支持多种模型提供商，并为不同模型提供定制化的 Harness Profile——如针对 OpenAI Codex 模型的 `apply_patch` 和 `shell_command` 工具命名约定，以及针对 Claude 模型的 `<tool_result_reflection>` 反思块和 `<tool_usage>` 主动调查引导 [3]。

**记忆系统（Memory System）**：管理代理的长期和短期信息存储。Deep Agents 使用分层记忆架构——短期记忆保留在运行时上下文中，长期记忆通过 `CompositeBackend` 实现跨会话持久化。关键机制包括 Thread ID 用于会话标识、Checkpointing 用于状态恢复，以及语义搜索用于记忆检索 [1][6]。

**工具层（Tool Layer）**：代理与外部世界交互的接口。包括文件系统工具（读写、搜索）、Shell 执行工具、网络搜索工具、API 调用工具等。工具层通过中间件（Middleware）实现横切关注点的统一管理——如权限控制、审计日志、错误处理等 [2][3]。

**工作流层（Workflow Layer）**：定义执行流程和状态转换。基于 LangGraph 的图执行引擎，Deep Agents 将代理行为建模为有向图：节点代表执行步骤（如规划、工具调用、推理），边代表状态转换条件和数据流。这种图驱动架构相比线性 Pipeline 更灵活，支持条件分支、循环、并行执行和人类介入（Human-in-the-Loop）等复杂控制流 [3][6]。

### 3.2 架构层次与通信机制

Deep Agents 的架构可以划分为四个清晰的层次：

**运行时层（Runtime Layer）**：最底层，提供执行环境。包括状态后端（StateBackend，管理运行时状态）、存储后端（StoreBackend，管理持久化数据）、检查点器（Checkpointer，实现状态快照和恢复）和文件系统后端（FilesystemBackend，提供文件操作能力）。`CompositeBackend` 是一个关键设计——它将不同类型的数据路由到不同的后端系统：`/memories/*` 路径的数据使用持久化的 StoreBackend（如 PostgreSQL），其他临时工作数据使用线程级 StateBackend [6]。

**执行引擎层（Execution Engine Layer）**：基于 LangGraph 的图执行引擎，负责解析和运行工作流定义。它实现了状态机模型——每个执行步骤是一个状态转换，支持检查点、回滚和恢复。这一层的核心价值在于赋予了 Deep Agents "持久化执行"的能力：即使执行过程被中断（如系统重启、超时），也可以从最后一个检查点恢复执行，而非从头开始 [6]。

**代理逻辑层（Agent Logic Layer）**：定义代理的行为逻辑和决策策略。包括系统提示词、工具集配置、中间件链、推理策略等。这一层通过 Harness Profile 实现了模型特定的定制化——不同的底层模型可以挂载不同的代理逻辑配置 [3]。

**应用层（Application Layer）**：面向最终用户或外部系统提供的接口。包括 API 端点、WebSocket 连接、事件回调等，使得 Deep Agents 可以被集成到更广泛的应用生态中 [6]。

各层之间的通信通过定义良好的接口完成：运行时层向上提供状态和数据访问 API，执行引擎层驱动代理逻辑层的执行，代理逻辑层的结果通过应用层暴露给外部系统。这种分层设计使得每一层的实现可以独立演进和替换。

### 3.3 深度推理循环的设计模式

Deep Agents 的推理循环采用**图驱动的状态机设计模式**。与传统的线性"思考→行动→观察"循环不同，Deep Agents 将推理过程建模为包含多个节点的有向图：

1. **规划节点（Planning Node）**：分析任务目标，生成执行计划（todo list）
2. **推理节点（Reasoning Node）**：对当前步骤进行深度推理，确定下一步行动
3. **行动节点（Action Node）**：调用工具或执行操作
4. **观察节点（Observation Node）**：处理工具返回的结果
5. **验证节点（Verification Node）**：检查执行结果是否符合预期
6. **修复节点（Fix Node）**：如验证失败，分析原因并实施修正

LangGraph 的**检查点机制（Checkpointing）** 为这些推理循环提供了持久化支持：每个节点的执行结果可以被序列化为检查点，使得推理过程可以中断后恢复，也支持回滚到任意历史状态进行调试和分析 [6]。

### 3.4 工具集成的架构模式

Deep Agents 的工具集成采用分层架构，具有清晰的责任边界：

- **工具定义层**：用结构化 schema（如 JSON Schema）描述工具的输入输出
- **工具路由层**：`CompositeBackend Router` 根据数据路径将请求路由到不同的后端实现
- **安全控制层**：通过中间件实现权限检查和操作审计，比如在敏感操作（如文件删除、数据库写入）前插入 `interrupt_before` 中断点，等待人类确认 [6]
- **执行层**：实际的工具实现，支持同步和异步执行模式

## 四、Deep Agents 的最佳实践

### 4.1 设计原则与开发模式

**Build & Self-Verify 循环**是最核心的开发模式。代理最常见的失败模式是写完解决方案后自我感觉良好便停止，而不进行验证。推荐的开发流程是：规划与发现（分析任务、扫描现有代码）→ 构建（实现方案并同时构建测试）→ 验证（运行测试，对照原始需求而非自身代码进行验证）→ 修复（分析错误并修正）[2]。这一循环应该被视为强制性的开发规范，而非可选的补充步骤。

**推理三明治（Reasoning Sandwich）模式**：在推理模型上，在规划和验证阶段使用高推理预算，在执行阶段使用中等推理预算，形成"高-中-高"的推理分配方式。LangChain 的实验数据表明，单纯在所有阶段使用最高推理预算反而会因为超时而降低性能（`xhigh` 模式得分为 53.9%，而合理分配策略可达到 63.6%）[2]。

**模型特定的 Harness Profile**：不同模型需要不同的 Harness 配置。对于 OpenAI Codex 模型，推荐使用 `apply_patch` 工具名和 `shell_command` 别名；对于 Claude 模型，则需要添加 `<tool_result_reflection>` 反思块和 `<tool_usage>` 主动调查引导 [3]。使用正确的 Harness Profile 可以将性能提升 10-20 个百分点（如 GPT 5.3 Codex: 33% → 53%；Claude Opus 4.7: 43% → 53%）。

**从简单开始，渐进式增加自主性**：开发 Deep Agents 时，应该从受限、安全的环境开始（如仅允许读取操作），逐步增加代理的自主权限。这种渐进式策略降低了调试难度，也减少了潜在的故障影响范围 [6]。

### 4.2 提示词工程的最佳实践

Deep Agents 的系统提示应包含三个逻辑构建块：**角色定义**（明确 LLM 的职能和行为标准）、**指令与规则**（严格的行为准则和输出格式要求）、**附加上下文**（RAG 检索结果、工具定义、用户背景）[5]。提示词设计中需要特别留意的常见陷阱包括：术语不一致（指令说"score"但示例输出用"value"）、示例锚定（示例中使用了某个数值，模型就倾向于输出接近该数值的结果）、RAG 文档矛盾（检索到的文档信息互相冲突）。

对于 Claude 模型，添加 `<tool_result_reflection>` 块引导模型反思工具结果质量，以及 `<tool_usage>` 块强调主动调查——"当任务依赖于文件、测试或系统输出的状态时，使用工具直接观察该状态，而非通过记忆进行推理。使用工具主动调查是工作的默认模式，而非备用方案" [3]。

### 4.3 工具定义与使用

工具命名应遵循模型特定的命名指南（如对 Codex 使用 `apply_patch` 而非 `file_edit`），名称需清晰表达功能，避免模糊缩写 [3]。生产环境中，`LocalShellBackend` 因存在任意 shell 执行的安全风险，**绝对不能使用** [6]。`FilesystemBackend` 的 `virtual_mode=True` 提供沙箱隔离，但其本质仍是临时性的（线程结束时丢失）。推荐使用 `CompositeBackend` 将持久化数据路由到 `StoreBackend`（PostgreSQL），将临时工作文件路由到 `StateBackend` [6]。

**中间件模式**是实现横切关注点的推荐方式：`PreCompletionChecklistMiddleware` 在代理退出前强制验证，`LoopDetectionMiddleware` 追踪编辑次数防止死循环，`LocalContextMiddleware` 在代理启动时注入目录结构和可用工具信息 [2]。

### 4.4 安全性与可靠性

生产级安全性要求：禁止 `LocalShellBackend`，使用 `CompositeBackend` 进行持久化，API 密钥存储在环境变量中绝不硬编码，绝不提交 `.env` 文件，数据库连接使用 `sslmode=require`，通过 namespace 策略实现用户隔离（如 `(user_id, "profile")`），在敏感操作前添加 `interrupt_before` 中断点实现人类介入 [6]。

**Doom Loop 防护**：代理一旦确定计划，容易陷入对同一错误方案进行微小变体的"死亡循环"。使用 `LoopDetectionMiddleware` 追踪每文件的编辑次数，在 N 次编辑后添加上下文提醒，迫使代理重新评估其方法 [2]。

### 4.5 测试、评估与监控

**Trace 分析驱动的评估循环**是持续改进 Harness 的关键方法论：从 LangSmith 获取实验 Traces → 启动并行的错误分析代理 → 主代理综合发现和建议 → 对 Harness 进行针对性修改。这种方法类似于 Boosting 算法，专注于从前一轮运行中识别错误模式，可以节省大量手动调试时间 [2]。

关键监控指标包括：延迟（P50、P95、P99）、每次请求的 Token 用量、错误率（调用失败、超时）、内存使用（每会话的存储操作）、推理预算消耗（在不同阶段消耗的推理计算量）[6]。

### 4.6 部署与运维

生产环境推荐架构为：Agent 通过 `CompositeBackend Router` 将 `/memories/*` 数据路由到 `StoreBackend`（PostgreSQL），其他临时数据路由到 `StateBackend` [6]。基础设施组件包括 PostgreSQL（持久化存储检查点、线程、记忆存储）、Redis（通信、流式传输、心跳）、容器文件系统（执行期间的工作文件）。

从单用户到多用户的迁移需要关注：用户隔离（从共享 `workspace/` 迁移到 `(user_id, "...")` namespace）、存储后端（从 `InMemoryStore` 迁移到 `PostgresStore`）、认证（引入 JWT/OAuth）、会话管理（使用 Thread IDs + Checkpointer）、清理策略（基于用户 namespace 的 TTL 策略）[6]。

**成本优化策略**：协调代理使用能力强的模型（如 Claude Sonnet、GPT-4o），子代理使用更便宜的模型（`openai:gpt-4o-mini` 约便宜 10 倍），Embeddings 使用 `text-embedding-3-small` 进行语义搜索，上下文卸载原则是临时工作数据用临时文件存储，仅持久化关键数据到 StoreBackend [6]。

## 五、结论

Deep Agents 代表了 AI Agent 技术的重要演进方向——从简单的反应式循环走向具有完整运行时环境的深度智能体系统。其核心价值在于通过 Harness Engineering 方法论，将模型周围的工具系统设计从"可有可无的附属品"提升为决定任务成败的关键因素。

从架构角度看，Deep Agents 的图驱动执行引擎、分层记忆系统、上下文隔离和子代理机制，为处理长期、复杂的多步推理任务提供了系统性的基础设施支持。从实践角度看，Build & Self-Verify 循环、推理三明治策略、模型特定的 Harness Profile，以及完善的部署和监控体系，构成了一套可操作的最佳实践框架。

随着推理模型（如 GPT-5.2-Codex、Claude Opus 4.7 等）的持续进化，Deep Agents 的价值将进一步放大——模型的推理能力越强，围绕它构建的精良 Harness 所产生的放大效应就越显著。未来的发展方向包括更高效的上下文压缩算法、更智能的子代理任务分配策略、以及更完善的跨代理协作机制。在 AI Agent 从"有趣的原型"走向"可靠的生产系统"的进程中，Deep Agents 提供了一个坚实的方法论和基础设施基础。

---

### Sources

[1] Context Engineering in Deep Agents - LangChain Docs: https://docs.langchain.com/oss/javascript/deepagents/context-engineering

[2] Improving Deep Agents with Harness Engineering - LangChain Blog: https://www.langchain.com/blog/improving-deep-agents-with-harness-engineering

[3] Tuning Deep Agents to Work Well with Different Models - LangChain Blog: https://www.langchain.com/blog/tuning-deep-agents-different-models

[4] LangChain Releases Deep Agents: A Structured Runtime for Planning, Memory and Context Isolation in Multi-Step AI Agents - Marktechpost: https://www.marktechpost.com/2026/03/15/langchain-releases-deep-agents-a-structured-runtime-for-planning-memory-and-context-isolation-in-multi-step-ai-agents/

[5] Prompt Engineering Best Practices: Building Reliable LLM Systems With Evaluation Frameworks - Supercharge: https://www.supercharge.io/blog/ai-prompt-engineering-best-practices

[6] Deep Agents Cloud Deployment Guide - GitHub Gist: https://gist.github.com/donbr/780c6c342a14b151011af8e83b8f48a6
