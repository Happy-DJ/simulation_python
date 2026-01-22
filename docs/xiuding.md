MVP 需求规格说明书（修订版）
一、核心架构确认
┌─────────────────────────────────────────────────────────────────┐
│ 用户界面层 (Vue3) │
│ ┌──────────────┐ ┌──────────────┐ ┌──────────────────────┐ │
│ │ 图源编辑器 │ │ 流程编排器 │ │ 仿真结果播放器 │ │
│ │ (Konva) │ │ (LogicFlow) │ │ (Konva + ECharts) │ │
│ └──────────────┘ └──────────────┘ └──────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
│ HTTP 轮询
▼
┌─────────────────────────────────────────────────────────────────┐
│ 后端 API 层 (FastAPI) │
│ ┌──────────────┐ ┌──────────────┐ ┌──────────────────────┐ │
│ │ 图源管理 API │ │ 场景管理 API │ │ 仿真控制/结果 API │ │
│ └──────────────┘ └──────────────┘ └──────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
│
▼
┌─────────────────────────────────────────────────────────────────┐
│ 仿真引擎层 (Python) │
│ ┌──────────────────────────────────────────────────────────┐ │
│ │ 主循环 (固定步长 1 秒) │ │
│ │ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ │ │
│ │ │ 智能体 1 │ │ 智能体 2 │ │ 智能体 3 │ │ ... │ │ │
│ │ │Update() │ │Update() │ │Update() │ │ │ │ │
│ │ └─────────┘ └─────────┘ └─────────┘ └─────────┘ │ │
│ │ 全部完成 → 时间+1 秒 → 下一循环 │ │
│ └──────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
│
▼
┌─────────────────────────────────────────────────────────────────┐
│ 数据存储层 (SQLite + JSON) │
│ ┌──────────────┐ ┌──────────────┐ ┌──────────────────────┐ │
│ │ 图源配置 │ │ 场景配置 │ │ 仿真结果(每小时 JSON) │ │
│ │ (.json) │ │ (.json) │ │ + 日志文件 │ │
│ └──────────────┘ └──────────────┘ └──────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
二、仿真引擎规格
2.1 时间推进机制

# 伪代码示意

class SimulationEngine:
def run(self, duration_seconds=86400):
self.on_init() # 初始化所有智能体
self.on_start() # 启动仿真

        for sim_time in range(duration_seconds):
            self.current_time = sim_time

            # 处理当前时刻的离散事件
            self.process_events(sim_time)

            # 调用所有智能体的Update
            for agent in self.agents:
                agent.on_update(sim_time)

            # 记录当前时刻状态
            self.record_state(sim_time)

            # 每3600秒(1小时)保存一次结果
            if sim_time % 3600 == 0:
                self.save_hourly_result(sim_time // 3600)

        self.on_end()       # 仿真结束
        self.on_destroy()   # 清理资源

2.2 智能体生命周期
阶段 方法 触发时机 说明
初始化 onInit() 仿真开始前 加载配置、初始化状态
启动 onStart() 仿真开始时 首次执行逻辑
更新 onUpdate(time) 每秒调用 核心逻辑执行
结束 onEnd() 仿真结束时 结果汇总
销毁 onDestroy() 清理时 释放资源
2.3 组件间通信

# 依赖注入示例

class AircraftGenerator:
def on_update(self, time): # 通过组件 ID 引用其他组件
runway_pos = self.context.get("runway_coord_1").get_position("05R")

        # 调用其他组件方法
        self.context.get("pathfinder_1").set_target(aircraft, runway_pos)

三、仿真结果存储格式
3.1 每小时结果 JSON 结构
{
"hour": 0,
"timeRange": {
"start": 0,
"end": 3599
},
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
},
// ... 3600 个 frame (每秒一个)
],
"statistics": {
"totalArrivals": 15,
"totalDepartures": 12,
"avgTaxiTime": 480
}
}
3.2 统计指标（ECharts 展示）
每小时进港/离港航班数量
跑道使用率
平均滑行时间
实体数量变化曲线
四、❓ 最后几个细节确认
4.1 飞行区资源类型确认
根据您的描述，需要在图源中配置以下资源，请确认是否完整：

