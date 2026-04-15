# AI Hedge Fund 架构说明

## 1. 文档目标

本文基于当前仓库代码，对项目的整体架构、模块职责、核心执行链路、数据流、持久化方式和测试覆盖做一次面向工程实现的说明。

这个项目本质上不是“自动交易系统”，而是一个用于研究和演示的多 Agent 投资分析与回测平台，包含两条主线：

- `src/` 下的 Python 核心引擎：负责 Agent 编排、金融数据读取、LLM 调用、风险控制、组合决策和回测。
- `app/` 下的 Web 应用：负责用 React Flow 组装策略流程、调用 FastAPI 后端执行分析/回测、保存流程和展示输出。

## 2. 项目定位与总体结构

从代码实现看，项目是一个“共享核心域模型 + 多入口运行方式”的架构：

- CLI 模式：固定工作流，适合命令行直接运行分析或回测。
- Web 模式：用户在前端拖拽流程图，后端把流程图翻译成 LangGraph 工作流再执行。
- 回测模式：使用历史日期循环调用分析引擎，再通过独立的组合/交易逻辑结算表现。

### 2.1 总体架构图

```mermaid
flowchart LR
    A[React + Vite + React Flow] --> B[FastAPI Backend]
    B --> C[LangGraph Workflow]
    C --> D[Agents]
    D --> E[Financial Datasets API]
    D --> F[LLM Providers / Ollama]
    B --> G[(SQLite)]
    B --> H[outputs/*.json]
    I[CLI] --> C
    J[Backtest Engine] --> C
```

### 2.2 目录分层

| 目录 | 作用 |
| --- | --- |
| `src/agents` | 各类分析 Agent、风险管理 Agent、组合管理 Agent |
| `src/graph` | LangGraph 状态定义 |
| `src/tools` | 外部金融数据 API 访问 |
| `src/data` | API 返回数据模型与内存缓存 |
| `src/llm` | LLM 模型清单与 Provider 适配 |
| `src/backtesting` | 新版模块化回测引擎 |
| `src/main.py` | CLI 单次分析入口 |
| `src/backtester.py` | CLI 回测入口 |
| `app/backend` | FastAPI 后端、SSE、流程持久化、API key 管理、Ollama 管理 |
| `app/frontend` | React Flow 前端编辑器、运行状态展示、流程保存与加载 |
| `tests` | 缓存、限流、回测组件与回测集成测试 |

## 3. 核心设计思想

### 3.1 共享核心，入口分离

项目最核心的业务逻辑都在 `src/` 下：

- Agent 计算逻辑
- 风险控制逻辑
- 组合决策逻辑
- 金融数据访问
- LLM 选择与调用

CLI 和 Web 只是两种不同的“编排入口”：

- CLI 在 `src/main.py` 中构造一个固定拓扑：`start -> analysts -> risk_manager -> portfolio_manager -> END`
- Web 在 `app/backend/services/graph.py` 中根据前端传入的 React Flow 节点/边动态构图

### 3.2 UI 节点与执行节点分离

这是整个项目最容易误解的地方。

前端存在几类节点：

- 输入节点：`Stock Input`、`Portfolio Input`
- 分析节点：各个 analyst agent
- 输出节点：`JSON Output`、报告节点
- 组合节点：`Portfolio Manager`

但后端真正参与 LangGraph 执行的节点只有：

- `ANALYST_CONFIG` 中登记过的 analyst
- `portfolio_manager`
- 自动插入的 `risk_management_agent`

也就是说：

- 输入节点只负责在前端收集参数和截取可达子图，不参与后端执行。
- 输出节点只负责展示结果，不参与后端执行。
- Web 模式下风险管理节点并不是前端显式拖出来的，而是后端在构图时自动补入。

## 4. 核心运行链路

### 4.1 CLI 单次分析链路

入口：`src/main.py`

执行步骤：

1. 解析 CLI 参数，得到股票、日期、分析师列表、模型信息、资金信息。
2. 初始化组合快照 `portfolio`。
3. 通过 `create_workflow()` 构造 LangGraph。
4. 用 `AgentState` 作为初始状态执行工作流。
5. analyst 将各自信号写入 `state["data"]["analyst_signals"]`。
6. 风险管理 Agent 基于价格、波动率、相关性计算剩余仓位上限。
7. 组合管理 Agent 汇总信号，在约束下调用 LLM 输出最终交易决策。

