# 项目架构文档

## 1. 项目目录

```
.
├── backend/                     # FastAPI 后端
│   ├── app/
│   │   ├── api/                 # API 路由
│   │   ├── database/            # 数据库与模型
│   │   ├── models/              # Pydantic Schema
│   │   ├── services/            # 业务服务
│   │   └── main.py              # 服务入口
├── frontend/                    # Vue 3 前端
│   └── src/
│       ├── views/               # 页面
│       ├── stores/              # Pinia 状态
│       ├── api/                 # API 封装
│       └── assets/styles/       # 全局样式
├── packages/
│   └── simulation-core/         # 仿真核心模板
│       └── simulation_core/
│           ├── engine/          # 引擎与调度
│           ├── components/      # 内置组件
│           ├── entities/        # 实体
│           └── utils/           # 结果写入等工具
├── data/
│   ├── workspaces/              # 场景工作空间
│   ├── uploads/                 # 上传文件
│   ├── results/                 # 仿真结果
│   └── packages/                # 打包文件
├── config/                      # 组件配置
└── docs/                        # 需求/设计文档
```

## 2. 技术选型

- 前端: Vue 3 + Vite + TypeScript, Element Plus, Pinia, Konva, LogicFlow, ECharts
- 后端: Python 3.10+, FastAPI, SQLAlchemy, SQLite, Pydantic
- 仿真核心: Python 异步离散事件引擎
- 打包: zip + Dockerfile + 脚本

## 3. 技术架构

- 前后端分离: 前端负责可视化编辑与播放，后端提供 API 与任务调度
- 配置驱动: 场景与图源配置通过 JSON 驱动引擎运行
- 工作空间隔离: 每个场景复制仿真核心模板为独立工程
- 异步任务: 仿真与打包采用后台任务执行，状态可查询

## 4. 整体架构

- 配置层: 图源管理与场景编排（前端）
- 服务层: API、状态管理、打包、仿真调度（后端）
- 引擎层: SimulationEngine + 组件/实体执行
- 结果层: 结果写入与播放（帧、实体时间线、统计）

## 5. 功能架构

- 图源管理: 底图上传、资源点位、路径配置
- 场景编排: 组件拖拽、参数配置、连线定义
- 仿真执行: 启动/暂停/恢复/停止、进度跟踪
- 仿真播放: 帧回放、时间线、统计展示
- 打包部署: 工作空间压缩、下载、离线运行

## 6. 功能业务流

1. 图源创建与配置（资源/路径）
2. 场景创建并关联图源
3. 组件编排与参数配置
4. 启动仿真任务
5. 回放结果并导出分析
6. 打包下载并离线运行

## 7. 仿真业务流

1. 加载场景配置与图源配置
2. 初始化组件与实体
3. 进入时间步循环
4. 组件处理事件/状态更新
5. 实体移动与状态变更
6. 结果写入（帧/实体/统计）
7. 结束并输出结果
