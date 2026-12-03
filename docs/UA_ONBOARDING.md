# daily_stock_analysis 开发者入门指南

本文使用 Understand-Anything 的 [understand-onboard 技能](https://github.com/Egonex-AI/Understand-Anything/blob/b232f356446295e4eaa05b9b285e08ce5cd5e8a0/understand-anything-plugin/skills/understand-onboard/SKILL.md)，从项目知识图谱整理出适合新开发者的阅读路线。先建立主链路和目录职责的认识，再按任务深入具体实现。

- **源码基线**：[2ae6d7ab](https://github.com/AManHasNoName12138/daily_stock_analysis/commit/2ae6d7abfdaa64f18b06acf7d8f7a5aee1ab1aa5)。生成前核对了该提交与当前分支的差异，以及暂存、未暂存和未跟踪文件；排除 `.ua/` 后没有源码漂移。
- **图谱来源**：[knowledge-graph.json](../.ua/knowledge-graph.json)，覆盖 1,335 个文件、10 个架构层、15 步导览；分析时间为 2026-12-02 UTC。本文生成于 2026-12-03，采用文件级节点、层和导览，不逐项展开函数与类。
- **配套材料**：[图谱使用说明](../.ua/README.md)、[24 个关键文件的分段讲解](../.ua/code-lessons.json)、[静态分析限制](../.ua/analysis-notes.json)。文件职责和依赖关系描述的是固定快照，不能替代运行验证。

## 1. 项目概览

`daily_stock_analysis` 是面向多市场股票的智能分析系统。它汇集行情、技术指标和新闻证据，通过常规模型分析或 Agent 工具调用形成结构化结果，再提供历史查询、报告展示和通知。开发者会接触 CLI、定时任务、FastAPI、Web、Electron 桌面端和机器人等入口。

项目还包含选股、回测、持仓风险、告警和研究聚合等业务。入门时先走通“单个标的如何产生一份分析报告”，再沿业务服务扩展阅读，能更容易区分公共基础设施与专题能力。

| 范围 | 主要语言与框架 | 首先建立的认识 |
| --- | --- | --- |
| 后端与业务 | Python、FastAPI、Uvicorn、SQLAlchemy | 路由接收请求，服务协调业务，流水线组织分析，数据库保存状态 |
| Web 工作台 | TypeScript、React、React Router、Vite、Zustand、Tailwind CSS | 页面通过 API 客户端和状态层消费后端契约 |
| 桌面端 | JavaScript、Electron | 主进程管理窗口、本地后端与打包后的运行环境 |
| 文档站 | Astro、Starlight | `docs/` 与文档站内容准备、站点构建有明确衔接 |
| 质量与交付 | pytest、Vitest、Shell/PowerShell、Docker、Compose、GitHub Actions | 按变更范围选择回归检查和构建任务 |
| 配置与内容 | YAML、JSON、TOML、Markdown、HTML/CSS、Jinja2 等 | 环境、工作流、模板和文档也是项目契约的一部分 |

下面展示股票分析的主要业务衔接。箭头帮助理解数据如何流动，不代表完整静态调用图，也不涵盖所有查询、问答和研究接口。

```mermaid
flowchart TD
    CLI[CLI / 定时任务] --> PIPE[分析流水线]
    DESKTOP[Electron 桌面壳] --> WEB[React 工作台]
    WEB --> API[FastAPI 分析接口]
    API -->|异步请求| QUEUE[任务队列与进度事件]
    API -->|同步单标的请求| SERVICE[分析服务]
    QUEUE --> SERVICE
    SERVICE --> PIPE
    PIPE --> CONTEXT[行情 / 技术指标 / 新闻 / 市场上下文]
    CONTEXT --> INFERENCE[常规模型分析或 Agent]
    INFERENCE --> RESULT[结构化分析结果]
    RESULT --> DB[SQLite 历史与业务状态]
    RESULT --> REPORT[报告渲染与渠道通知]
```

准备运行项目时，直接使用 [贡献指南](CONTRIBUTING.md) 的开发环境步骤和 [完整配置与部署指南](full-guide.md)，对照 [.env.example](../.env.example) 选择所需配置。本文侧重源码导航，具体安装、模型渠道和部署参数沿用这些现有文档。

## 2. 架构分层

以下十层沿用图谱中的名称和职责。它们是帮助阅读的逻辑分组，不是 Python 包或部署单元；同一目录中的文件可能承担不同职责。

| 架构层 | 负责什么 | 首读文件 |
| --- | --- | --- |
| 运行入口与配置 | CLI、配置、认证、调度、任务生命周期和分析编排 | [main.py](../main.py)、[src/core/pipeline.py](../src/core/pipeline.py) |
| 行情数据与持久化 | 多市场供应商、标的身份、统一数据契约、SQLite 与仓储 | [data_provider/base.py](../data_provider/base.py)、[src/storage.py](../src/storage.py) |
| 研究业务与风控 | 技术判断、市场上下文、选股、回测、持仓风险和告警 | [src/stock_analyzer.py](../src/stock_analyzer.py)、[analysis_context_builder.py](../src/services/analysis_context_builder.py) |
| LLM 与 Agent 推理 | 模型传输、报告生成、工具循环、多角色协作和新闻证据 | [src/analyzer.py](../src/analyzer.py)、[src/agent/factory.py](../src/agent/factory.py) |
| 报告渲染与通知 | 模板、语言、图片及多渠道输出，通知编排和渠道契约 | [report_renderer.py](../src/services/report_renderer.py)、[src/notification.py](../src/notification.py) |
| API 与机器人接口 | 应用工厂、路由、访问控制、Bot 命令、平台适配和 MCP | [api/app.py](../api/app.py)、[bot/dispatcher.py](../bot/dispatcher.py) |
| Web 与桌面交互 | 页面、状态、API 适配、客户端类型和桌面生命周期 | [App.tsx](../apps/dsa-web/src/App.tsx)、[桌面 main.js](../apps/dsa-desktop/main.js) |
| 测试与轨迹评估 | 后端、接口、客户端、文档契约回归和 Agent 执行轨迹评估 | [可选服务降级测试](../tests/test_pipeline_optional_service_resilience.py)、[轨迹指标](../evals/agent_trajectory/metrics.py) |
| 构建部署与自动化 | 依赖、构建、质量门禁、镜像、发布、定时任务和运维脚本 | [ci.yml](../.github/workflows/ci.yml)、[docker-compose.yml](../docker/docker-compose.yml) |
| 项目文档与协作 | 入门、能力契约、部署、贡献规则和文档站 | [AGENTS.md](../AGENTS.md)、[docs/INDEX.md](INDEX.md) |

## 3. 核心概念

### 多个入口，共享业务能力

[main.py](../main.py) 负责进程级运行方式；[分析 API](../api/v1/endpoints/analysis.py) 负责请求、任务和响应；[analysis_service.py](../src/services/analysis_service.py) 负责把单标的请求交给流水线并转换结果。修改分析行为时，应先定位共享服务或流水线，再检查 CLI、API、Bot 和客户端如何消费它。同步请求与后台任务的生命周期也需要分别理解。

### 配置是跨入口契约

[src/config.py](../src/config.py) 提供共享配置访问，[.env.example](../.env.example) 解释配置项和可选集成。一个默认值可能同时影响本地、Actions、容器和桌面后端。新增或调整配置时，按 [AGENTS.md](../AGENTS.md) 检查示例、文档及各入口的一致性；不要仅根据某个界面的设置项判断运行行为。

### 标的身份和数据源能力需要明确

[stock_list_parser.py](../src/services/stock_list_parser.py) 将用户输入转为结构化分析目标；[data_provider/base.py](../data_provider/base.py) 再按市场、能力和可用性选择提供者。股票和指数的身份、市场前缀、规范化代码会影响查询及任务去重。数据源并非对所有市场都使用同一套固定顺序，边界应结合 [市场支持说明](market-support.md) 与实际路由判断。

### 失败隔离、超时和去重有各自的作用范围

行情层管理数据源切换、缓存和冷却；流水线管理并发、单标的取消及可选能力降级；模型传输层控制重试与逻辑调用截止时间；任务队列维护提交去重和状态。阅读异常处理时，要确认它是否保留诊断、是否允许继续、是否释放任务状态。[notification_noise.py](../src/notification_noise.py) 的通知抑制状态则是进程内状态，不能推断为跨进程协调。

### 结构解析通过之后，还需要业务完整性检查

[report_schema.py](../src/schemas/report_schema.py) 使用 Pydantic 描述模型输出；部分字段允许缺省以支持宽松解析，业务完整性由其他检查承担。[analyzer.py](../src/analyzer.py) 负责结果归一化和完整性处理，Web 通过 [分析类型](../apps/dsa-web/src/types/analysis.ts) 消费字段。另一个值得注意的例子是 [decision_action.py](../src/schemas/decision_action.py)：展示用的八态动作与原有 `buy/hold/sell` 统计契约分别维护，不能仅因名称接近就合并语义。

### Agent 的组装、循环和协作分开维护

[factory.py](../src/agent/factory.py) 负责执行器、工具和策略的组装；[executor.py](../src/agent/executor.py) 负责执行器上下文；共享的 [runner.py](../src/agent/runner.py) 推动模型与工具的循环；[orchestrator.py](../src/agent/orchestrator.py) 协调多个角色。新增工具应先看 [工具注册表](../src/agent/tools/registry.py)，调整循环则看共享 runner，修改角色流程再看 orchestrator。模型调用实现以当前路由与传输代码为准，不能仅依据 `GeminiAnalyzer` 等历史名称判断供应商范围。

### 报告内容、渲染和渠道交付是三个关注点

结构化结果进入模板和通知层。[report_renderer.py](../src/services/report_renderer.py) 接收调用方准备的上下文，使用 Jinja2 渲染，并为模板缺失或渲染失败提供回退路径；[notification.py](../src/notification.py) 汇总与分发报告。报告语言由 [report_language.py](../src/report_language.py) 等模块处理，Web 界面语言另有自己的上下文和文案。修改输出时需要同时检查字段语义、语言以及目标渠道的格式要求。

### 测试表达契约，图谱表达可识别的关联

图谱的 `tested_by` 和 `tested` 标签有助于寻找相关回归文件，不代表运行覆盖率或本次执行结果。先用一项有明确失败输入的测试理解边界，再按 [AGENTS.md 验证矩阵](../AGENTS.md) 扩大检查范围。源码注释、旧文档与可执行行为冲突时，以当前实现和相应契约测试为准。

## 4. 学习路线

下面保留图谱的 15 步顺序。每一步给出阅读重点和完成标志；需要具体源码段落时，对照 [code-lessons.json](../.ua/code-lessons.json) 中相同文件的 `sections` 和 `tourOrder`。

1. **项目目标与入口** — 阅读 [README.md](../README.md)。先区分本地运行、Docker 和 Actions 三类启动方式，以及 Web、桌面和通知的交付形式。完成后应能描述“输入哪些证据、输出哪些结果”。

2. **CLI 启动与调度** — 阅读 [main.py](../main.py)。关注配置与日志初始化、分析目标、交易日过滤、调度和服务模式。完成后应能说明一次运行如何启动、选择分支并结束。

3. **环境配置与契约** — 对照 [src/config.py](../src/config.py) 与 [.env.example](../.env.example)。区分默认行为、必要条件和可选集成。完成后应能找到一项模型或通知配置从环境进入共享配置的入口。

4. **分析流水线与技术判断** — 阅读 [src/core/pipeline.py](../src/core/pipeline.py) 和 [src/stock_analyzer.py](../src/stock_analyzer.py)。把协调行情、上下文、模型与结果的职责，同均线、乖离率、量能等技术判断区分开。完成后应能画出单标的执行流程，并指出并发、超时和取消所在的位置。

5. **行情与新闻证据** — 从 [data_provider/__init__.py](../data_provider/__init__.py) 进入数据源包，再看 [src/search_service.py](../src/search_service.py)。关注统一接口、故障切换、搜索引擎和缓存；数据源真实选择继续追到 [base.py](../data_provider/base.py)。完成后应能解释价格与新闻来自不同证据链。

6. **模型调用与结构化分析** — 阅读 [src/analyzer.py](../src/analyzer.py) 和 [src/llm/native_engine.py](../src/llm/native_engine.py)。分别理解提示词与报告解析、协议传输与重试预算。完成后应能指出一次生成失败、结果不完整和传输超时分别由哪层处理。

7. **Agent 工具循环与协作** — 阅读 [executor.py](../src/agent/executor.py) 与 [orchestrator.py](../src/agent/orchestrator.py)，沿引用进入共享 runner。完成后应能区分一次工具循环、多角色调度和工具注册，判断某项改动应落在哪个模块。

8. **数据持久化与报告契约** — 阅读 [src/storage.py](../src/storage.py) 与 [report_schema.py](../src/schemas/report_schema.py)。区分 ORM 存储结构、模型输出结构和业务完整性要求。完成后应能追踪结果如何保存，以及哪些字段会被历史查询和渲染消费。

9. **报告渲染与渠道推送** — 阅读 [report_renderer.py](../src/services/report_renderer.py) 与 [src/notification.py](../src/notification.py)。关注额外上下文、模板回退、汇总和渠道格式。完成后应能说明一次报告内容调整可能影响哪些输出。

10. **API 任务与事件流** — 阅读 [api/app.py](../api/app.py) 和 [分析路由](../api/v1/endpoints/analysis.py)。建立应用工厂、同步单标的路径、异步任务、状态查询、重复提交和 SSE 的关系。完成后应能区分 HTTP 请求完成与后台分析完成。

11. **Web 工作台与请求适配** — 阅读 [App.tsx](../apps/dsa-web/src/App.tsx) 和 [api/analysis.ts](../apps/dsa-web/src/api/analysis.ts)。关注路由边界、请求适配及 `DuplicateTaskError` 的消费方式。完成后应能沿用户操作找到对应 API 和分析类型定义。

12. **Electron 桌面生命周期** — 阅读 [apps/dsa-desktop/main.js](../apps/dsa-desktop/main.js)。关注后端路径、环境、端口、启动停止、窗口和诊断。完成后应能区分页面问题、本地后端问题与打包资源问题。

13. **失败隔离与回归验证** — 阅读 [test_pipeline_optional_service_resilience.py](../tests/test_pipeline_optional_service_resilience.py)。它检查可选搜索或情绪服务初始化失败时的状态和日志，以及进度回调异常的诊断。完成后应能把故障注入、预期状态和日志断言对应起来；该测试本身不证明完整分析流程已执行成功。

14. **持续集成与交付门禁** — 阅读 [.github/workflows/ci.yml](../.github/workflows/ci.yml)。关注路径检测、后端分片、文档契约、客户端检查及汇总门禁。完成后应能根据改动目录判断需要哪些检查，并理解失败、跳过和成功的区别。

15. **Docker 部署与运行边界** — 阅读 [docker/docker-compose.yml](../docker/docker-compose.yml)。区分定时分析服务和 API 服务，核对环境、持久化卷、日志以及只读策略挂载。完成后应能把运行配置、分析流程和状态保存完整串起来。

走完路线后，可以选择一个已有失败场景作为首个练习：先解释测试契约，再定位实现和消费端，最后确定最小修改范围。在已按贡献指南准备好依赖的环境中，可单独运行：

```sh
python -m pytest tests/test_pipeline_optional_service_resilience.py
```

这是供开发者使用的验证入口；生成本文时没有运行股票分析、模型调用或业务测试。后端、Web、Desktop 的完整检查仍按 [AGENTS.md](../AGENTS.md) 和相应工作流选择。

## 5. 关键文件地图

以下是按图谱架构层挑选的入口文件，不是全部 1,335 个文件的逐项清单。阅读顺序优先参考上一节，定位修改点时再查本节。

### 运行入口与配置

| 文件 | 职责 |
| --- | --- |
| [main.py](../main.py) | CLI、调度、分析与服务模式的进程入口 |
| [src/config.py](../src/config.py)、[.env.example](../.env.example) | 共享配置访问及配置样例 |
| [src/core/pipeline.py](../src/core/pipeline.py) | 行情、技术、上下文、推理、保存和通知的主编排 |
| [analysis_service.py](../src/services/analysis_service.py) | 单标的请求到流水线及报告响应的业务衔接 |
| [task_queue.py](../src/services/task_queue.py) | 异步任务生命周期、重复提交约束和 SSE 广播 |
| [stock_execution_context.py](../src/core/stock_execution_context.py) | 单标的执行共享的取消状态 |
| [src/auth.py](../src/auth.py)、[run_diagnostics.py](../src/services/run_diagnostics.py) | 分别处理管理端认证和一次分析运行的诊断上下文 |

### 行情数据与持久化

| 文件 | 职责 |
| --- | --- |
| [data_provider/__init__.py](../data_provider/__init__.py) | 行情包入口及数据源策略概览 |
| [data_provider/base.py](../data_provider/base.py) | 数据获取抽象、多市场路由、故障切换和缓存等公共机制 |
| [realtime_types.py](../data_provider/realtime_types.py) | 实时行情统一类型及熔断、冷却机制 |
| [stock_list_parser.py](../src/services/stock_list_parser.py) | 用户标的输入到结构化分析目标的转换 |
| [src/storage.py](../src/storage.py) | SQLite、ORM 模型、存取与增量更新 |
| [report_schema.py](../src/schemas/report_schema.py)、[decision_action.py](../src/schemas/decision_action.py) | 分别约束报告字段结构和决策动作语义 |

### 研究业务与风控

| 文件 | 职责 |
| --- | --- |
| [src/stock_analyzer.py](../src/stock_analyzer.py) | 趋势、均线、量能等技术判断 |
| [analysis_context_builder.py](../src/services/analysis_context_builder.py) | 内部分析上下文包的组装 |
| [screening_service.py](../src/services/screening_service.py) | 股票筛选业务入口；引用的第三方实现有独立归属说明 |
| [backtest_service.py](../src/services/backtest_service.py) | 回测编排 |
| [portfolio_service.py](../src/services/portfolio_service.py)、[portfolio_risk_service.py](../src/services/portfolio_risk_service.py) | 分别组织账户、事件与快照，以及集中度、回撤和止损接近度风险 |
| [alert_service.py](../src/services/alert_service.py) | 告警 API 的业务服务 |

### LLM 与 Agent 推理

| 文件 | 职责 |
| --- | --- |
| [src/analyzer.py](../src/analyzer.py) | 提示词、生成后端调用、结构化结果解析和完整性处理 |
| [src/llm/native_engine.py](../src/llm/native_engine.py) | 原生模型协议的连接池、流式传输、重试和截止时间 |
| [factory.py](../src/agent/factory.py) | 执行器、策略、工具和模型适配器的组装 |
| [executor.py](../src/agent/executor.py)、[runner.py](../src/agent/runner.py) | 执行器上下文与共享模型／工具执行循环 |
| [orchestrator.py](../src/agent/orchestrator.py)、[protocols.py](../src/agent/protocols.py) | 多角色协作及角色之间共享的数据结构 |
| [tools/registry.py](../src/agent/tools/registry.py) | 工具定义、注册和不同模型所需的工具 schema |
| [src/search_service.py](../src/search_service.py) | 新闻搜索、多引擎、多 Key、缓存和结果格式化 |

### 报告渲染与通知

| 文件 | 职责 |
| --- | --- |
| [report_renderer.py](../src/services/report_renderer.py) | Jinja2 报告模板渲染与调用方回退接口 |
| [src/notification.py](../src/notification.py) | 日报汇总与多渠道分发 |
| [src/formatters.py](../src/formatters.py) | 通用内容到平台格式的转换 |
| [src/report_language.py](../src/report_language.py) | 报告语言选择和本地化辅助 |
| [src/notification_noise.py](../src/notification_noise.py) | 进程内重复、冷却和静默时段的通知抑制 |

### API 与机器人接口

| 文件 | 职责 |
| --- | --- |
| [server.py](../server.py)、[api/app.py](../api/app.py) | 服务入口、应用工厂、中间件、异常处理和静态资源托管 |
| [api/deps.py](../api/deps.py)、[api/v1/router.py](../api/v1/router.py) | 配置、数据库与服务依赖注入，以及 v1 路由聚合 |
| [api/v1/endpoints/analysis.py](../api/v1/endpoints/analysis.py) | 分析请求、任务状态、列表与进度流 |
| [bot/handler.py](../bot/handler.py)、[bot/dispatcher.py](../bot/dispatcher.py) | 平台回调接收、命令解析和分发 |
| [bot/commands/analyze.py](../bot/commands/analyze.py)、[bot/models.py](../bot/models.py) | 分析命令及跨平台消息、响应模型 |
| [src/mcp_server.py](../src/mcp_server.py) | 基于内部工具接口的只读 MCP stdio 服务，依赖为可选安装项 |

### Web 与桌面交互

| 文件 | 职责 |
| --- | --- |
| [App.tsx](../apps/dsa-web/src/App.tsx) | Web 应用壳、路由和共享界面装配 |
| [api/index.ts](../apps/dsa-web/src/api/index.ts)、[api/analysis.ts](../apps/dsa-web/src/api/analysis.ts) | API 客户端基础配置、分析请求及重复任务错误适配 |
| [types/analysis.ts](../apps/dsa-web/src/types/analysis.ts)、[analysisStore.ts](../apps/dsa-web/src/stores/analysisStore.ts) | 分析响应类型及前端分析状态 |
| [UiLanguageContext.tsx](../apps/dsa-web/src/contexts/UiLanguageContext.tsx)、[uiText.ts](../apps/dsa-web/src/i18n/uiText.ts) | 界面语言上下文和中英文文案 |
| [components/common/index.ts](../apps/dsa-web/src/components/common/index.ts) | 通用 UI 组件的集中导出入口 |
| [apps/dsa-desktop/main.js](../apps/dsa-desktop/main.js) | Electron 主进程、窗口、本地后端和启动诊断 |

### 测试与轨迹评估

| 文件 | 职责 |
| --- | --- |
| [test_pipeline_optional_service_resilience.py](../tests/test_pipeline_optional_service_resilience.py) | 可选服务初始化失败及进度回调失败的诊断回归 |
| [test_agent_active_stock_integration.py](../tests/test_agent_active_stock_integration.py) | 使用真实 SQLite 验证 Agent 当前标的相关契约，不涉及模型或外部执行 |
| [test_phase6b_f1_f2.py](../tests/test_phase6b_f1_f2.py) | Chat、guard 与 SQLite 路径上的特定正确性回归 |
| [evals/agent_trajectory/metrics.py](../evals/agent_trajectory/metrics.py) | 对工具调用轨迹计算纯函数指标 |
| [evals/agent_trajectory/run_eval.py](../evals/agent_trajectory/run_eval.py) | 驱动真实执行器采样并评分；使用前应理解模型与外部依赖 |

### 构建部署与自动化

| 文件 | 职责 |
| --- | --- |
| [.github/workflows/ci.yml](../.github/workflows/ci.yml) | 按路径调度检查，并汇总后端与全局门禁 |
| [scripts/ci_gate.sh](../scripts/ci_gate.sh)、[ci_test_shard.py](../scripts/ci_test_shard.py) | 本地后端门禁和确定性离线测试分片 |
| [check_english_logs.py](../scripts/check_english_logs.py) | 检查运行时 Python 日志中的语言要求 |
| [docker/docker-compose.yml](../docker/docker-compose.yml) | 分析与 API 服务、共享环境和持久化挂载 |
| [apps/dsa-web/vite.config.ts](../apps/dsa-web/vite.config.ts) | Web 构建配置及版本、源码指纹等构建元数据 |

### 项目文档与协作

| 文件 | 职责 |
| --- | --- |
| [README.md](../README.md)、[docs/INDEX.md](INDEX.md) | 项目概览和按场景组织的文档入口 |
| [AGENTS.md](../AGENTS.md)、[CONTRIBUTING.md](CONTRIBUTING.md) | 仓库协作规则、目录边界和开发验证流程 |
| [full-guide.md](full-guide.md) | 本地、Actions、Docker、配置和部署说明 |
| [architecture/api_spec.json](architecture/api_spec.json) | 已生成的 API 规格参考；定位实际行为时继续查看路由和 schema |
| [apps/dsa-site/astro.config.mjs](../apps/dsa-site/astro.config.mjs)、[prepare-docs.mjs](../apps/dsa-site/scripts/prepare-docs.mjs) | 文档站配置、来源映射与内容准备 |

## 6. 复杂度热点

以下文件的图谱 `complexity` 均为 `complex`，按影响范围和职责挑选。部分行给出图谱中导入该文件的内部文件数，包含测试，用于说明依赖范围；它不是性能指标、缺陷数量或精确难度排名。低导入数也不代表低风险，例如通过入口启动的桌面主进程。

| 热点 | 为何需要谨慎 | 建议的阅读与修改顺序 |
| --- | --- | --- |
| [src/config.py](../src/config.py)（156） | 共享配置被大量模块消费，默认值和加载时机影响多个入口 | 先找配置定义和 `.env.example`，再查消费者、配置测试及部署说明 |
| [src/storage.py](../src/storage.py)（94） | ORM、历史记录与多个业务模块共享持久化基础 | 先看模型和存取契约，再看仓储、已有数据兼容及真实数据库回归 |
| [data_provider/base.py](../data_provider/base.py)（68） | 同时承担市场能力、数据清洗、路由、缓存、锁和故障切换 | 按一个市场、一个数据接口追踪，再核对失败回退与来源诊断 |
| [Web 分析类型](../apps/dsa-web/src/types/analysis.ts)（61） | 多个页面和组件依赖后端响应契约 | 先核对 API schema 与响应转换，再查类型使用者和前端回归 |
| [Web 文案](../apps/dsa-web/src/i18n/uiText.ts)（54） | 共享翻译和参数模板被多个界面复用 | 先确认语言上下文与模板参数，再检查中英文状态和错误展示 |
| [src/analyzer.py](../src/analyzer.py)（41） | 提示词、模型回退、结构解析和完整性校验集中交汇 | 先读结果契约和模型输入，再分别检查传输失败与报告内容失败 |
| [src/report_language.py](../src/report_language.py)（38） | 报告语言会影响多个输出入口 | 沿语言解析、报告内容和通知消费者逐层检查，避免与 Web UI 语言混淆 |
| [src/agent/protocols.py](../src/agent/protocols.py)（37） | 共享结构贯穿 runner、执行器和多角色协作 | 先读生产者和消费者，再检查序列化、日志及结果转换 |
| [src/core/pipeline.py](../src/core/pipeline.py)（23）与 [task_queue.py](../src/services/task_queue.py)（13） | 前者统筹分析，后者管理异步状态；超时、取消、重复提交和失败清理相互关联 | 分别画出单标的执行和任务状态变化，再选择异常与取消回归场景 |
| [native_engine.py](../src/llm/native_engine.py) 与 [runner.py](../src/agent/runner.py) | 传输重试和工具循环各有预算及终止条件 | 分开阅读两层循环，核对截止时间、错误分类与工具结果处理 |
| [apps/dsa-desktop/main.js](../apps/dsa-desktop/main.js) | 涉及平台路径、后端进程、窗口、升级和 SQLite 文件族 | 先区分开发与打包环境，再沿启动失败、关闭和资源查找路径检查 |

将本文用于后续修改前，先核对源码是否仍对应上方基线。源码改变时，先用 `/understand` 更新图谱，再用 `/understand-onboard` 更新指南；图谱生成物自身的提交不等于运行源码发生变化。
