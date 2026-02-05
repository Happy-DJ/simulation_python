# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

数字孪生离散事件仿真平台 - 配置驱动的可视化仿真编排系统。支持拖拽式场景构建、动态组件管理、一键打包独立应用。

## 开发命令

### 后端 (项目根目录)
```bash
pip install -r requirements.txt
uvicorn backend.app.main:app --reload  # 端口 8000
```

### 前端 (frontend/ 目录)
```bash
pnpm install
pnpm dev      # 端口 3000
pnpm build    # 生产构建 (vue-tsc && vite build)
pnpm lint     # eslint --ext .ts,.vue src
```

### 仿真核心 (场景工作空间)
```bash
cd data/workspaces/{scenario_id}
pip install -r requirements.txt
python main.py
```

## 架构概览

```
backend/app/
├── api/           # FastAPI 路由 (scenario.py, simulation.py, component.py, image_source.py)
├── database/      # SQLAlchemy 异步模型 (sqlite.py)
├── models/        # Pydantic 校验模型 (schemas.py)
├── services/      # 业务逻辑层
└── config.py      # Pydantic Settings 配置

frontend/src/
├── api/           # Axios 封装 (统一 API 入口)
├── components/    # 通用组件
├── stores/        # Pinia 状态管理
├── types/         # TypeScript 共享类型 (index.ts)
└── views/         # 页面组件 (SimulationView, ImageSourceView 等)

packages/simulation-core/simulation_core/
├── engine/        # 仿真引擎 (SimulationEngine, EventQueue)
├── components/    # 基础组件 (继承 BaseComponent)
├── entities/      # 实体类
└── utils/         # 工具类 (ResultWriter)

data/
├── workspaces/    # 场景工作空间 ({scenario_id}/)
├── uploads/       # 上传文件
└── results/       # 仿真结果
```

## 技术栈

- **后端**: FastAPI 0.109 + SQLAlchemy 2.0 (异步) + Pydantic 2.5 + aiosqlite
- **前端**: Vue 3.4 + TypeScript + Vite 5 + Element Plus + Pinia
- **可视化**: LogicFlow (流程编排) + vue-konva (白板画布) + ECharts
- **仿真核心**: Python asyncio 异步引擎

## 编码规范要点

### Python
- 导入顺序: 标准库 → 第三方库 → 本地库 (绝对导入)
- 路径处理: 必须使用 `pathlib.Path`
- 异步: 数据库/文件 I/O 必须 async/await
- JSON: `ensure_ascii=False, indent=2`, UTF-8 编码
- 错误处理: 使用 `HTTPException` 附带清晰状态码

### Vue/TypeScript
- 组件结构: `<template>` → `<script setup lang="ts">` → `<style scoped lang="scss">`
- 严格模式: 禁止 `any` 和 `@ts-ignore`
- API 调用: 必须通过 `@/api` 封装，禁止直接使用 axios
- 图标: 优先使用 lucide-vue-next

### 仿真核心
- 组件必须继承 `BaseComponent`，实现生命周期钩子: `on_init/on_start/on_update/on_end/on_destroy`
- 实体销毁时必须调用 `on_destroy` 并写入时序数据

## 项目约定

- 场景工作空间: `data/workspaces/{scenario_id}/`
- 仿真核心模板: `packages/simulation-core/simulation_core/`
- 配置文件 JSON: `indent=2` 格式化
- 设计哲学: Less is More - 仅实现必需功能，拒绝过度封装