链路图：

```mermaid
flowchart LR
    A[CLI Inputs] --> B[src/main.py]
    B --> C[Selected Analysts]
    C --> D[Risk Management Agent]
    D --> E[Portfolio Manager]
    E --> F[Final Decisions JSON]
```

### 4.2 Web 单次分析链路

前端入口主要是：

- `app/frontend/src/nodes/components/stock-analyzer-node.tsx`
- `app/frontend/src/nodes/components/portfolio-start-node.tsx`

执行步骤：

1. 输入节点从当前 React Flow 画布出发，做一次 DFS，只保留从输入节点可达的子图。
2. 前端把“可达 agent 节点 + 边 + agent 模型配置 + 输入参数”发给后端 `/hedge-fund/run`。
3. 后端在 `app/backend/routes/hedge_fund.py` 中创建组合对象。
4. 后端在 `app/backend/services/graph.py` 中把 React Flow 图翻译成 LangGraph。
5. 执行期间通过全局 `progress` 对象发出进度事件，后端把事件封装成 SSE。
6. 前端手动解析 SSE 流，并把执行状态写入 `NodeContext`。
7. 完成后把 `decisions / analyst_signals / current_prices` 写入输出节点状态。

### 4.2.1 Web 图编排的关键特性

- 支持同一种 analyst 节点出现多次。前端会给节点 ID 附加 6 位随机后缀，后端通过 `extract_base_agent_key()` 还原基础类型。
- 每个 `portfolio_manager_xxx` 节点都会被自动配一个对应的 `risk_management_agent_xxx`。
- 如果前端直接把 analyst 连到 portfolio manager，后端会自动改写为 `analyst -> risk_manager -> portfolio_manager`。

这意味着 Web 图编辑器实际上提供的是“半自由编排”：

- analyst 间可以按图连接
- 组合管理前必须经过风险管理
- 输入/输出节点只在 UI 层生效

### 4.3 回测链路

项目里同时存在两套回测实现：

- Web 回测：`app/backend/services/backtest_service.py`
- CLI / 新版模块化回测：`src/backtesting/engine.py`

共同思想都是：

1. 预取历史数据。
2. 按交易日遍历时间区间。
3. 在每个交易日构造一个回看窗口。
4. 调用分析引擎生成当日决策。
5. 执行交易并更新持仓、现金、保证金、已实现盈亏。
6. 计算净值、风险指标、暴露指标和汇总输出。

### 4.3.1 为什么有两套回测代码

这是当前架构的一个明显特征：

- `src/backtesting/` 是已经抽象出的新模块化引擎，按 `controller / trader / portfolio / metrics / valuation / output` 分层。
- `app/backend/services/backtest_service.py` 仍然保留了一套面向 Web 流式回测的独立实现，没有完全复用 `src/backtesting/`。

这说明项目正处于演进过程里，回测域模型已经开始抽象，但还没有完全收敛到单一实现。

## 5. 状态模型与数据流

### 5.1 AgentState

LangGraph 的共享状态定义在 `src/graph/state.py`：

- `messages`：LangChain 消息序列，采用追加合并
- `data`：运行中的业务数据字典，采用浅合并
- `metadata`：模型、调试和请求上下文，采用浅合并

其中 `data` 里最关键的字段包括：

- `tickers`
- `portfolio`
- `start_date`
- `end_date`
- `analyst_signals`
- `current_prices`（由组合管理阶段补充）

### 5.2 典型数据流

```mermaid
flowchart LR
    A[Input Params] --> B[state.data]
    B --> C[Analyst Agents]
    C --> D[state.data.analyst_signals]
    D --> E[Risk Management]
    E --> F[Position Limits / Prices]
    F --> G[Portfolio Manager]
    G --> H[Final Decisions]
```

### 5.3 进度流

进度系统由 `src/utils/progress.py` 中的全局单例 `progress` 管理：

- CLI 模式：直接在终端用 Rich 实时显示
- Web 模式：把更新事件转成 SSE 发给前端