资源类型 图形表现 属性
跑道 矩形填充 编号、长度、宽度、方向
跑道头 点/图标 编号、坐标、关联跑道
机位 点/图标 编号、坐标、航站楼
登机口 点/图标 编号、坐标、航站楼
滑行道 贝塞尔路径 编号、宽度、连接点
问题 1：是否还有其他资源类型需要支持？（如：停机坪、联络道等）

4.2 航空器移动逻辑确认
根据 Excel 数据，航空器的典型流程：

进港流程 (A)：

跑道头(05R) → [滑行道] → 机位(502)
离港流程 (D)：

机位(312) → [滑行道] → 跑道头(05R) → 起飞消失
问题 2：

进港航班到达机位后是否直接消失？还是需要等待一段时间？
离港航班从机位出发的时间点是"实际起飞时间"还是需要提前（如提前 30 分钟开始滑行）？
同一机号的进港和离港航班是否需要关联（航班切换组件的逻辑）？
4.3 路径寻路确认
您提到"先通过目标点直线移动"，请确认：

问题 3：

A) 完全直线移动（忽略绘制的滑行道路径）
B) 沿绘制的贝塞尔路径移动（但简化为直线插值）
C) 先实现直线，后续迭代支持路径
4.4 仿真触发方式
问题 4：仿真如何触发？

A) 用户在前端点击"开始仿真"按钮 → 后端执行完整 24 小时仿真 → 生成结果文件 → 前端播放
B) 其他方式？
4.5 MVP 界面布局
问题 5：请确认以下界面划分是否符合预期：

┌─────────────────────────────────────────────────────────────┐
│ 顶部导航栏：图源管理 | 场景管理 | 仿真播放 │
├─────────────────────────────────────────────────────────────┤
│ │
│ 【图源管理页】 │
│ ┌─────────┐ ┌─────────────────────────┐ ┌───────────────┐ │
│ │ 资源面板 │ │ 画布(Konva) │ │ 属性面板 │ │
│ │ - 跑道 │ │ 背景图 + 资源点位 │ │ 选中资源 │ │
│ │ - 机位 │ │ + 路径绘制 │ │ 的属性配置 │ │
│ │ - ... │ │ │ │ │ │
│ └─────────┘ └─────────────────────────┘ └───────────────┘ │
│ │
├─────────────────────────────────────────────────────────────┤
│ │
│ 【场景管理页】 │
│ ┌─────────┐ ┌─────────────────────────┐ ┌───────────────┐ │
│ │ 组件面板 │ │ 流程画布(LogicFlow) │ │ 属性面板 │ │
│ │ - 数据 │ │ 节点拖拽 + 连线 │ │ 选中节点 │ │
│ │ - 生成 │ │ │ │ 的属性配置 │ │
│ │ - 寻路 │ │ │ │ │ │
│ │ - ... │ │ │ │ │ │
│ └─────────┘ └─────────────────────────┘ └───────────────┘ │
│ │
├─────────────────────────────────────────────────────────────┤
│ │
│ 【仿真播放页】 │
│ ┌─────────────────────────────────────┐ ┌───────────────┐ │
│ │ 地图画布(Konva) │ │ 统计图表 │ │
│ │ 背景图 + 实体动画 │ │ (ECharts) │ │
│ │ │ │ │ │
│ └─────────────────────────────────────┘ └───────────────┘ │
│ ┌─────────────────────────────────────────────────────────┐│
│ │ 时间轴：|◀ ▶| 01:08:00 ━━━━━●━━━━━━━━━━ 24:00:00 1x 5x ││
│ └─────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────┘
请您确认以上 5 个问题，确认后我将输出完整的技术实施方案和开发任务分解。

