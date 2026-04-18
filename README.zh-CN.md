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

- A 股 K 线默认使用 `AkShare`，用户无需额外注册第三方源
- 日线、周线、月线使用 `stock_zh_a_hist`
- 分钟线（`1m`、`5m`、`15m`、`30m`、`60m`）使用 `stock_zh_a_hist_min_em`
- `/market/kline` 仍然只接受批准的数据源，不会静默切换到未批准来源

## 免责声明

本项目仅供教育和研究使用，不适合真实交易环境。使用本项目造成的任何损失由使用者自行承担。