这个设计很直接，但它是“进程内全局状态”，对并发请求天然不隔离，后文会单独说明风险。

## 6. Agent 层设计

### 6.1 Agent 分类

从实现方式看，Agent 大体分三类。

### 6.1.1 规则/指标型 Agent

代表：

- `fundamentals.py`
- `valuation.py`
- `technicals.py`
- `growth_agent.py`
- `sentiment.py`
- `news_sentiment.py`

特点：

- 直接读取金融数据
- 用一组规则、公式或指标组合计算信号
- 输出统一结构：`signal + confidence + reasoning`
- 部分 Agent 会局部借助 LLM，但核心框架仍是规则驱动

### 6.1.2 Persona 型 Agent

代表：

- `warren_buffett.py`
- `charlie_munger.py`
- `michael_burry.py`
- `cathie_wood.py`
- `peter_lynch.py`
- 其他投资大师 Agent

特点：

- 先做一轮结构化的基础数据分析
- 再把分析结果送入 LLM
- 让 LLM 按特定投资风格输出最终看法

这类 Agent 的核心不是“直接问模型买不买”，而是“先把业务上下文整理成结构化材料，再用 persona prompt 做风格化判断”。

### 6.1.3 汇总型 Agent

- `risk_manager.py`
- `portfolio_manager.py`

这两个 Agent 决定了系统最终行为。

#### 风险管理 Agent

职责：

- 拉取价格数据
- 计算波动率与相关性
- 结合已有持仓计算总资产和暴露
- 为每个 ticker 给出剩余可用仓位上限

#### 组合管理 Agent

职责：

- 收集所有 analyst 信号
- 读取风险管理给出的上限和当前价格
- 先用确定性规则裁剪可执行动作
- 再让 LLM 只在合法动作范围内做最终选择

这使得最终下单阶段是“LLM 决策 + 硬约束保护”的混合模式，而不是完全自由生成。

### 6.2 Agent 输出协议

所有 analyst 最终都会把结果写入：

- `state["data"]["analyst_signals"][agent_id]`

格式基本统一为：

```json
{
  "AAPL": {
    "signal": "bullish",
    "confidence": 82,
    "reasoning": {}
  }
}
```

这层统一协议非常重要，因为：

- 风险管理需要知道当前有哪些 analyst 输出
- 组合管理需要统一读取所有 analyst 的信号
- Web 前端输出面板也依赖这个统一结构渲染

## 7. LLM 适配层

LLM 适配主要分两层：

- `src/llm/models.py`：定义 Provider、模型清单、JSON 模式能力、具体 SDK 初始化
- `src/utils/llm.py`：统一调用入口、重试逻辑、结构化输出适配、默认兜底

### 7.1 Provider 支持

当前代码支持：

- OpenAI
- Anthropic
- Groq
- DeepSeek
- Google
- Ollama
- OpenRouter
- xAI
- GigaChat
- Azure OpenAI

### 7.2 模型选择方式

- CLI：通常选择一个全局模型
- Web：支持为每个 agent 单独指定模型

Web 模式下，请求对象会挂在 `state["metadata"]["request"]` 中，`call_llm()` 会通过 `get_agent_model_config()` 解析某个节点应使用哪一个模型。

这也是为什么前端节点 ID 需要保留唯一后缀。

## 8. 数据访问层

### 8.1 外部数据源

主要金融数据来自 `financialdatasets.ai`，接口包括：

- `prices`
- `financial-metrics`
- `line-items`
- `insider-trades`
- `news`
- `company facts`

统一封装在 `src/tools/api.py`。

### 8.2 缓存策略

`src/data/cache.py` 提供的是进程内内存缓存：

- 价格
- 财务指标
- 行项目
- Insider trades
- 新闻

特点：

- 命中快
- 生命周期跟 Python 进程绑定
- 不持久化
- 不跨进程共享

因此它更像“开发期/单机期的请求减载”，不是生产级缓存层。

### 8.3 数据模型

`src/data/models.py` 用 Pydantic 描述外部 API 返回结构，作用包括：

- 响应解析
- 字段约束
- 统一对象访问方式

这使 Agent 层尽量不直接依赖原始 JSON。

### 8.4 限流与重试

`_make_api_request()` 内置对 `429` 的线性退避：