1、组件间通信应用户在场景编排中选择对应组件，填写需要引用的组件名称和参数或方法，动态获取，而不是在组件中固定写死。
2、仿真结果应优化，增加最终时需增加一个以智能体（实体）为主，这个实体在仿真中所有时间清单，以时间排序，放便分析。
3、飞行区资源类型先完成当前提出类型。
4、进港航班到达即位后不会消失，而是在机位停留一段时间后切换为离港航班（根据机号和时间匹配）。
5、进离港航班都是以计划时间开始执行，实际时间是执行后由仿真程序填充。
6、同一机号的进港和离港航班部分关联且独立，但是不回创建多个智能体（实体），而是切换状态。
7、 路径寻路：先实现直线，再迭代。
8、仿真如何触发？选用 A，但用户可构建离线运行仿真场景，则通过命令或 docker 直接运行仿真（配置文件需用户放在项目同级目录）。
9、布局符合预期。
非常感谢您的详细确认！现在需求已经完全清晰了。让我整理最终的技术实施方案。

📋 离散事件仿真平台 MVP - 技术实施方案
一、核心设计修订
1.1 组件间动态通信机制
// 场景配置中的组件引用定义
{
"id": "aircraft*generator_1",
"type": "aircraft_generator",
"properties": {
"dataSource": {
"ref": "static_data_1", // 引用组件 ID
"method": "getData", // 调用方法
"params": [] // 参数列表
},
"initialPosition": {
"ref": "runway_coord_1", // 引用组件 ID
"method": "getPosition", // 调用方法
"params": ["${flightData.runway}"] // 动态参数(来自航班数据)
}
},
"connections": [
{
"output": "onAircraftCreated", // 输出事件
"target": "pathfinder_1", // 目标组件
"input": "setEntity" // 目标方法
}
]
}
1.2 仿真结果存储结构（修订版）
simulation_results/
├── scene_xxx_20250310_120000/ # 场景 ID*执行时间
│ ├── metadata.json # 仿真元数据
│ ├── hourly/ # 按小时存储的帧数据
│ │ ├── hour_00.json # 第 0 小时 (00:00-00:59)
│ │ ├── hour_01.json # 第 1 小时 (01:00-01:59)
│ │ └── ...
│ ├── entities/ # 按实体存储的时间线
│ │ ├── aircraft_B6429.json # 机号 B6429 的完整时间线
│ │ ├── aircraft_B309V.json # 机号 B309V 的完整时间线
│ │ └── ...
│ ├── statistics.json # 统计指标汇总
│ └── simulation.log # 仿真日志
实体时间线 JSON 结构：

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
},
{
"time": 4200,
"simTime": "2025-03-10 01:10:00",
"event": "state_changed",
"state": "taxiing",
"position": {"x": 150, "y": 250}
},
{
"time": 4680,
"simTime": "2025-03-10 01:18:00",
"event": "arrived_gate",
"state": "parked",
"position": {"x": 300, "y": 400},
"data": {"gate": "502"}
},
{
"time": 23580,
"simTime": "2025-03-10 06:33:00",
"event": "flight_switched",
"state": "departing",
"flightNo": "TV6071",
"data": {"newFlight": "TV6071", "runway": "05R"}
},
{
"time": 24000,
"simTime": "2025-03-10 06:40:00",
"event": "takeoff",
"state": "departed",
"position": {"x": 100, "y": 200}
},
{
"time": 24000,
"simTime": "2025-03-10 06:40:00",
"event": "destroyed",
"state": "completed"
}
],
"summary": {
"totalFlights": 2,
"flights": ["MU9962", "TV6071"],
"totalTaxiTime": 600,
"totalParkTime": 18900
}
}
1.3 航空器状态机
┌─────────────────────────────────────────────────────────────────┐
│ 航空器生命周期状态机 │
├─────────────────────────────────────────────────────────────────┤
│ │
│ 【进港流程】 │
│ │
│ [created] ──→ [arriving] ──→ [taxiing_in] ──→ [parked] │
│ │ │ │ │ │
│ │ 到达跑道头 滑行中 到达机位 │
│ │ │ │
│ ────┼───────────────────────────────────────────┼─────────────│
│ │ │ │
│ 【航班切换】 ▼ │
│ │
│ [parked] ──→ [flight_switching] │
│ │ │ │
│ 等待离港时间 匹配下一航班 │
│ │ │
│ ────────────────────────────────────────────────┼─────────────│
│ │ │
│ 【离港流程】 ▼ │
│ │
│ [departing] ←── [taxiing_out] ←── [pushback] ←─┘ │
│ │ │ │ │
│ 起飞消失 滑行中 推出机位 │
│ │ │
│ ▼ │
│ [destroyed] │
│ │
└─────────────────────────────────────────────────────────────────┘
二、目录结构（最终版）
simulation-platform/
├── frontend/ # Vue3 前端
│ ├── src/
│ │ ├── components/
│ │ │ ├── common/ # 通用组件
│ │ │ │ ├── PropertyPanel.vue # 属性配置面板
│ │ │ │ └── ComponentPalette.vue # 组件/资源面板
│ │ │ ├── image-source/ # 图源编辑器组件
│ │ │ │ ├── KonvaCanvas.vue # Konva 画布
│ │ │ │ ├── ResourceItem.vue # 资源项(跑道/机位等)
│ │ │ │ └── PathDrawer.vue # 路径绘制工具
│ │ │ ├── scenario/ # 场景编排组件
│ │ │ │ ├── FlowCanvas.vue # LogicFlow 画布
│ │ │ │ ├── NodeConfig.vue # 节点配置面板
│ │ │ │ └── ConnectionConfig.vue # 连线配置
│ │ │ └── simulation/ # 仿真播放组件
│ │ │ ├── SimulationPlayer.vue # 播放器主组件
│ │ │ ├── TimelineControl.vue # 时间轴控制
│ │ │ ├── EntityRenderer.vue # 实体渲染
│ │ │ └── StatisticsChart.vue # 统计图表
│ │ ├── views/
│ │ │ ├── ImageSourceView.vue # 图源管理页
│ │ │ ├── ScenarioView.vue # 场景管理页
│ │ │ └── SimulationView.vue # 仿真播放页
│ │ ├── stores/ # Pinia 状态管理
│ │ │ ├── imageSource.ts # 图源状态
│ │ │ ├── scenario.ts # 场景状态
│ │ │ └── simulation.ts # 仿真状态
│ │ ├── api/ # API 接口
│ │ │ └── index.ts
│ │ ├── types/ # TypeScript 类型定义
│ │ │ └── index.ts
│ │ └── utils/ # 工具函数
│ │ ├── konva-binddings.ts # Konva 工具
│ │ └── logicflow-binddings.ts # LogicFlow 工具
│ ├── package.json
│ └── vite.config.ts
│
├── backend/ # FastAPI 后端
│ ├── app/
│ │ ├── **init**.py
│ │ ├── main.py # FastAPI 入口
│ │ ├── config.py # 配置管理
│ │ ├── api/ # API 路由
│ │ │ ├── **init**.py
│ │ │ ├── image_source.py # 图源 API
│ │ │ ├── scenario.py # 场景 API
│ │ │ ├── simulation.py # 仿真 API
│ │ │ └── upload.py # 文件上传 API
│ │ ├── models/ # 数据模型
│ │ │ ├── **init**.py
│ │ │ ├── image_source.py
│ │ │ ├── scenario.py
│ │ │ └── simulation.py
│ │ ├── services/ # 业务逻辑
│ │ │ ├── **init**.py
│ │ │ ├── image_source_service.py
│ │ │ ├── scenario_service.py
│ │ │ └── simulation_service.py
│ │ └── database/ # 数据库
│ │ ├── **init**.py
│ │ └── sqlite.py
│ └── requirements.txt
│
├── core/ # 仿真引擎核心
│ ├── **init**.py
│ ├── engine/
│ │ ├── **init**.py
│ │ ├── simulation_engine.py # 仿真主引擎
│ │ ├── event_queue.py # 事件队列
│ │ ├── time_manager.py # 时间管理
│ │ └── context.py # 运行时上下文(组件引用)
│ ├── components/ # 内置组件
│ │ ├── **init**.py
│ │ ├── base.py # 组件基类
│ │ ├── static_data.py # 静态数据组件
│ │ ├── aircraft_generator.py # 航空器生成组件
│ │ ├── resource_coordinate.py # 资源坐标组件
│ │ ├── pathfinder.py # 寻路组件
│ │ ├── flight_switcher.py # 航班切换组件
│ │ └── destroyer.py # 销毁组件
│ ├── entities/ # 实体定义
│ │ ├── **init**.py
│ │ ├── base.py # 实体基类
│ │ └── aircraft.py # 航空器实体
│ ├── utils/
│ │ ├── **init**.py
│ │ ├── logger.py # 日志工具
│ │ ├── result_writer.py # 结果写入器
│ │ └── excel_parser.py # Excel 解析器
│ └── cli.py # 命令行入口(离线运行)
│
├── data/ # 数据存储目录
│ ├── db/
│ │ └── simulation.db # SQLite 数据库
│ ├── image_sources/ # 图源配置 JSON
│ ├── scenarios/ # 场景配置 JSON
│ ├── uploads/ # 上传文件(图片/Excel)
│ └── results/ # 仿真结果
│
├── config/ # 组件注册配置
│ └── components/
│ ├── static_data.json
│ ├── aircraft_generator.json
│ ├── resource_coordinate.json
│ ├── pathfinder.json
│ ├── flight_switcher.json
│ └── destroyer.json
│
├── docker/ # Docker 配置
│ ├── Dockerfile
│ └── docker-compose.yml
│
├── scripts/ # 脚本
│ ├── run_simulation.py # 离线运行脚本
│ └── init_db.py # 数据库初始化
│
├── README.md
└── requirements.txt
三、内置组件规格
3.1 组件注册配置示例
config/components/aircraft_generator.json：

