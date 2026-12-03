# daily_stock_analysis 知识图谱

使用 [Understand-Anything 的 understand 技能](https://github.com/Egonex-AI/Understand-Anything/blob/b232f356446295e4eaa05b9b285e08ce5cd5e8a0/understand-anything-plugin/skills/understand/SKILL.md)生成，以中文组织导览和说明，保留必要的源码标识符与契约原文。图谱描述源码快照，不会启动股票分析、调用行情或模型服务，也不会发送通知。

- 源码基线：[`2ae6d7abfdaa64f18b06acf7d8f7a5aee1ab1aa5`](https://github.com/AManHasNoName12138/daily_stock_analysis/commit/2ae6d7abfdaa64f18b06acf7d8f7a5aee1ab1aa5)。
- 技能版本：`2.9.8`，技能源码提交 `b232f356446295e4eaa05b9b285e08ce5cd5e8a0`。
- 分析范围：1,335 个文件，保留测试、配置、文档、部署与脚本；扫描器解析出 3,270 条内部导入关系。
- 最终图谱：16,208 个节点、47,052 条关系、10 个架构层和 15 步学习导览；24 个关键文件提供 61 段源码讲解，其余 1,311 个文件提供概览。
- 图谱内的 `gitCommitHash` 指向上述源码基线，而非包含图谱文件的后续提交，避免生成物递归进入分析。

## 阅读入口

| 文件 | 用途 |
| --- | --- |
| [开发者入门指南](../docs/UA_ONBOARDING.md) | 使用 onboard 技能整理的项目概览、架构分层、核心概念、15 步阅读路线、文件地图和复杂度热点 |
| [knowledge-graph.json](knowledge-graph.json) | 文件、函数、类、关系、架构层和学习导览；可加载到 Understand-Anything dashboard |
| [code-lessons.json](code-lessons.json) | 学习导览涉及文件的逐段讲解，以及其他文件的概览 |
| [intermediate/scan-result.json](intermediate/scan-result.json) | 完整文件清单、分类、语言与确定性导入映射 |
| [fingerprints.json](fingerprints.json) | 所有分析文件的结构或内容指纹，供后续增量分析使用 |
| [meta.json](meta.json) | 分析时间、源码提交和文件数量 |
| [validation-report.json](validation-report.json) | 本次图谱完整性校验结果 |
| [analysis-notes.json](analysis-notes.json) | 生成来源、覆盖范围、解析限制和处理说明 |

安装 Understand-Anything 后，在仓库根目录使用 `/understand-dashboard .` 浏览图谱。先看架构层和学习导览，再展开函数、类和测试节点；完整图较大，不适合一次展示所有节点。

## 先理解主链路

```mermaid
flowchart TD
    CLI[main.py：命令行与定时入口] --> PIPE[StockAnalysisPipeline]
    WEB[React Web 工作台] --> API[FastAPI 接口]
    DESK[Electron 桌面壳] --> WEB
    BOT[Bot 命令与平台适配] --> SERVICE[分析与会话服务]
    API --> SERVICE
    SERVICE --> PIPE
    PIPE --> DATA[DataFetcherManager：多市场数据源]
    PIPE --> CONTEXT[行情、技术指标、新闻与上下文]
    DATA --> CONTEXT
    CONTEXT --> LLM[传统 LLM 分析]
    CONTEXT --> AGENT[Agent 工具与策略分析]
    LLM --> RESULT[结构化结果与决策校验]
    AGENT --> RESULT
    RESULT --> DB[SQLAlchemy 持久化]
    RESULT --> REPORT[报告渲染与通知]
    DB --> API
```

这是便于入门的主流程概览，箭头表示业务衔接；精确的静态依赖以 JSON 图谱为准。Agent 问答、筛选、回测和持仓服务还有各自的入口与路径。

| 学习目标 | 源码入口 | 阅读时关注 |
| --- | --- | --- |
| 启动与运行方式 | [main.py](../main.py)、[server.py](../server.py) | CLI 参数、配置加载、定时分析和 API 生命周期 |
| 核心分析流程 | [src/core/pipeline.py](../src/core/pipeline.py) | 单股分析、并发与取消、传统分析和 Agent 分支、结果保存 |
| 市场数据来源 | [data_provider/base.py](../data_provider/base.py) | 标的规范化、数据源能力、优先级与失败回退；不同市场不能假定同一顺序 |
| 分析上下文 | [src/services/analysis_context_builder.py](../src/services/analysis_context_builder.py) | 如何将行情、趋势、基本面与其他证据拼装成共同上下文 |
| 模型与决策结果 | [src/analyzer.py](../src/analyzer.py) | `GeminiAnalyzer` 是历史名称；实际模型路由、报告完整性和决策校验应看当前实现 |
| Agent 组装 | [src/agent/factory.py](../src/agent/factory.py)、[src/agent/executor.py](../src/agent/executor.py) | 工具注册、策略激活、执行预算、会话与结果转换 |
| 状态与持久化 | [src/storage.py](../src/storage.py)、[src/repositories](../src/repositories) | ORM 模型、数据库管理、历史记录和业务仓储的职责区别 |
| API 与异步任务 | [api/app.py](../api/app.py)、[api/v1/router.py](../api/v1/router.py)、[src/services/task_queue.py](../src/services/task_queue.py) | 路由聚合、认证、任务状态与进度流 |
| 用户工作台 | [apps/dsa-web/src/App.tsx](../apps/dsa-web/src/App.tsx)、[apps/dsa-desktop/main.js](../apps/dsa-desktop/main.js) | React 路由与登录状态、Electron 如何启动和连接后端 |
| 自动化与质量 | [.github/workflows](../.github/workflows)、[tests](../tests)、[docker](../docker) | 定时分析、离线回归、打包部署与外部依赖边界 |

## 覆盖与限制

这是静态分析结果；`imports` 来自技能解析器，其余语义关系根据源码与文档建立，不表示已经执行过对应业务路径。测试节点和 `tested_by` 关系表示代码中可识别的覆盖关系，不表示本次运行了业务测试。

解析出的 3,270 条导入中有 1 条自身引用；图谱保留其余 3,269 条。80 个独立节点尚无关系，仍保留在图谱中并列入校验说明，未为消除警告而推断连接。

默认忽略依赖、构建产物等内容，另通过 [.understandignore](.understandignore) 排除 5 个二进制设计/图片素材（`*.webp`、`*.psd`、`*.ai`）以及 `.ua/` 生成目录。`CLAUDE.md` 是 `AGENTS.md` 的兼容软链接，由扫描器跳过。

部分非代码格式没有专用结构解析器，已通过阅读源码补充文件含义；Python 类方法由技能列出方法名，再按源码定位精确范围。详细限制与数量见 [analysis-notes.json](analysis-notes.json)。对于动态加载、反射、运行期依赖和外部服务，静态图谱不能保证穷尽所有调用关系。

## 复核与更新

在仓库根目录运行，不需要安装股票分析系统的依赖：

```sh
python .ua/validate.py
```

该检查核对文件覆盖、节点与边引用、导入关系、架构层归属、源码行号、导览与讲解锚点、指纹覆盖和提交基线。本次生成还使用了技能的确定性校验与官方 core schema 校验。

源码更新后，可在安装技能的环境中执行 `/understand . --language zh` 进行增量更新，或使用 `/understand . --full --language zh` 重建。当前 [config.json](config.json) 关闭提交时自动更新，以便显式审阅和提交图谱快照。分析临时文件已由本目录的 `.gitignore` 排除。