- 60 秒
- 90 秒
- 120 秒
- ...

项目对这一逻辑写了单元测试，说明这一层是明确关注点。

## 9. Web 应用架构

### 9.1 后端：FastAPI + SSE + SQLite

后端入口是 `app/backend/main.py`，主要职责：

- 初始化 FastAPI
- 配置 CORS
- 启动时检查 Ollama
- 创建数据库表
- 挂载各类业务路由

### 9.1.1 路由分组

| 路由 | 作用 |
| --- | --- |
| `/hedge-fund/*` | 单次运行、回测、agent 列表 |
| `/flows/*` | 流程图保存、查询、更新、删除 |
| `/flows/{id}/runs/*` | 运行记录 |
| `/api-keys/*` | API key 管理 |
| `/language-models/*` | 模型列表 |
| `/ollama/*` | Ollama 状态、启动、下载模型 |
| `/storage/*` | 保存 JSON 输出到 `outputs/` |

### 9.1.2 SSE 事件协议

后端通过以下事件给前端推送状态：

- `start`
- `progress`
- `complete`
- `error`

前端没有使用浏览器原生 `EventSource`，而是用 `fetch + ReadableStream` 手动解析 SSE 文本流。

### 9.2 前端：React Flow 驱动的可视化编排器

前端技术栈：

- React 18
- Vite
- TypeScript
- `@xyflow/react`
- Radix UI / shadcn 风格组件

页面不是传统多页路由，而是一个工作台式单页面应用：

- 左侧：流程列表
- 中央：Tab + Flow 画布
- 右侧：组件库
- 底部：输出面板

### 9.3 前端状态分层

这是前端设计里最有价值的部分。

### 9.3.1 FlowContext

职责：

- 当前 flow 的加载、保存、创建
- React Flow 实例访问
- 节点/边/视口持久化

### 9.3.2 use-node-state

职责：

- 保存“节点内部配置状态”
- 按 flow 隔离
- 典型内容：ticker、日期、初始资金、运行模式等

它解决的是“节点配置持久化”问题。

### 9.3.3 NodeContext

职责：

- 保存“运行时状态”
- 按 flow 隔离
- 典型内容：节点执行状态、消息历史、输出结果、每节点模型选择

它解决的是“执行态与输出态”问题。

### 9.3.4 FlowConnectionManager

职责：

- 维护每个 flow 当前是否正在运行
- 记录 abort controller
- 提供停止运行和陈旧连接恢复能力

### 9.3.5 为什么要拆成三层

因为项目同时面临三种不同生命周期的数据：

- 节点配置：希望随 flow 保存
- 运行状态：希望在一次运行期间实时刷新
- 网络连接状态：希望与请求生命周期绑定

这个拆分是合理的，也让前端图编辑器没有把所有状态塞进 React Flow 节点本身。

## 10. 持久化与存储

### 10.1 SQLite

数据库连接定义在 `app/backend/database/connection.py`，实际文件位置是：

- `app/backend/hedge_fund.db`

这和部分 README / 脚本中的描述并不完全一致，代码应以这里为准。

### 10.2 数据表

### 10.2.1 `hedge_fund_flows`

保存：

- flow 元信息
- React Flow 节点
- React Flow 边
- 视口状态
- 扩展数据

### 10.2.2 `hedge_fund_flow_runs`

保存：

- 某个 flow 的运行记录
- 状态
- request_data
- results
- error_message

### 10.2.3 `hedge_fund_flow_run_cycles`

目标是记录一个 run 中的多次分析周期，结构已经建好，但当前主路径使用并不重。

### 10.2.4 `api_keys`

保存模型和数据源 API key。

需要特别注意：

- 当前代码是明文存储，不是加密存储。
- 模型类注释里虽然写了“生产环境应加密”，但代码没有实现。

### 10.3 Repository 模式

后端对持久化访问做了一层轻量 Repository 封装：

- `FlowRepository`
- `FlowRunRepository`
- `ApiKeyRepository`

这层比较薄，但至少把路由层和 ORM 写操作隔开了。

### 10.4 输出文件

如果前端的 `JSON Output` 节点勾选 `Save to File`，后端会把结果写入：

- `outputs/*.json`

这是一个很轻的导出机制，不参与核心业务流。