{
"id": "aircraft_generator",
"name": "航空器生成组件",
"description": "根据航班计划数据在指定时间生成航空器实体",
"category": "generator",
"icon": "plane",
"properties": [
{
"name": "dataSource",
"label": "数据源",
"type": "component_ref",
"required": true,
"description": "引用静态数据组件获取航班计划"
},
{
"name": "dataMethod",
"label": "数据方法",
"type": "string",
"default": "getData",
"description": "获取数据的方法名"
},
{
"name": "positionSource",
"label": "初始位置源",
"type": "component_ref",
"required": true,
"description": "引用资源坐标组件获取初始位置"
},
{
"name": "positionMethod",
"label": "位置方法",
"type": "string",
"default": "getRunwayPosition",
"description": "获取位置的方法名"
},
{
"name": "positionParam",
"label": "位置参数",
"type": "string",
"default": "${flight.runway}",
"description": "位置方法参数，支持${flight.xxx}动态取值"
}
],
"inputs": [],
"outputs": [
{
"name": "onAircraftCreated",
"label": "航空器创建事件",
"description": "当航空器创建时触发，传递 aircraft 实体"
}
],
"methods": [
{
"name": "getActiveAircrafts",
"label": "获取活跃航空器",
"returns": "Aircraft[]",
"description": "返回当前所有活跃的航空器列表"
}
]
}
3.2 六个内置组件功能说明
组件 功能 输入 输出
静态数据组件 加载 Excel 航班计划数据 Excel 文件路径 getData() 返回航班列表
航空器生成组件 根据计划时间创建航空器实体 数据源引用、位置源引用 onAircraftCreated 事件
资源坐标组件 提供图源中资源的坐标 图源引用、资源类型 getPosition(id) 返回坐标
寻路组件 控制实体向目标移动 实体、目标坐标、步长 onArrived 事件
航班切换组件 匹配同机号下一航班并切换状态 实体、切换规则 onFlightSwitched 事件
销毁组件 销毁完成任务的实体 实体 无
四、API 接口设计
4.1 图源管理 API
GET /api/image-sources # 获取图源列表
POST /api/image-sources # 创建图源
GET /api/image-sources/{id} # 获取图源详情
PUT /api/image-sources/{id} # 更新图源
DELETE /api/image-sources/{id} # 删除图源
POST /api/upload/image # 上传背景图
4.2 场景管理 API
GET /api/scenarios # 获取场景列表
POST /api/scenarios # 创建场景
GET /api/scenarios/{id} # 获取场景详情
PUT /api/scenarios/{id} # 更新场景
DELETE /api/scenarios/{id} # 删除场景
POST /api/upload/excel # 上传航班计划 Excel
GET /api/components # 获取可用组件列表
4.3 仿真 API
POST /api/simulations # 启动仿真
GET /api/simulations/{id}/status # 获取仿真状态
GET /api/simulations/{id}/results # 获取仿真结果列表
GET /api/simulations/{id}/results/hourly/{hour} # 获取指定小时数据
GET /api/simulations/{id}/results/entity/{entityId} # 获取实体时间线
GET /api/simulations/{id}/statistics # 获取统计数据

