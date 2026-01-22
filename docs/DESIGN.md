# 功能设计文档

## 1. 系统架构

```
+------------------------------------------------------------------+
|                     用户界面层 (Vue3)                             |
| +----------------+ +----------------+ +------------------------+  |
| |  图源编辑器    | |  流程编排器    | |   仿真结果播放器       |  |
| |  (Konva)       | |  (LogicFlow)   | |   (Konva + ECharts)    |  |
| +----------------+ +----------------+ +------------------------+  |
+------------------------------------------------------------------+
                              | HTTP 轮询
                              v
+------------------------------------------------------------------+
|                     后端 API 层 (FastAPI)                         |
| +----------------+ +----------------+ +------------------------+  |
| |  图源管理 API  | |  场景管理 API  | |  仿真控制/结果 API     |  |
| +----------------+ +----------------+ +------------------------+  |
+------------------------------------------------------------------+
                              |
                              v
+------------------------------------------------------------------+
|                 场景工作空间 (Workspace)                           |
|   data/workspaces/{scene_id}/  (独立工程，可修改)                  |
+------------------------------------------------------------------+
                              |
                              v
+------------------------------------------------------------------+
|                 仿真核心模板 (本地子项目)                           |
|        packages/simulation-core/  (克隆源)                         |
+------------------------------------------------------------------+
                              |
                              v
+------------------------------------------------------------------+
|                     数据存储层 (SQLite + JSON)                    |
| +----------------+ +----------------+ +------------------------+  |
| |  图源配置      | |  场景配置      | |  仿真结果              |  |
| |  (.json)       | |  (.json)       | |  (每小时JSON+实体时间线)|  |
| +----------------+ +----------------+ +------------------------+  |
+------------------------------------------------------------------+
```

---

## 2. 技术栈

### 2.1 前端
| 技术 | 版本 | 用途 |
|------|------|------|
| Vue 3 | 3.4.x | 前端框架 |
| TypeScript | 5.3.x | 类型安全 |
| Pinia | 2.1.x | 状态管理 |
| Vue Router | 4.2.x | 路由管理 |
| Element Plus | 2.5.x | UI 组件库 |
| Konva | 9.3.x | 2D 画布渲染 |
| vue-konva | 3.0.x | Konva Vue 封装 |
| LogicFlow | 1.2.x | 流程图编排 |
| ECharts | 5.4.x | 数据可视化 |
| Axios | 1.6.x | HTTP 客户端 |

### 2.2 后端
| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.10+ | 运行环境 |
| FastAPI | 0.109.x | Web 框架 |
| SQLAlchemy | 2.0.x | ORM |
| aiosqlite | 0.19.x | 异步 SQLite |
| Pydantic | 2.x | 数据验证 |
| uvicorn | 0.27.x | ASGI 服务器 |

### 2.3 仿真引擎
| 模块 | 功能 |
|------|------|
| SimulationEngine | 主循环、生命周期管理 |
| EventQueue | 事件队列（优先级堆） |
| TimeManager | 仿真时间管理 |
| Context | 仿真上下文（组件引用、共享状态） |
| ResultWriter | 结果写入（帧/小时/实体时间线） |

---

## 3. 仿真核心模板与场景工作空间

### 3.1 模板工程 (packages/simulation-core)

- 作为本地子项目保存仿真核心代码
- 仅作为克隆源，不直接被运行
- 由后端在创建场景时复制到工作空间

### 3.2 场景工作空间 (data/workspaces/{scene_id})

- 每个场景独立工程
- 用户可修改组件、添加插件，互不影响
- 打包时直接压缩该工作空间

**工作空间结构**:
```
data/workspaces/scene_001/
├── simulation_core/
│   ├── engine/
│   ├── components/
│   ├── entities/
│   └── utils/
├── plugins/
├── config/
│   ├── scenario.json
│   ├── image_source.json
│   └── components.json
├── data/
│   ├── uploads/
│   └── results/
├── main.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── run.bat
├── run.sh
└── README.md
```

---

## 4. 仿真引擎规格

### 4.1 时间推进机制

```python
class SimulationEngine:
    def run(self, duration_seconds=86400):
        self.on_init()      # 初始化所有智能体
        self.on_start()     # 启动仿真
        
        for sim_time in range(duration_seconds):
            self.current_time = sim_time
            self.process_events(sim_time)
            for agent in self.agents:
                agent.on_update(sim_time)
            self.record_state(sim_time)
            if sim_time % 3600 == 0:
                self.save_hourly_result(sim_time // 3600)
        
        self.on_end()
        self.on_destroy()
```

### 4.2 智能体生命周期

