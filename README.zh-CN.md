# AI Hedge Fund 中文说明

这是一个用于教学和研究的多智能体 AI 投研项目。它通过多个投资风格不同的分析师 Agent、风险管理 Agent 和组合管理 Agent，生成股票分析结果、交易建议与回测结果。

注意：

- 本项目仅用于学习和研究
- 不会真实下单
- 不构成任何投资建议

## 项目结构

- `src/`：Python 核心引擎，负责 Agent 编排、金融数据读取、LLM 调用、风险控制和回测
- `app/backend/`：FastAPI 后端，提供 Web API、流式执行、流程持久化和 API Key 管理
- `app/frontend/`：React Flow 前端，可视化搭建分析流程并查看执行结果
- `tests/`：缓存、限流、回测模块等测试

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

3. 在 `.env` 中配置至少一组 LLM Key 和金融数据 Key，例如：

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

启动后默认访问：

- 前端：http://localhost:5173
- 后端：http://localhost:8000
- API 文档：http://localhost:8000/docs

更详细的 Web 使用说明请看 [app/README.zh-CN.md](./app/README.zh-CN.md)。

## 主要能力

- 多分析师 Agent 协同分析股票
- 支持不同 LLM 提供商与 Ollama 本地模型
- 支持可视化拖拽编排分析流程
- 支持组合输入、股票输入、单次分析与回测
- 支持保存流程、保存运行结果和导出 JSON

## 架构说明

如果你想先理解代码结构，再继续开发，建议阅读：

- [docs/architecture.md](./docs/architecture.md)

## 免责声明

本项目仅供教育和研究使用，不适合真实交易环境。使用本项目造成的任何损失由使用者自行承担。
