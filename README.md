# 数字孪生仿真平台

## 一、系统架构设计（核心：配置驱动 + 可视化编排）

### 1. 整体架构（分层设计）

```mermaid
graph TD
    A[用户界面层] -->|拖拽/编排| B[配置管理层]
    B -->|用户管理| B1[仿真场景层]
    B1 -->|动态加载| C[仿真引擎层]
    C -->|场景资源加载| C1[场景资源库]
    C -->|执行| D[基础组件库]
    D -->|扩展| E[自定义组件]
    B1 -->|打包| F[独立应用生成]
    F -->|Docker/独立运行| G[目标环境]
```

### 2. 关键技术特点

| 特性         | 传统方案   | 本方案                         |
| ------------ | ---------- | ------------------------------ |
| **流程定义** | 代码固化   | JSON 配置驱动                  |
| **场景构建** | 代码修改   | 可视化拖拽编排                 |
| **组件管理** | 静态定义   | 动态加载/替换                  |
| **应用生成** | 无         | 一键打包为独立应用             |
| **部署方式** | 仅代码部署 | Docker/独立可执行文件/代码部署 |

---

## 二、目录结构设计（动态可扩展）

```
simulation-platform/
├── frontend/                    # Vue3前端（可视化编辑器）
│   ├── src/
│   │   ├── components/
│   │   │   ├── ComponentPalette.vue   # 组件库面板
│   │   │   ├── ScenarioCanvas.vue     # 流程画布（拖拽区域）
│   │   │   ├── PropertyPanel.vue     # 属性配置面板
│   │   │   └── WhiteboardCanvas.vue      # 白板画布（拖拽区域）
│   │   ├── views/
│   │   │   ├── ComponentView.vue     # 组件管理界面
│   │   │   ├── ImageSourceView.vue     # 图源配置界面
│   │   │   └── SimulationSceneView.vue         # 仿真场景管理界面
│   │   └── store/                     # 状态管理（Vuex/Pinia）
│   └── package.json
├── backend/                     # 后端API（配置管理）
│   ├── app.py                     # FastAPI主程序
│   ├── config/                    # 配置管理
│   │   ├── component-registry/    # 组件注册表
│   │   │   ├── runway.json        # 跑道组件定义
│   │   │   ├── flight.json        # 航班组件定义
│   │   │   └── ...
│   │   └── scenarios/             # 场景配置库
│   │       ├── flight_area_sim.json
│   │       └── passenger_flow_sim.json
│   └── services/                  # 业务逻辑
│       ├── component_service.py    # 组件管理
│       ├── image_source_service.py # 图源配置管理
│       ├── scenario_service.py    # 场景管理
│       └── simulation_service.py  # 仿真执行
├── core/                        # 仿真核心引擎
│   ├── engine/
│   │   ├── __init__.py
│   │   └── simulation_engine.py   # 事件调度引擎
│   ├── assets/                    # 场景资源配置库
│   │   ├── image.json             # 图源配置(背景底图、路径点位配置)
│   └── components/                # 基础组件库
│       ├── runway.py
│       ├── flight.py
│       └── ...
├── apps/                        # 打包的应用（每个场景独立）
│   ├── flight_area_sim/         # 飞行区航班计划仿真
│   │   ├── config.json          # 场景配置
│   │   ├── resources/           # 场景资源
│   │   ├── run.sh               # 启动脚本
│   │   └── Dockerfile
│   └── passenger_flow_sim/      # 进港旅客方向仿真
│       ├── config.json
│       └── ...
└── docker-compose.yml           # 部署配置
```

---

## 三、核心设计：配置驱动的仿真流程

### 1. 组件定义（JSON 格式，动态加载）

**`core/components/runway.json`**

```json
{
  "id": "runway",
  "name": "跑道",
  "description": "机场跑道资源",
  "properties": [
    { "name": "length", "type": "number", "default": 3000 },
    { "name": "min_separation", "type": "number", "default": 60 }
  ],
  "events": [{ "name": "runway_release", "description": "跑道释放事件" }],
  "behaviors": [
    {
      "name": "allocate",
      "description": "分配跑道",
      "parameters": [
        { "name": "aircraft", "type": "object" },
        { "name": "start_time", "type": "timestamp" },
        { "name": "end_time", "type": "timestamp" }
      ]
    }
  ]
}
```

### 2. 场景配置（JSON 格式，动态生成）

**`backend/config/scenarios/flight_area_sim.json`**

