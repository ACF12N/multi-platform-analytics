# 面向多平台经营的电商商家智能数据分析系统

本科毕业设计（2027届）配套系统。面向淘宝、京东、拼多多、抖音多平台经营的中小商家，
基于大模型 + NL2SQL + 智能体，用自然语言直接查询自建多平台数据仓库并生成图表。

- 题目：面向多平台经营的电商商家的智能数据分析系统设计与实现
- 技术栈：Python 3.12 / FastAPI / LangChain / MySQL / Vue3 + ECharts（前端另建）
- 数据：自建多平台电商交易数据集（四平台、星型8表）+ Olist 公开数据集对照

## 目录结构

```
backend/
├── .env.example      # 配置模板（复制为 .env 后填真实值）
├── requirements.txt  # 依赖清单
├── run.py            # 本地启动入口
├── app/
│   ├── main.py       # FastAPI 应用工厂
│   └── routers/
│       └── health.py # GET /health 健康检查
└── .venv/            # Python 3.12 虚拟环境（git忽略）
```

## 快速开始

```powershell
cd backend
# 1. 创建环境（已建好则跳过）
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. 配置
copy .env.example .env   # 填入 DeepSeek Key 等真实值

# 3. 启动
.venv\Scripts\python.exe run.py
# 访问 http://127.0.0.1:8000/health 应返回 {"code":0,"msg":"ok"}
```

## 开发里程碑（对应论文进度）

| 阶段 | 内容 | 论文对应 |
|------|------|----------|
| S1 脚手架 | 环境、骨架、health 自检 | — |
| S2 数据层 | 四平台数据仓库建库 + 平台维度 | 第3章数据库设计 |
| S3 SQL守卫 | 单语句/黑名单/LIMIT + pytest | 第6章测试 |
| S4 智能体 | 提示词、工具调用、多轮记忆 | 第4/5章 |
| S5 SSE+图表 | 流式输出、结构化图表规格 | 第5章 |
| S6 前端 | Vue3 + ECharts 问数界面 | 第5章 |
