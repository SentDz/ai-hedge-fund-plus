# AI Hedge Fund 中文说明

这是一个用于教学和研究的多智能体 AI 投研项目。系统通过多个分析师 Agent、风控 Agent 和组合管理 Agent 协同生成股票分析、交易建议和回测结果。

注意：

- 仅用于学习和研究
- 不会真实下单
- 不构成任何投资建议

## 项目结构

- `src/`：Python 核心引擎，负责 Agent 编排、金融数据读取、LLM 调用、风控和回测
- `app/backend/`：FastAPI 后端，提供 Web API、流式执行和持久化能力
- `app/frontend/`：React 前端，用于可视化搭建分析流程和查看执行结果
- `tests/`：后端与前端测试

## 安装

1. 克隆仓库

```bash
git clone https://github.com/virattt/ai-hedge-fund.git
cd ai-hedge-fund
```

2. 创建环境变量文件

```bash
cp .env.example .env
```

3. 在 `.env` 中至少配置一组 LLM Key 和需要的数据源 Key，例如：

```bash
OPENAI_API_KEY=your-openai-api-key
FINANCIAL_DATASETS_API_KEY=your-financial-datasets-api-key
TUSHARE_TOKEN=your-tushare-token
```

4. 安装依赖

```bash
poetry install
```

## 运行方式

### 命令行单次分析

```bash
poetry run python src/main.py --ticker AAPL,MSFT,NVDA
```

### 命令行回测

```bash
poetry run python src/backtester.py --ticker AAPL,MSFT,NVDA
```

### Web 应用

进入 `app/` 目录后运行：

```bash
./run.sh
```

默认地址：

- 前端：`http://localhost:5173`
- 后端：`http://localhost:8000`
- API 文档：`http://localhost:8000/docs`

## 中国市场数据支持

这个分支补充了一套面向 A 股的市场数据层，并把它接入到了 Web 应用和部分回测链路中。

- 自动归一化中国股票代码，例如 `600519`、`600519.SH`、`600519.SS`
- `GET /market/stock-search?query=600519` 用于搜索 A 股证券
- `GET /market/kline?symbol=600519.SH&start_date=2024-01-01&end_date=2024-03-31` 返回 K 线数据
- `GET /market/realtime-quotes?symbols=600519.SH,000001.SZ` 返回实时快照

## K-line 数据源策略

- 生产主源只允许 `Tushare Pro`
- 禁止 `AkShare`、`BaoStock` 直接作为生产 K 线渲染源
- 日线原始行情使用 `daily`
- 日线复权行情使用 `pro_bar`
- 周线和月线复权使用 `stk_week_month_adj`
- 历史分钟线使用 `stk_mins`
- 当日实时分钟线使用 `rt_min_daily`
- 当 `TUSHARE_TOKEN` 缺失或主源失败时，`/market/kline` 会直接返回错误，不会静默切换到抓取源

## 免责声明

本项目仅供教育和研究使用，不适合真实交易环境。使用本项目造成的任何损失由使用者自行承担。