```json
{
  "name": "飞行区航班计划仿真",
  "description": "模拟飞行区航班计划与运行",
  "components": [
    {
      "id": "runway_1",
      "type": "runway",
      "position": [0, 0],
      "properties": {
        "length": 3000,
        "min_separation": 60
      }
    },
    {
      "id": "flight_1",
      "type": "flight",
      "position": [0, 0],
      "properties": {
        "flight_number": "CA1234",
        "scheduled_departure": "2023-05-01T08:00:00",
        "aircraft_type": "B737-800"
      }
    }
  ],
  "events": [
    {
      "id": "flight_arrival_event",
      "type": "flight_arrival",
      "trigger": "time",
      "time": "2023-05-01T08:15:00",
      "parameters": {
        "flight_id": "flight_1",
        "runway_id": "runway_1"
      }
    }
  ],
  "workflow": [
    {
      "id": "arrive",
      "type": "event",
      "event_id": "flight_arrival_event",
      "next": "taxi"
    },
    {
      "id": "taxi",
      "type": "behavior",
      "behavior": "taxi_to_gate",
      "parameters": {
        "gate_id": "gate_1"
      }
    }
  ]
}
```

---

## 四、可视化编辑器技术选型

- 流程编排：LogicFlow
- 白板布局：Konva

## 五、图源构建与执行流程

1. **创建图源**

- 点击"创建图源" → 输入图源名称（如：`flight_area_map`）
- 点击"确认" → 创建成功
- 点击"编辑" → 进入图源配置界面
- 上传背景底图（支持 JPG、PNG 格式），默认 0,0 点图片比例展示，大图则按比例缩放，可鼠标放大缩小背景图
- 拖拽资源（如：跑道、跑道头、登机口等）到画布 → 配置属性（如：长度、宽度、位置、编号、类型、上传图片、选择 icon 等，跑道是矩形图片填充、登机口、机位等是点纯色或 icon 展示）
- 配置路径路线（贝塞尔曲线）：
  - 点击"添加路径点位" → 输入路径名称（如：`runway_1`）、路径编号
  - 配置点位属性（如：宽度、起始坐标、终止坐标等：默认曲线开始坐标和结束坐标）
  - 双击路径 → 增加曲线关键点，调整曲线幅度。
  - 点击路径 → 右侧展示曲线配置面板和继续绘制曲线，点击 del 删除路径。

1. **编辑图源**

- 点击"编辑" → 进入图源配置界面

## 六、场景构建与执行流程

### 1. 飞行区航班计划仿真构建步骤

1. **创建场景**:

   - 点击"创建场景" → 输入场景名称（如：`flight_area_sim`）
   - 点击"确认" → 创建成功
   - 点击"编辑" → 进入场景配置界面

2. **配置图源**:

   - 下拉选择已创建的图源（如：`flight_area_map`）
   - 点击"确认" → 图源配置保存
   - 在界面展示图源地图、资源点位和路径路线。

3. **编排流程**：

   - 拖拽 `静态数据组件` → 到画布，可上传航班计划（excel、CSV 格式）
   - 拖拽 `航空器生成组件` → 到画布，获取航班计划数据，（Update 方法仿真时钟每秒执行一次）根据仿真时间和航班计划时间比较生成航班，并连线至资源坐标组件，配置初始化方法调用连线配置，获取静态资源坐标
   - 拖拽 `资源坐标组件` → 到画布，选择需要获取的资源类型（跑道、机位、登机口等），用于航空器生成时进港（根据航班计划跑道获取对应跑到头坐标），离港（根据机位获取机位坐标），作为航空器初始坐标。
   - 连接事件到 `坐标组件` → 配置目的地坐标。
   - 连接事件到 `寻路组件` → 配置步长像素：（Update 方法仿真时钟每秒执行一次，移动 1 次步长直至到达目的地）进入下一个节点。
   - 坐标组件和寻路组件可以配置多个，用于分段移动，如：先移动到跑道头，再移动到机位。
   - 拖拽 `航班切换组件` → 到画布，根据规则（如延迟 40 分钟）切换为下一个任务（根据机号和时间查找，找到下一个任务的执行时间，到达或超过执行时间，切换为下一个任务）并执行后续流程。
   - 配置坐标和寻路组件直至所有任务完成。
   - 配置 `销毁组件` → 到画布，用于销毁到达此任务的航空器。

4. **生成配置**：

   - 点击"保存场景" → 生成`flight_area_sim.json`

5. **执行仿真**：

   ```bash
   # 后端执行
   python -m backend.services.simulation_service --config apps/flight_area_sim/config.json
   ```

6. **打包应用**：
   ```bash
   # 生成独立应用
   python -m backend.services.scenario_service package flight_area_sim
   ```
   生成 `apps/flight_area_sim/` 目录，包含：
   - `config.json`
   - `run.sh`（启动脚本）
   - `Dockerfile`

---

## 六、动态组件管理（核心优势）

### 1. 组件注册机制

```python
# core/components/registry.py
COMPONENT_REGISTRY = {}

def register_component(component_type, component_definition):
    COMPONENT_REGISTRY[component_type] = component_definition

# 注册基础组件
register_component("runway", load_component("runway.json"))
register_component("flight", load_component("flight.json"))
```

### 2. 动态加载组件

```python
# core/engine/simulation_engine.py
def load_component(component_type, properties):
    """动态加载组件并初始化"""
    if component_type not in COMPONENT_REGISTRY:
        raise ComponentNotFoundException(f"Component {component_type} not registered")

    # 创建组件实例
    component = COMPONENT_REGISTRY[component_type].create_instance(properties)
    return component
```

