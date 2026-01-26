# 项目知识库

生成时间：2026-01-16

## 概览

离散事件仿真平台，包含 FastAPI 后端、Python 仿真核心和 Vue 3 + TypeScript 前端。使用 Konva（地图）、LogicFlow（工作流）和 ECharts（统计）。

## 结构

```
./
├── backend/                 # FastAPI 应用、API、数据模型
├── frontend/                # Vue 3 单页应用
├── packages/simulation-core/ # 仿真核心模板包
├── data/                    # 数据库、上传、结果、工作空间
├── config/                  # 组件配置 JSON
├── docs/                    # 需求/设计/任务
└── scripts/                 # 工具脚本
```

## 查找位置

| 任务            | 位置                                     | 说明                                                   |
| --------------- | ---------------------------------------- | ------------------------------------------------------ |
| 后端 API 路由   | backend/app/api                          | image_source.py, scenario.py, simulation.py, upload.py |
| 数据库模型/引擎 | backend/app/database                     | sqlite.py 定义模型和会话                               |
| Schemas         | backend/app/models/schemas.py            | API I/O 的 Pydantic 模型                               |
| 仿真核心        | packages/simulation-core/simulation_core | engine/components/entities/utils                       |
| 场景工作空间    | data/workspaces                          | 按场景克隆的项目                                       |
| 前端视图        | frontend/src/views                       | ImageSourceView, ScenarioView, SimulationView          |
| 前端状态管理    | frontend/src/stores                      | API 的 Pinia 存储                                      |

## 构建 / 检查 / 测试命令

### 前端 (frontend/)

- 开发：`npm run dev`（或本地使用 pnpm 时的 `pnpm dev`），端口3000
- 构建：`npm run build`
- 预览：`npm run preview`
- 检查：未配置
- 测试：未配置
- 单次测试：不适用（未配置测试运行器）

### 后端 (根目录)

- 安装依赖：`pip install -r requirements.txt`
- 运行 API：`uvicorn backend.app.main:app --reload` 端口8000
- 检查：未配置
- 测试：未配置
- 单次测试：不适用（未配置测试运行器）

## 代码风格指南

### Python（后端 + 仿真核心）

- 导入：标准库 → 第三方 → 本地；保持绝对导入稳定。
- 路径：使用 pathlib.Path 处理文件系统工作。
- 类型：API 契约使用 Pydantic schemas；辅助函数使用 typing。
- 命名：函数/变量用 snake_case，类用 PascalCase，常量用 UPPER_SNAKE。
- 错误：API 错误抛出 HTTPException；包含清晰的详情消息。
- 异步：DB 和 API I/O 使用 async；将长时间运行的工作移出主线程。
- 数据 I/O：写入 JSON 时使用 UTF-8；若需要中文标签则设置 ensure_ascii=False。

### 仿真核心

- 引擎使用异步运行循环；从脚本调用时使用 asyncio.run(...)。
- 组件应通过注册表创建（components/**init**.py）。
- 实体必须调用 on_destroy 并在存在 result_writer 时写入时间线。
- 避免导入时的副作用；优先显式初始化。

### 前端 (Vue 3 + TS)

- 组件：<template> 然后 <script setup lang="ts"> 再 <style>。
- 状态：在 frontend/src/stores 使用 Pinia stores。
- 类型：共享类型保持在 frontend/src/types。
- API：使用 frontend/src/api/index.ts；视图中不直接用 axios。
- 命名：组件用 PascalCase，变量/函数用 camelCase。
- 错误处理：面向用户的错误显示 Element Plus 消息。
- 样式：避免内联样式（平凡布局除外）；优先使用 assets/styles 或 scoped 样式的 SCSS。

## 格式 / 风格

- Python：保持函数专注；避免深度嵌套；守卫子句提前返回。
- TS/JS：避免 any/ts-ignore；保持 store 动作和 API 结果中的类型显式。
- JSON：configs 美化打印（indent=2）。

## 开发约定

- 场景创建现在在 data/workspaces/{scenario_id} 下克隆工作空间。
- 仿真核心模板位于 packages/simulation-core/simulation_core。
- 打包 API 从工作空间构建 ZIP 并提供下载。

## 已知缺口

- 未配置检查/测试工具（前端或后端）。
- 子目录中没有 AGENTS.md；仅在根目录存在。

## 注意 / 注意事项

- 根目录的 README 名为 REAMDE.md（拼写错误）。不要假设 README.md 存在。
- 后端配置在导入时自动在 data/ 下创建目录。
- basedpyright LSP 未安装；除非安装，lsp_diagnostics 将失败。