## 11. 回测子系统详解

### 11.1 新版模块化回测引擎

`src/backtesting/engine.py` 把回测拆成多个部件：

- `controller.py`：调用 agent 并标准化输出
- `portfolio.py`：组合对象与仓位/保证金状态
- `trader.py`：交易执行
- `valuation.py`：组合估值与暴露计算
- `metrics.py`：绩效指标
- `output.py`：终端输出构建
- `benchmarks.py`：基准比较

这个拆分是当前仓库里最接近“领域模型化”的部分。

### 11.2 Web 回测服务

`app/backend/services/backtest_service.py` 更偏“应用服务”：

- 包含预取数据
- 包含每日循环
- 包含交易执行
- 包含 SSE 友好的增量进度输出

也就是说：

- `src/backtesting/` 更偏复用内核
- `app/backend/services/backtest_service.py` 更偏 Web 交互服务

## 12. 测试覆盖

从 `tests/` 结构看，测试重点集中在后端核心逻辑，而不是前端 UI。

### 12.1 已覆盖内容

- `tests/test_cache.py`
  - 内存缓存的读写和去重
- `tests/test_api_rate_limiting.py`
  - 外部 API 的 429 重试策略
- `tests/backtesting/*.py`
  - 组合、估值、执行、控制器、指标等模块化回测逻辑
- `tests/backtesting/integration/*.py`
  - 多头、空头、多空混合等集成场景

### 12.2 覆盖较弱的区域

- FastAPI 路由级测试较少
- Web 前端组件和状态管理几乎没有自动化测试
- 多请求并发下的全局状态冲突没有明显测试

## 13. 当前架构特点与风险

### 13.1 优点

- 核心分析逻辑集中在 `src/`，CLI 和 Web 复用度高。
- Agent 输出协议统一，便于新增 analyst。
- 前端把“配置状态”和“运行状态”分开处理，结构清晰。
- Web 支持可视化编排，并允许每个 agent 单独选模型。
- 回测模块已经开始走向领域化拆分。

### 13.2 当前风险

### 13.2.1 全局单例较多

以下对象都是进程内全局单例或全局共享状态：

- `progress`
- `src.data.cache._cache`
- 前端的 `flowConnectionManager`

这会带来几个后果：

- Web 后端并发请求之间可能互相影响进度展示
- 缓存没有租户隔离
- 全局状态恢复依赖“当前进程没有异常退出”

### 13.2.2 回测实现重复

`BacktestService` 与 `src/backtesting/engine.py` 逻辑存在重叠，后续如果继续演进，容易出现：

- 行为不一致
- Bug 修复只修到一边
- 指标口径分叉

### 13.2.3 建表方式混用

后端启动时执行 `Base.metadata.create_all()`，同时仓库里又维护 Alembic migration。

这不是不能用，但如果没有纪律约束，可能出现：

- 本地 schema 和 migration 脱节
- 某些表结构修改只在一边体现

### 13.2.4 安全能力较弱

- API key 明文存储
- 没有用户体系
- 没有权限隔离
- 没有任务队列
- 没有生产级缓存

这说明当前实现更适合本地研究环境，不适合作为生产交易平台。

## 14. 建议的阅读顺序

如果要继续维护这个项目，推荐按下面顺序读代码：

1. `src/main.py`
2. `src/graph/state.py`
3. `src/utils/analysts.py`
4. `src/agents/risk_manager.py`
5. `src/agents/portfolio_manager.py`
6. `src/utils/llm.py`
7. `src/tools/api.py`
8. `app/backend/services/graph.py`
9. `app/backend/routes/hedge_fund.py`
10. `app/frontend/src/nodes/components/stock-analyzer-node.tsx`
11. `app/frontend/src/hooks/use-flow-connection.ts`
12. `app/frontend/src/contexts/flow-context.tsx`
13. `src/backtesting/engine.py`

## 15. 一句话总结

当前仓库的真实架构可以概括为：

“一个以 Python 多 Agent 分析引擎为核心、以 LangGraph 做执行编排、以 FastAPI + SSE 暴露服务、以 React Flow 作为可视化工作台，并逐步向模块化回测内核收敛的研究型 AI 投资分析平台。”