### 3. 运行时动态替换

```python
# 用户在编辑器中修改组件
def update_component(component_id, new_properties):
    # 1. 从配置中获取当前组件
    component = get_component_by_id(component_id)

    # 2. 创建新组件实例
    new_component = load_component(component.type, new_properties)

    # 3. 替换场景中的组件
    replace_in_scene(component_id, new_component)

    # 4. 保存新配置
    save_scenario()
```

---

## 七、场景应用示例

### 1. 飞行区航班计划仿真（配置文件片段）

```json
{
  "components": [
    {
      "id": "runway_1",
      "type": "runway",
      "properties": {
        "length": 3000,
        "min_separation": 60
      }
    },
    {
      "id": "flight_1",
      "type": "flight",
      "properties": {
        "flight_number": "CA1234",
        "scheduled_departure": "2023-05-01T08:00:00",
        "aircraft_type": "B737-800"
      }
    }
  ],
  "events": [
    {
      "id": "flight_arrival_event",
      "type": "flight_arrival",
      "time": "2023-05-01T08:15:00",
      "parameters": {
        "flight_id": "flight_1",
        "runway_id": "runway_1"
      }
    }
  ],
  "workflow": [
    {
      "id": "arrive",
      "type": "event",
      "event_id": "flight_arrival_event",
      "next": "taxi"
    },
    {
      "id": "taxi",
      "type": "behavior",
      "behavior": "taxi_to_gate",
      "parameters": {
        "gate_id": "gate_1"
      }
    }
  ]
}
```

### 2. 进港旅客方向仿真（配置文件片段）

```json
{
  "components": [
    {
      "id": "security_gate_1",
      "type": "security_gate",
      "properties": {
        "count": 5,
        "processing_time": 30
      }
    },
    {
      "id": "baggage_claim_1",
      "type": "baggage_claim",
      "properties": {
        "count": 4,
        "processing_time": 10
      }
    }
  ],
  "events": [
    {
      "id": "passenger_arrival",
      "type": "passenger_arrival",
      "trigger": "arrival_rate",
      "parameters": {
        "rate": 100
      }
    }
  ],
  "workflow": [
    {
      "id": "arrive",
      "type": "event",
      "event_id": "passenger_arrival",
      "next": "security_check"
    },
    {
      "id": "security_check",
      "type": "behavior",
      "behavior": "security_check",
      "parameters": {
        "gate_id": "security_gate_1"
      }
    },
    {
      "id": "baggage_claim",
      "type": "behavior",
      "behavior": "baggage_claim",
      "parameters": {
        "claim_id": "baggage_claim_1"
      }
    }
  ]
}
```

---

## 八、应用打包与部署

### 1. 打包流程

```bash
# 生成独立应用
python -m backend.services.scenario_service package passenger_flow_sim

# 生成Docker镜像
cd apps/passenger_flow_sim
docker build -t airport-passenger-sim:1.0 .
```

### 2. 独立应用启动

```bash
# 本地运行
./run.sh

# Docker运行
docker run -p 8000:8000 airport-passenger-sim:1.0
```

### 3. Dockerfile 示例

```dockerfile
FROM python:3.9-slim

WORKDIR /app

# 安装依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用
COPY . .

# 启动仿真
CMD ["python", "-m", "core.engine.simulation_engine", "--config", "config.json"]
```

---

## 九、系统优势总结

1. **真正的灵活编排**

   - 无需修改代码，通过界面拖拽构建任何场景
   - 任意组合航班、旅客、车辆等实体

2. **动态组件管理**

   - 运行时添加/修改组件（如增加新跑道）
   - 无需重启仿真，实时生效

3. **一键打包发布**

   - 生成独立应用（可执行文件/Docker 镜像）
   - 适合部署到任何环境（服务器/桌面/云）

4. **零代码开发体验**

   - 业务人员可直接构建仿真场景
   - 无需编程技能

5. **扩展性极强**
   - 添加新组件只需提供 JSON 定义
   - 无需修改核心引擎

---

## 十、实施路线图

1. **第一阶段（1 个月）**

   - 实现基础组件库（跑道、航班、旅客）
   - 开发可视化编辑器核心功能
   - 实现配置文件解析与仿真引擎

2. **第二阶段（2 个月）**

   - 完成飞行区、旅客方向核心场景
   - 实现组件动态加载与替换
   - 开发应用打包工具

3. **第三阶段（1 个月）**
   - 添加公共区交通、行李处理等场景
   - 实现 Docker 部署与优化
   - 创建用户文档与培训材料

> **关键点**：本方案完全符合您的需求——**平台是基础，场景由用户通过界面动态构建，配置文件驱动流程，打包为独立应用**。所有场景都通过 JSON 配置描述，无需硬编码，真正实现"拖拽即生成"的仿真平台。