# 播放数据轮询接口

GET /api/simulations/{id}/frame?time={seconds}&speed={multiplier} # 返回指定时间点的帧数据
五、开发任务分解
阶段一：基础框架搭建（预计 5 天）
任务 优先级 预计工时
1.1 项目初始化（前后端脚手架） P0 0.5 天
1.2 SQLite 数据库设计与初始化 P0 0.5 天
1.3 FastAPI 基础路由框架 P0 1 天
1.4 Vue3 基础页面框架（三个页面骨架） P0 1 天
1.5 仿真引擎核心框架（主循环、生命周期） P0 2 天
阶段二：图源编辑器（预计 5 天）
任务 优先级 预计工时
2.1 图源 CRUD API P0 0.5 天
2.2 Konva 画布集成与背景图上传 P0 1 天
2.3 资源面板与拖拽功能 P0 1 天
2.4 资源属性配置面板 P0 1 天
2.5 贝塞尔路径绘制（基础版） P1 1.5 天
阶段三：场景编排器（预计 6 天）
任务 优先级 预计工时
3.1 场景 CRUD API P0 0.5 天
3.2 LogicFlow 画布集成 P0 1 天
3.3 组件面板与节点拖拽 P0 1 天
3.4 节点连线与配置 P0 1.5 天
3.5 组件引用配置（动态引用） P0 1 天
3.6 场景配置 JSON 生成与保存 P0 1 天
阶段四：内置组件开发（预计 5 天）
任务 优先级 预计工时
4.1 组件基类与注册机制 P0 1 天
4.2 静态数据组件（Excel 解析） P0 0.5 天
4.3 航空器生成组件 P0 1 天
4.4 资源坐标组件 P0 0.5 天
4.5 寻路组件（直线移动） P0 1 天
4.6 航班切换组件 P0 0.5 天
4.7 销毁组件 P0 0.5 天
阶段五：仿真执行与结果存储（预计 4 天）
任务 优先级 预计工时
5.1 仿真引擎完整流程 P0 1.5 天
5.2 结果写入器（小时 JSON + 实体时间线） P0 1 天
5.3 日志系统 P0 0.5 天
5.4 仿真 API（启动、状态、结果） P0 1 天
阶段六：仿真播放器（预计 5 天）
任务 优先级 预计工时
6.1 播放器画布（Konva 渲染实体） P0 1.5 天
6.2 时间轴控制组件 P0 1 天
6.3 倍速播放与数据轮询 P0 1 天
6.4 统计图表（ECharts） P0 1.5 天
阶段七：离线运行与收尾（预计 2 天）
任务 优先级 预计工时
7.1 CLI 命令行入口 P1 0.5 天
7.2 Docker 配置 P1 0.5 天
7.3 集成测试与 Bug 修复 P0 1 天
六、总工期估算
阶段 工时
阶段一：基础框架 5 天
阶段二：图源编辑器 5 天
阶段三：场景编排器 6 天
阶段四：内置组件 5 天
阶段五：仿真执行 4 天
阶段六：仿真播放器 5 天
阶段七：离线运行与收尾 2 天
总计 约 32 个工作日（6-7 周）
七、技术栈确认
层级 技术选型
前端框架 Vue 3 + TypeScript + Vite
UI 组件库 Element Plus
状态管理 Pinia
流程编排 LogicFlow
画布渲染 Konva.js
图表 ECharts
后端框架 FastAPI (Python 3.10+)
数据库 SQLite
仿真引擎 自研（参考 SimPy 设计理念）
容器化 Docker