| 阶段 | 方法 | 触发时机 | 说明 |
|------|------|----------|------|
| 初始化 | onInit() | 仿真开始前 | 加载配置、初始化状态 |
| 启动 | onStart() | 仿真开始时 | 首次执行逻辑 |
| 更新 | onUpdate(time) | 每秒调用 | 核心逻辑执行 |
| 结束 | onEnd() | 仿真结束时 | 结果汇总 |
| 销毁 | onDestroy() | 清理时 | 释放资源 |

### 4.3 组件间动态通信

```python
class AircraftGenerator:
    def on_update(self, time):
        runway_pos = self.context.get("runway_coord_1").get_position("05R")
        self.context.get("pathfinder_1").set_target(aircraft, runway_pos)
```

---

## 5. 数据模型

### 5.1 数据库表

```sql
CREATE TABLE image_sources (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    background_image TEXT,
    config JSON,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE scenarios (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    image_source_id TEXT,
    config JSON,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE simulations (
    id TEXT PRIMARY KEY,
    scenario_id TEXT NOT NULL,
    status TEXT,
    progress REAL,
    duration INTEGER,
    result_path TEXT,
    error_message TEXT,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    created_at TIMESTAMP
);
```

### 5.2 配置结构

**图源配置 (ImageSourceConfig)**:
```typescript
interface ImageSourceConfig {
  width: number;
  height: number;
  scale: number;
  resources: ResourceItem[];
  paths: PathItem[];
}

interface ResourceItem {
  id: string;
  type: 'runway' | 'runway_head' | 'stand' | 'gate';
  name: string;
  position: { x: number; y: number };
  properties: Record<string, any>;
}
```

**场景配置 (ScenarioConfig)**:
```typescript
interface ScenarioConfig {
  imageSourceId?: string;
  components: ScenarioComponent[];
  simulationDuration: number;
  stepSize: number;
}

interface ScenarioComponent {
  id: string;
  type: string;
  name: string;
  position: { x: number; y: number };
  properties: Record<string, any>;
  connections: Connection[];
}

interface Connection {
  output: string;
  target: string;
  input: string;
}
```

---

## 6. 仿真结果存储格式

### 6.1 目录结构

```
simulation_results/
├── scene_xxx_20250310_120000/
│   ├── metadata.json
│   ├── hourly/
│   ├── entities/
│   ├── statistics.json
│   └── simulation.log
```

### 6.2 每小时结果 JSON 结构

```json
{
  "hour": 0,
  "timeRange": { "start": 0, "end": 3599 },
  "frames": [
    {
      "time": 0,
      "entities": [
        {
          "id": "aircraft_001",
          "type": "aircraft",
          "flightNo": "MU9962",
          "position": {"x": 150.5, "y": 320.2},
          "state": "taxiing",
          "heading": 45.0
        }
      ],
      "events": [
        {
          "type": "aircraft_created",
          "entityId": "aircraft_001",
          "data": {"flightNo": "MU9962", "runway": "05R"}
        }
      ]
    }
  ],
  "statistics": {
    "totalArrivals": 15,
    "totalDepartures": 12,
    "avgTaxiTime": 480
  }
}
```

### 6.3 实体时间线 JSON 结构

```json
{
  "entityId": "aircraft_B6429",
  "aircraftNo": "B6429",
  "timeline": [
    {
      "time": 4080,
      "simTime": "2025-03-10 01:08:00",
      "event": "created",
      "state": "arriving",
      "flightNo": "MU9962",
      "position": {"x": 100, "y": 200},
      "data": {"runway": "05R", "gate": "502"}
    }
  ],
  "summary": {
    "totalFlights": 2,
    "flights": ["MU9962", "TV6071"],
    "totalTaxiTime": 600,
    "totalParkTime": 18900
  }
}
```

---

## 7. API 设计

### 7.1 场景创建与工作空间

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/scenarios | 创建场景并克隆工作空间 |
| GET | /api/scenarios/{id}/workspace | 获取工作空间信息 |

### 7.2 打包下载

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/scenarios/{id}/package | 触发打包 |
| GET | /api/scenarios/{id}/package/status | 获取打包状态 |
| GET | /api/scenarios/{id}/package/download | 下载打包文件 |

### 7.3 其他 API

- 图源管理 API
- 场景管理 API
- 仿真控制/结果 API
- 上传 API

---

## 8. UI 主题与布局

### 8.1 主题系统

- 使用 CSS 变量定义主题色板
- 支持明暗切换 (data-theme)
- 默认明亮主题，深色主题为科技感/赛博朋克/航空蓝

### 8.2 视觉风格

- 航空蓝主色调 (#00d4ff)
- 深色背景 (#0a0e17)
- 霓虹蓝高亮与发光边框
- 卡片式布局，支持列表视图切换

---

## 9. 目录结构

```
simulationPython/
├── packages/
│   └── simulation-core/           # 仿真核心模板
├── data/
│   └── workspaces/                # 场景独立工程
├── backend/
├── frontend/
├── docs/
└── ...
```
