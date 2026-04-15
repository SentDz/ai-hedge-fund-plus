# AI Hedge Fund Web 应用中文说明

`app/` 目录包含本项目的 Web 应用，分为：

- `backend/`：FastAPI 后端
- `frontend/`：React + Vite 前端

## 快速启动

在 `app/` 目录执行：

```bash
./run.sh
```

脚本会自动完成：

- 检查 Node.js、Python、Poetry 是否安装
- 安装前后端依赖
- 启动前后端服务
- 打开浏览器访问应用

默认地址：

- 前端：http://localhost:5173
- 后端：http://localhost:8000
- API 文档：http://localhost:8000/docs

## 手动启动

### 后端

在项目根目录安装依赖后，执行：

```bash
poetry run uvicorn app.backend.main:app --reload
```

### 前端

```bash
cd app/frontend
npm install
npm run dev
```

## 主要功能

- 用 React Flow 可视化搭建分析流程
- 选择股票输入或组合输入
- 为不同 Agent 指定模型
- 实时查看分析进度和结果
- 执行回测并查看绩效指标
- 保存流程、复制流程、删除流程

## 环境变量

请在项目根目录配置 `.env`，常用字段包括：

```bash
OPENAI_API_KEY=your-openai-api-key
GROQ_API_KEY=your-groq-api-key
FINANCIAL_DATASETS_API_KEY=your-financial-datasets-api-key
```

## 说明

本项目目前更适合作为本地研究工具和演示项目，不建议直接用于生产级交易场景。
