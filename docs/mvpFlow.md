# 数字孪生二代模拟仿真平台 MVP 业务流程设计文档

**文档版本**: v2.0  
**文档日期**: 2026-01-22  
**文档状态**: 正式版

---

## 目录

1. [项目背景与目标](#1-项目背景与目标)
2. [系统架构设计](#2-系统架构设计)
3. [功能架构设计](#3-功能架构设计)
4. [核心业务流程说明](#4-核心业务流程说明)
5. [模块详细设计](#5-模块详细设计)
6. [全业务流程](#6-全业务流程)
7. [附录](#附录)

---

## 1. 项目背景与目标

### 1.1 项目背景

随着数字孪生技术的快速发展，机场运营管理面临着日益复杂的挑战。传统的仿真系统存在以下问题：

- **系统封闭性强**: 各仿真模块相互独立，难以实现数据共享和协同工作
- **灵活性不足**: 业务规则固化，难以适应快速变化的运营需求
- **开发成本高**: 每次业务变更都需要重新开发代码
- **可视化能力弱**: 缺乏直观的可视化配置和监控界面

为解决上述问题，数字孪生二代模拟仿真平台应运而生。该平台采用模块化、可配置的设计理念，通过可视化流程编排和组件化架构，实现快速构建和部署仿真应用。

### 1.2 项目目标

#### 1.2.1 核心目标

- **构建可配置的仿真平台**: 通过图形化界面实现仿真流程的快速配置和部署
- **实现组件化架构**: 将仿真功能封装为独立组件，支持灵活组合和复用
- **提供全生命周期管理**: 支持从图源配置、流程编排到仿真运行、结果输出的完整业务闭环
- **支持多场景仿真**: 支持航空器、车辆、人员等多类型实体的仿真场景

#### 1.2.2 技术目标

- 采用标准化的数据格式和接口规范
- 支持多种寻路算法的动态配置
- 提供完善的异常处理和错误恢复机制
- 支持实时数据获取和外部系统集成

#### 1.2.3 业务目标

- 降低仿真应用开发成本 60% 以上
- 提升仿真流程配置效率 80% 以上
- 支持复杂场景的多实体协同仿真
- 为机场运营决策提供可靠的数据支撑

### 1.3 MVP 版本范围

MVP 版本聚焦于核心功能的实现，主要包括：

- 图源资源配置与管理
- 基础参数配置
- 流程编排（组件库、生命周期管理）
- 实体生成与移动仿真
- 寻路算法集成
- 数据初始化与处理

---

## 2. 系统架构设计

### 2.1 整体架构图

```mermaid
graph TB
    subgraph "表示层"
        UI[可视化配置界面]
        VIS[可视化呈现界面]
    end

    subgraph "业务逻辑层"
        CONF[配置管理模块]
        ORCH[流程编排引擎]
        SIM[仿真执行引擎]
        DATA[数据处理模块]
    end

    subgraph "组件层"
        COMPLIB[组件库]
        LIFE[生命周期管理器]
        ALGO[算法组件]
        ENTITY[实体组件]
    end

    subgraph "数据层"
        JSON[JSON配置存储]
        RES[图源资源存储]
        DB[运行时数据]
        LOG[日志系统]
    end

    subgraph "外部接口"
        API[外部API接口]
        STATIC[静态文件导入]
    end

    UI --> CONF
    UI --> ORCH
    VIS --> SIM

    CONF --> JSON
    ORCH --> COMPLIB
    ORCH --> LIFE

    SIM --> ALGO
    SIM --> ENTITY

    COMPLIB --> DATA
    DATA --> DB

    DATA --> API
    DATA --> STATIC

    ORCH --> RES

    SIM --> LOG
    SIM --> DB

    style UI fill:#e1f5ff
    style VIS fill:#e1f5ff
    style CONF fill:#fff4e1
    style ORCH fill:#fff4e1
    style SIM fill:#fff4e1
    style DATA fill:#fff4e1
    style COMPLIB fill:#f0e1ff
    style LIFE fill:#f0e1ff
    style ALGO fill:#f0e1ff
    style ENTITY fill:#f0e1ff
    style JSON fill:#e1ffe1
    style RES fill:#e1ffe1
    style DB fill:#e1ffe1
    style LOG fill:#e1ffe1
    style API fill:#ffe1e1
    style STATIC fill:#ffe1e1
```

### 2.2 架构分层说明

#### 2.2.1 表示层

负责与用户交互，提供可视化的配置和监控界面。

- **可视化配置界面**: 提供图源绘制、流程编排、参数配置等功能
- **可视化呈现界面**: 实时展示仿真场景和运行状态

#### 2.2.2 业务逻辑层

核心业务逻辑处理层，负责协调各模块完成仿真任务。

- **配置管理模块**: 管理系统配置、参数定义和资源映射
- **流程编排引擎**: 解析流程定义，协调组件执行
- **仿真执行引擎**: 控制仿真时钟，驱动仿真进程
- **数据处理模块**: 处理静态数据、API数据和运行时数据

#### 2.2.3 组件层

提供可复用的功能组件，支持流程编排。

- **组件库**: 存储和管理各类功能组件
- **生命周期管理器**: 管理组件和实体的生命周期
- **算法组件**: 提供寻路、路径规划等算法功能
- **实体组件**: 提供航空器、车辆、人员等实体的仿真功能

#### 2.2.4 数据层

负责数据的存储和管理。

- **JSON配置存储**: 存储流程配置、图源配置等结构化数据
- **图源资源存储**: 存储场景资源数据
- **运行时数据**: 存储仿真过程中的动态数据
- **日志系统**: 记录仿真运行日志和错误信息

#### 2.2.5 外部接口

提供与外部系统的交互能力。

- **外部API接口**: 获取实时数据或触发外部操作
- **静态文件导入**: 导入Excel、JSON等静态数据文件

### 2.3 系统时序图

```mermaid
sequenceDiagram
    participant User as 用户
    participant UI as 配置界面
    participant Engine as 流程编排引擎
    participant Component as 组件管理器
    participant SimEngine as 仿真执行引擎
    participant DataStore as 数据存储

    User->>UI: 上传图源配置
    UI->>DataStore: 保存图源数据
    DataStore-->>UI: 保存成功

    User->>UI: 配置基础参数
    UI->>DataStore: 保存参数配置

    User->>UI: 创建流程编排
    UI->>Engine: 提交流程定义
    Engine->>Component: 加载所需组件
    Component-->>Engine: 组件实例

    User->>UI: 启动仿真
    UI->>Engine: 启动指令
    Engine->>SimEngine: 初始化仿真
    SimEngine->>DataStore: 加载初始化数据

    loop 仿真循环
        SimEngine->>Component: Update() 调用
        Component-->>SimEngine: 执行结果
        SimEngine->>DataStore: 更新运行状态
        DataStore-->>UI: 推送状态更新
    end

    User->>UI: 停止仿真
    UI->>Engine: 停止指令
    Engine->>SimEngine: 停止仿真
    SimEngine->>Component: Destroy() 调用
    Component-->>SimEngine: 销毁完成
    SimEngine-->>Engine: 停止完成
    Engine-->>UI: 仿真结束
```

---

## 3. 功能架构设计

### 3.1 功能模块划分

```mermaid
graph TB
    subgraph "核心功能模块"
        G1[图源配置模块]
        G2[流程编排模块]
        G3[数据初始化模块]
        G4[仿真执行模块]
    end

    subgraph "图源配置模块"
        G1_1[资源管理]
        G1_2[路径管理]
        G1_3[坐标管理]
        G1_4[可视化编辑]
    end

    subgraph "流程编排模块"
        G2_1[组件库管理]
        G2_2[生命周期配置]
        G2_3[流程设计器]
        G2_4[参数配置]
    end

    subgraph "数据初始化模块"
        G3_1[基础配置]
        G3_2[数据获取]
        G3_3[数据处理]
        G3_4[数据存储]
    end

    subgraph "仿真执行模块"
        G4_1[实体生成]
        G4_2[寻路算法]
        G4_3[状态管理]
        G4_4[事件处理]
    end

    G1 --> G1_1
    G1 --> G1_2
    G1 --> G1_3
    G1 --> G1_4

    G2 --> G2_1
    G2 --> G2_2
    G2 --> G2_3
    G2 --> G2_4

    G3 --> G3_1
    G3 --> G3_2
    G3 --> G3_3
    G3 --> G3_4

    G4 --> G4_1
    G4 --> G4_2
    G4 --> G4_3
    G4 --> G4_4

    G1_4 -.-> G2_3
    G3_4 -.-> G4_1
    G2_3 -.-> G4_1

    style G1 fill:#e3f2fd
    style G2 fill:#e3f2fd
    style G3 fill:#e3f2fd
    style G4 fill:#e3f2fd
```

### 3.2 核心功能说明

#### 3.2.1 图源配置模块

**功能描述**: 提供图源资源的创建、编辑、导入导出功能，作为仿真场景的基础数据。

**核心子功能**:

- **资源管理**: 管理跑道、机位、滑行道、停车场等场景资源
- **路径管理**: 定义各资源间的连接路径和导航关系
- **坐标管理**: 管理资源的空间坐标和关键点信息
- **可视化编辑**: 提供图形化界面进行资源的拖拽、绘制和编辑

**数据要求**:

- 每个资源必须有唯一的编号(id)和名称(name)
- 资源通过tags标签进行分类，支持多标签
- 资源必须包含位置(position)、尺寸(size)、旋转(rotation)等空间属性
- 跑道资源需要包含跑道头(runwayEnds)和坐标点(coordinates)信息

#### 3.2.2 流程编排模块

**功能描述**: 提供可视化流程编排功能，支持组件拖拽、连线、配置等操作。

**核心子功能**:

- **组件库管理**: 管理数据组件、流程组件、实体组件、算法组件等各类组件
- **生命周期配置**: 配置组件的初始化、启动、更新、暂停、恢复、停止、销毁等生命周期
- **流程设计器**: 提供图形化界面进行流程设计和编辑
- **参数配置**: 配置组件的自定义参数和全局参数

**组件类型**:

| 组件类型 | 说明                           | 示例                              |
| -------- | ------------------------------ | --------------------------------- |
| 数据组件 | 处理数据获取、转换、存储等操作 | 基础数据、静态数据、API调用、坐标 |
| 流程组件 | 控制流程执行逻辑和分支         | 判断分支、循环、条件跳转          |
| 实体组件 | 管理实体的生成、移动、销毁     | 航空器生成、车辆控制、人员管理    |
| 算法组件 | 提供特定的算法功能             | 寻路算法、路径规划、碰撞检测      |

#### 3.2.3 数据初始化模块

**功能描述**: 在仿真开始前进行数据准备，包括基础参数配置、数据获取和预处理。

**核心子功能**:

- **基础配置**: 配置仿真开始时间、结束时间、时间步长等基础参数
- **数据获取**: 从静态文件或外部API获取初始化数据
- **数据处理**: 对获取的数据进行筛选、转换、计算等处理
- **数据存储**: 将处理后的数据存储到全局字段供仿真使用

#### 3.2.4 仿真执行模块

**功能描述**: 控制仿真运行过程，管理实体的生命周期和状态变化。

**核心子功能**:

- **实体生成**: 根据配置生成各类仿真实体
- **寻路算法**: 根据实体当前位置和目标位置计算最优路径
- **状态管理**: 管理实体的状态变化和属性更新
- **事件处理**: 处理实体间的交互事件和触发条件

### 3.3 数据流架构

```mermaid
graph LR
    subgraph "输入层"
        IN1[图源JSON文件]
        IN2[静态数据文件]
        IN3[外部API]
    end

    subgraph "处理层"
        P1[数据解析]
        P2[数据转换]
        P3[数据验证]
        P4[流程编排]
        P5[组件执行]
    end

    subgraph "存储层"
        S1[全局变量存储]
        S2[实体队列]
        S3[状态缓存]
    end

    subgraph "输出层"
        OUT1[仿真结果]
        OUT2[运行日志]
        OUT3[可视化呈现]
    end

    IN1 --> P1
    IN2 --> P1
    IN3 --> P2

    P1 --> P3
    P2 --> P3
    P3 --> P4

    P4 --> P5
    P5 --> S1
    P5 --> S2
    P5 --> S3

    S1 --> OUT1
    S2 --> OUT1
    S3 --> OUT3

    P5 --> OUT2

    style IN1 fill:#e8f5e9
    style IN2 fill:#e8f5e9
    style IN3 fill:#e8f5e9
    style P1 fill:#fff3e0
    style P2 fill:#fff3e0
    style P3 fill:#fff3e0
    style P4 fill:#fff3e0
    style P5 fill:#fff3e0
    style S1 fill:#f3e5f5
    style S2 fill:#f3e5f5
    style S3 fill:#f3e5f5
    style OUT1 fill:#e1f5fe
    style OUT2 fill:#e1f5fe
    style OUT3 fill:#e1f5fe
```

---

## 4. 核心业务流程说明

### 4.1 整体业务流程

```mermaid
flowchart TB
    START([开始]) --> STEP1[创建仿真图源]

    STEP1 --> DEC1{图源来源}
    DEC1 -->|导入JSON文件| STEP1_1[上传图源JSON文件]
    DEC1 -->|在线绘制| STEP1_2[可视化绘制资源布局]

    STEP1_1 --> STEP1_3[系统解析转换为可视化界面]
    STEP1_2 --> STEP1_3

    STEP1_3 --> STEP1_4[用户调整和优化]
    STEP1_4 --> STEP1_5[生成仿真基础数据]
    STEP1_5 --> STEP2

    DEC1 -->|使用已有图源| STEP2

    STEP2[创建数据初始化流程]
    STEP2 --> STEP2_1[配置基础参数]
    STEP2_1 --> STEP2_2[选择图源资源]
    STEP2_2 --> STEP2_3[配置数据获取节点]
    STEP2_3 --> STEP2_4[配置数据处理节点]
    STEP2_4 --> STEP3

    STEP3[创建仿真场景编排]
    STEP3 --> STEP3_1[选择数据源]
    STEP3_1 --> STEP3_2[编排实体生命周期]

    STEP3_2 --> DEC2{实体类型}
    DEC2 -->|航空器| STEP3_3_A[配置航空器生成逻辑]
    DEC2 -->|车辆| STEP3_3_V[配置车辆生成逻辑]
    DEC2 -->|人员| STEP3_3_P[配置人员生成逻辑]

    STEP3_3_A --> STEP3_4
    STEP3_3_V --> STEP3_4
    STEP3_3_P --> STEP3_4

    STEP3_4[配置移动和交互规则]
    STEP3_4 --> STEP3_5[配置事件触发条件]
    STEP3_5 --> STEP4

    STEP4[打包构建仿真工程]
    STEP4 --> STEP5[部署和运行仿真]
    STEP5 --> STEP6[监控仿真运行状态]

    STEP6 --> DEC3{运行状态}
    DEC3 -->|正常运行| STEP7[收集仿真结果]
    DEC3 -->|出现异常| STEP8[异常处理]

    STEP8 --> DEC4{异常类型}
    DEC4 -->|数据异常| STEP8_1[数据校验和修复]
    DEC4 -->|流程异常| STEP8_2[流程回滚和重试]
    DEC4 -->|系统异常| STEP8_3[日志记录和告警]

    STEP8_1 --> STEP6
    STEP8_2 --> STEP6
    STEP8_3 --> END([结束])

    STEP7 --> STEP9[结果分析和导出]
    STEP9 --> END

    style START fill:#4caf50,color:#fff
    style END fill:#f44336,color:#fff
    style DEC1 fill:#ff9800
    style DEC2 fill:#ff9800
    style DEC3 fill:#ff9800
    style DEC4 fill:#ff9800
    style STEP1 fill:#2196f3,color:#fff
    style STEP2 fill:#2196f3,color:#fff
    style STEP3 fill:#2196f3,color:#fff
    style STEP4 fill:#9c27b0,color:#fff
    style STEP5 fill:#9c27b0,color:#fff
    style STEP6 fill:#9c27b0,color:#fff
    style STEP7 fill:#4caf50,color:#fff
    style STEP8 fill:#f44336,color:#fff
```

### 4.2 图源配置流程

```mermaid
flowchart TB
    START([开始图源配置]) --> DEC1{配置方式}

    DEC1 -->|方式1: 导入JSON| IMPORT[上传图源JSON文件]
    DEC1 -->|方式2: 在线绘制| DRAW[进入可视化编辑器]

    IMPORT --> PARSE[解析JSON文件]
    PARSE --> VAL1{数据验证}
    VAL1 -->|验证失败| ERR1[显示错误信息]
    ERR1 --> START

    VAL1 -->|验证成功| RENDER[转换为可视化界面]

    DRAW --> INIT_CANVAS[初始化画布]
    INIT_CANVAS --> DRAW_TOOL[选择绘制工具]

    DRAW_TOOL --> DEC2{资源类型}
    DEC2 -->|跑道| DRAW_RUNWAY[绘制跑道]
    DEC2 -->|机位| DRAW_PARKING[绘制机位]
    DEC2 -->|滑行道| DRAW_TAXIWAY[绘制滑行道]
    DEC2 -->|停车位| DRAW_LOT[绘制停车位]

    DRAW_RUNWAY --> SET_ATTR[设置资源属性]
    DRAW_PARKING --> SET_ATTR
    DRAW_TAXIWAY --> SET_ATTR
    DRAW_LOT --> SET_ATTR

    SET_ATTR --> SET_COORD[设置坐标信息]
    SET_COORD --> SET_TAGS[设置标签分类]
    SET_TAGS --> DEC3{继续绘制}
    DEC3 -->|是| DRAW_TOOL
    DEC3 -->|否| DRAW_PATH

    RENDER --> EDIT[用户调整资源]
    EDIT --> DRAW_PATH[绘制连接路径]

    DRAW_PATH --> PATH_POINT[设置路径关键点]
    PATH_POINT --> PATH_ATTR[设置路径属性]
    PATH_ATTR --> SAVE_PRE[预览图源布局]

    SAVE_PRE --> DEC4{确认保存}
    DEC4 -->|否| EDIT
    DEC4 -->|是| GENERATE[生成图源数据]

    GENERATE --> VAL2{数据完整性检查}
    VAL2 -->|检查失败| ERR2[显示缺失项]
    ERR2 --> EDIT

    VAL2 -->|检查成功| EXPORT[导出JSON配置]
    EXPORT --> STORE[保存到数据库]
    STORE --> END([配置完成])

    style START fill:#4caf50,color:#fff
    style END fill:#4caf50,color:#fff
    style DEC1 fill:#ff9800
    style DEC2 fill:#ff9800
    style DEC3 fill:#ff9800
    style DEC4 fill:#ff9800
    style VAL1 fill:#ff9800
    style VAL2 fill:#ff9800
    style ERR1 fill:#f44336,color:#fff
    style ERR2 fill:#f44336,color:#fff
    style IMPORT fill:#2196f3,color:#fff
    style DRAW fill:#2196f3,color:#fff
    style RENDER fill:#2196f3,color:#fff
    style GENERATE fill:#2196f3,color:#fff
    style EXPORT fill:#2196f3,color:#fff
```

### 4.3 流程编排流程

```mermaid
flowchart TB
    START([开始流程编排]) --> LOAD[打开流程编排界面]
    LOAD --> DEC1{操作类型}

    DEC1 -->|新建流程| NEW_FLOW[创建新流程]
    DEC1 -->|编辑流程| EDIT_FLOW[打开已有流程]

    NEW_FLOW --> SET_INFO[设置流程基本信息]
    EDIT_FLOW --> LOAD_COMP[加载组件库]

    SET_INFO --> LOAD_COMP

    LOAD_COMP --> SHOW_PANEL[显示组件面板]
    SHOW_PANEL --> DEC2{组件类型}

    DEC2 -->|数据组件| DRAG_DATA[拖入数据组件]
    DEC2 -->|流程组件| DRAG_FLOW[拖入流程组件]
    DEC2 -->|实体组件| DRAG_ENTITY[拖入实体组件]
    DEC2 -->|算法组件| DRAG_ALGO[拖入算法组件]

    DRAG_DATA --> CONFIG[配置组件参数]
    DRAG_FLOW --> CONFIG
    DRAG_ENTITY --> CONFIG
    DRAG_ALGO --> CONFIG

    CONFIG --> DEC3{需要生命周期配置}
    DEC3 -->|是| LIFE_CONF[配置生命周期方法]
    DEC3 -->|否| CONNECT

    LIFE_CONF --> DEC4{生命周期阶段}
    DEC4 -->|初始化| CONF_INIT[配置initialize方法]
    DEC4 -->|启动| CONF_START[配置start方法]
    DEC4 -->|更新| CONF_UPDATE[配置update方法]
    DEC4 -->|延迟更新| CONF_LATE[配置lateUpdate方法]
    DEC4 -->|暂停| CONF_PAUSE[配置pause方法]
    DEC4 -->|恢复| CONF_RESUME[配置resume方法]
    DEC4 -->|停止| CONF_STOP[配置stop方法]
    DEC4 -->|销毁| CONF_DESTROY[配置destroy方法]

    CONF_INIT --> DEC5{继续配置}
    CONF_START --> DEC5
    CONF_UPDATE --> DEC5
    CONF_LATE --> DEC5
    CONF_PAUSE --> DEC5
    CONF_RESUME --> DEC5
    CONF_STOP --> DEC5
    CONF_DESTROY --> DEC5

    DEC5 -->|是| DEC4
    DEC5 -->|否| CONNECT

    CONNECT[连接组件节点] --> DEC6{继续添加组件}
    DEC6 -->|是| SHOW_PANEL
    DEC6 -->|否| VAL_FLOW

    VAL_FLOW[验证流程逻辑] --> DEC7{验证结果}
    DEC7 -->|有错误| SHOW_ERR[显示错误信息]
    SHOW_ERR --> DEC8{修改流程}
    DEC8 -->|是| CONNECT
    DEC8 -->|否| ERR_END([流程编排失败])

    DEC7 -->|验证通过| PREVIEW[流程预览]
    PREVIEW --> DEC9{确认保存}
    DEC9 -->|否| CONNECT
    DEC9 -->|是| SAVE_FLOW[保存流程配置]
    SAVE_FLOW --> END([流程编排完成])

    style START fill:#4caf50,color:#fff
    style END fill:#4caf50,color:#fff
    style ERR_END fill:#f44336,color:#fff
    style DEC1 fill:#ff9800
    style DEC2 fill:#ff9800
    style DEC3 fill:#ff9800
    style DEC4 fill:#ff9800
    style DEC5 fill:#ff9800
    style DEC6 fill:#ff9800
    style DEC7 fill:#ff9800
    style DEC8 fill:#ff9800
    style DEC9 fill:#ff9800
    style SHOW_ERR fill:#f44336,color:#fff
    style LOAD fill:#2196f3,color:#fff
    style CONFIG fill:#2196f3,color:#fff
    style CONNECT fill:#2196f3,color:#fff
    style SAVE_FLOW fill:#2196f3,color:#fff
```

### 4.4 数据初始化流程

```mermaid
flowchart TB
    START([数据初始化]) --> BASE[基础配置节点]

    BASE --> SET_TIME[设置仿真时间参数]
    SET_TIME --> SET_START[设置开始时间]
    SET_START --> SET_DURATION[设置持续时间]
    SET_DURATION --> SET_STEP[设置时间步长]
    SET_STEP --> SEL_RES[选择图源资源]

    SEL_RES --> LOAD_RES[加载图源到全局字段]
    LOAD_RES --> DEC1{需要判断分支}

    DEC1 -->|是| JUDGE[拖入判断分支组件]
    DEC1 -->|否| DEC2{需要获取API数据}

    JUDGE --> SET_COND[设置判断条件]
    SET_COND --> DEC1A{条件类型}

    DEC1A -->|常规判断| COND_NORMAL[大于/小于/等于/包含]
    DEC1A -->|方法调用| COND_METHOD[调用组件方法]
    DEC1A -->|自定义逻辑| COND_CUSTOM[Java自定义逻辑]

    COND_NORMAL --> BRANCH[配置分支流程]
    COND_METHOD --> BRANCH
    COND_CUSTOM --> BRANCH

    BRANCH --> DEC2

    DEC2 -->|是| API_NODE[拖入数据获取节点]
    DEC2 -->|否| DEC3{需要加载静态数据}

    API_NODE --> SET_API[配置API地址]
    SET_API --> SET_METHOD[设置请求方法]
    SET_METHOD --> SET_PARAMS[设置请求参数]
    SET_PARAMS --> API_CALL[调用API获取数据]
    API_CALL --> STORE_API[存储到全局字段]
    STORE_API --> DEC3

    DEC3 -->|是| STATIC_NODE[拖入静态数据节点]
    DEC3 -->|否| DEC4{需要数据处理}

    STATIC_NODE --> UPLOAD[上传静态文件]
    UPLOAD --> LOAD_STATIC[加载数据到全局字段]
    LOAD_STATIC --> DEC4

    DEC4 -->|是| PROCESS_NODE[拖入数据处理节点]
    DEC4 -->|否| VAL_DATA

    PROCESS_NODE --> DEC5{处理类型}
    DEC5 -->|筛选| FILTER[数据筛选]
    DEC5 -->|转换| TRANSFORM[数据转换]
    DEC5 -->|计算| CALCULATE[数据计算]
    DEC5 -->|合并| MERGE[数据合并]

    FILTER --> EXEC_PROCESS[执行处理逻辑]
    TRANSFORM --> EXEC_PROCESS
    CALCULATE --> EXEC_PROCESS
    MERGE --> EXEC_PROCESS

    EXEC_PROCESS --> STORE_PROC[存储处理结果]
    STORE_PROC --> VAL_DATA

    VAL_DATA[数据验证] --> DEC6{验证结果}
    DEC6 -->|验证失败| ERR[显示错误信息]
    ERR --> DEC7{修复数据}
    DEC7 -->|是| DEC4
    DEC7 -->|否| END_ERR([初始化失败])

    DEC6 -->|验证成功| READY[数据准备完成]
    READY --> END([数据初始化完成])

    style START fill:#4caf50,color:#fff
    style END fill:#4caf50,color:#fff
    style END_ERR fill:#f44336,color:#fff
    style DEC1 fill:#ff9800
    style DEC2 fill:#ff9800
    style DEC3 fill:#ff9800
    style DEC4 fill:#ff9800
    style DEC5 fill:#ff9800
    style DEC6 fill:#ff9800
    style DEC7 fill:#ff9800
    style DEC1A fill:#ff9800
    style ERR fill:#f44336,color:#fff
    style BASE fill:#2196f3,color:#fff
    style EXEC_PROCESS fill:#2196f3,color:#fff
    style VAL_DATA fill:#2196f3,color:#fff
```

### 4.5 仿真执行流程

```mermaid
flowchart TB
    START([开始仿真]) --> INIT[初始化仿真引擎]
    INIT --> LOAD_DATA[加载初始化数据]
    LOAD_DATA --> DEC1{实体类型}

    DEC1 -->|航空器| AIRCRAFT[航空器实体生成]
    DEC1 -->|车辆| VEHICLE[车辆实体生成]
    DEC1 -->|人员| PERSON[人员实体生成]

    AIRCRAFT --> DEC2A{航空器类型}
    DEC2A -->|进港| ARRIVAL[配置进港逻辑]
    DEC2A -->|离港| DEPARTURE[配置离港逻辑]

    ARRIVAL --> GET_RUNWAY[从跑道资源获取坐标]
    DEPARTURE --> GET_PARKING[从机位资源获取坐标]

    GET_RUNWAY --> SET_POS[设置初始位置]
    GET_PARKING --> SET_POS

    VEHICLE --> SET_POS_V[设置车辆初始位置]
    PERSON --> SET_POS_P[设置人员初始位置]

    SET_POS_V --> ENT_QUEUE[加入实体队列]
    SET_POS_P --> ENT_QUEUE
    SET_POS --> ENT_QUEUE

    ENT_QUEUE --> LOOP_START([进入仿真循环])

    LOOP_START --> CLOCK[推进仿真时钟]
    CLOCK --> DEC3{仿真结束}
    DEC3 -->|是| STOP_SIM[停止仿真]
    DEC3 -->|否| UPDATE

    UPDATE[执行Update方法] --> GET_ENT[获取实体队列]
    GET_ENT --> LOOP_ENT([遍历实体])

    LOOP_ENT --> DEC4{实体状态}
    DEC4 -->|需要移动| PATHFIND[调用寻路算法]
    DEC4 -->|需要判断| JUDGE_ENT[执行判断逻辑]
    DEC4 -->|需要变更| UPDATE_ENT[更新实体状态]
    DEC4 -->|需要销毁| DESTROY_ENT[销毁实体]

    PATHFIND --> DEC5{寻路结果}
    DEC5 -->|成功| MOVE[移动实体]
    DEC5 -->|失败| RETRY[保留到下次更新]

    MOVE --> DEC6{到达目标}
    DEC6 -->|是| NEXT_NODE[执行下一节点]
    DEC6 -->|否| NEXT_ENT

    JUDGE_ENT --> DEC7{判断结果}
    DEC7 -->|true| BRANCH_ENT[执行分支流程]
    DEC7 -->|false| NEXT_ENT

    BRANCH_ENT --> NEXT_ENT

    UPDATE_ENT --> DEC8{更新成功}
    DEC8 -->|是| NEXT_ENT
    DEC8 -->|否| RETRY

    DESTROY_ENT --> REMOVE[从队列移除]
    REMOVE --> RELEASE[释放资源]
    RELEASE --> NEXT_ENT

    RETRY --> NEXT_ENT
    NEXT_NODE --> NEXT_ENT

    NEXT_ENT{更多实体} -->|是| LOOP_ENT
    NEXT_ENT -->|否| LATE_UPDATE

    LATE_UPDATE[执行LateUpdate] --> DEC9{暂停状态}
    DEC9 -->|暂停| PAUSE[执行Pause逻辑]
    DEC9 -->|运行| DEC10{恢复状态}

    DEC10 -->|恢复| RESUME[执行Resume逻辑]
    DEC10 -->|否| SAVE_STATE[保存运行状态]

    PAUSE --> SAVE_STATE
    RESUME --> SAVE_STATE

    SAVE_STATE --> LOG[记录运行日志]
    LOG --> DEC11{异常发生}
    DEC11 -->|是| ERR_HANDLE[异常处理]
    DEC11 -->|否| LOOP_START

    ERR_HANDLE --> DEC12{严重程度}
    DEC12 -->|轻微| WARN[记录警告]
    DEC12 -->|严重| ALERT[触发告警]
    DEC12 -->|致命| STOP_SIM

    WARN --> LOOP_START
    ALERT --> LOOP_START

    STOP_SIM --> CLEAN[清理资源]
    CLEAN --> EXPORT[导出结果]
    EXPORT --> END([仿真结束])

    style START fill:#4caf50,color:#fff
    style END fill:#4caf50,color:#fff
    style LOOP_START fill:#9c27b0,color:#fff
    style LOOP_ENT fill:#9c27b0,color:#fff
    style DEC1 fill:#ff9800
    style DEC2A fill:#ff9800
    style DEC3 fill:#ff9800
    style DEC4 fill:#ff9800
    style DEC5 fill:#ff9800
    style DEC6 fill:#ff9800
    style DEC7 fill:#ff9800
    style DEC8 fill:#ff9800
    style DEC9 fill:#ff9800
    style DEC10 fill:#ff9800
    style DEC11 fill:#ff9800
    style DEC12 fill:#ff9800
    style ERR_HANDLE fill:#f44336,color:#fff
    style INIT fill:#2196f3,color:#fff
    style UPDATE fill:#2196f3,color:#fff
    style STOP_SIM fill:#f44336,color:#fff
```

### 4.6 异常处理流程

```mermaid
flowchart TB
    START([检测到异常]) --> DEC1{异常类型}

    DEC1 -->|数据异常| DATA_ERR[数据异常处理]
    DEC1 -->|流程异常| FLOW_ERR[流程异常处理]
    DEC1 -->|系统异常| SYS_ERR[系统异常处理]
    DEC1 -->|网络异常| NET_ERR[网络异常处理]

    DATA_ERR --> DEC2{数据错误类型}
    DEC2 -->|数据缺失| MISSING[数据缺失处理]
    DEC2 -->|数据格式错误| FORMAT[格式错误处理]
    DEC2 -->|数据不一致| INCONSIST[不一致处理]

    MISSING --> CHECK_SCHEMA[检查数据Schema]
    CHECK_SCHEMA --> DEC3{可修复}
    DEC3 -->|是| AUTO_FIX[自动修复]
    DEC3 -->|否| USER_FIX[提示用户修复]

    AUTO_FIX --> VAL_FIX[验证修复结果]
    VAL_FIX --> DEC4{修复成功}
    DEC4 -->|是| RETRY_DATA[重试数据操作]
    DEC4 -->|否| USER_FIX

    FORMAT --> PARSE_ERR[解析错误信息]
    PARSE_ERR --> USER_FIX

    INCONSIST --> COMPARE[对比数据来源]
    COMPARE --> MERGE[合并冲突数据]
    MERGE --> RETRY_DATA

    FLOW_ERR --> DEC5{流程错误类型}
    DEC5 -->|组件执行失败| COMP_FAIL[组件失败处理]
    DEC5 -->|流程死锁| DEADLOCK[死锁处理]
    DEC5 -->|循环依赖| DEPEND[循环依赖处理]

    COMP_FAIL --> GET_LOG[获取错误日志]
    GET_LOG --> DEC6{可重试}
    DEC6 -->|是| RETRY_COMP[重试组件]
    DEC6 -->|否| SKIP_COMP[跳过组件]

    RETRY_COMP --> DEC7{重试次数}
    DEC7 -->|<最大次数| RETRY_COMP
    DEC7 -->|>=最大次数| SKIP_COMP

    SKIP_COMP --> DEC8{组件关键性}
    DEC8 -->|关键| CONTINUE[继续运行非关键流程]
    DEC8 -->|非关键| ROLLBACK[流程回滚]

    DEADLOCK --> ANALYZE[分析死锁原因]
    ANALYZE --> BREAK[打破死锁]
    BREAK --> RETRY_FLOW[重试流程]

    DEPEND --> BUILD_GRAPH[构建依赖图]
    BUILD_GRAPH --> DETECT_CYCLE[检测循环]
    DETECT_CYCLE --> RESOLVE[解决循环依赖]
    RESOLVE --> RETRY_FLOW

    SYS_ERR --> DEC9{系统错误类型}
    DEC9 -->|内存不足| MEMORY[内存不足处理]
    DEC9 -->|CPU过载| CPU[CPU过载处理]
    DEC9 -->|磁盘空间不足| DISK[磁盘不足处理]

    MEMORY --> GC[执行垃圾回收]
    GC --> DEC10{内存充足}
    DEC10 -->|否| CLEAR_CACHE[清理缓存]
    DEC10 -->|是| CONTINUE_SYS[继续运行]

    CLEAR_CACHE --> CONTINUE_SYS

    CPU --> REDUCE_LOAD[降低系统负载]
    REDUCE_LOAD --> SLOW[降低仿真速度]
    SLOW --> CONTINUE_SYS

    DISK --> CLEAN_LOG[清理旧日志]
    CLEAN_LOG --> COMPRESS[压缩历史数据]
    COMPRESS --> CONTINUE_SYS

    NET_ERR --> CHECK_NET[检查网络连接]
    CHECK_NET --> DEC11{网络状态}
    DEC11 -->|断开| RECONNECT[尝试重连]
    DEC11 -->|正常| RETRY_NET[重试网络请求]

    RECONNECT --> DEC12{重连成功}
    DEC12 -->|是| RETRY_NET
    DEC12 -->|否| USE_CACHE[使用缓存数据]

    USE_CACHE --> WARN_CACHE[记录缓存使用警告]
    WARN_CACHE --> CONTINUE_ALL

    RETRY_DATA --> CONTINUE_ALL
    CONTINUE --> CONTINUE_ALL
    RETRY_FLOW --> CONTINUE_ALL
    CONTINUE_SYS --> CONTINUE_ALL
    RETRY_NET --> CONTINUE_ALL

    CONTINUE_ALL{异常已处理} -->|是| LOG_RES[记录处理结果]
    LOG_RES --> DEC13{严重程度}
    DEC13 -->|低| INFO[信息级别日志]
    DEC13 -->|中| WARN_LOG[警告级别日志]
    DEC13 -->|高| ERROR_LOG[错误级别日志]

    INFO --> NOTIFY[通知监控中心]
    WARN_LOG --> NOTIFY
    ERROR_LOG --> ALERT_USER[告警用户]

    NOTIFY --> DEC14{影响运行}
    DEC14 -->|否| CONTINUE_RUN[继续运行]
    DEC14 -->|是| ADJUST[调整运行策略]

    ALERT_USER --> DEC15{用户响应}
    DEC15 -->|继续| CONTINUE_RUN
    DEC15 -->|停止| STOP_RUN[停止运行]
    DEC15 -->|调整| ADJUST

    ADJUST --> CHANGE_PARAM[调整参数]
    CHANGE_PARAM --> CONTINUE_RUN

    CONTINUE_RUN --> END([异常处理完成])
    STOP_RUN --> CLEANUP[清理资源]
    CLEANUP --> END

    style START fill:#f44336,color:#fff
    style END fill:#4caf50,color:#fff
    style DEC1 fill:#ff9800
    style DEC2 fill:#ff9800
    style DEC3 fill:#ff9800
    style DEC4 fill:#ff9800
    style DEC5 fill:#ff9800
    style DEC6 fill:#ff9800
    style DEC7 fill:#ff9800
    style DEC8 fill:#ff9800
    style DEC9 fill:#ff9800
    style DEC10 fill:#ff9800
    style DEC11 fill:#ff9800
    style DEC12 fill:#ff9800
    style DEC13 fill:#ff9800
    style DEC14 fill:#ff9800
    style DEC15 fill:#ff9800
    style CONTINUE_ALL fill:#ff9800
    style DATA_ERR fill:#2196f3,color:#fff
    style FLOW_ERR fill:#2196f3,color:#fff
    style SYS_ERR fill:#2196f3,color:#fff
    style NET_ERR fill:#2196f3,color:#fff
```

---

## 5. 模块详细设计

### 5.1 图源配置模块

#### 5.1.1 模块架构

```mermaid
graph TB
    subgraph "图源配置模块"
        UI[图源配置界面]
        MANAGER[资源管理器]
        PARSER[JSON解析器]
        VALIDATOR[数据验证器]
        RENDERER[可视化渲染器]
        EXPORTER[数据导出器]
    end

    subgraph "资源类型"
        RES_RUN[跑道资源]
        RES_PKG[机位资源]
        RES_TWY[滑行道资源]
        RES_LOT[停车位资源]
    end

    subgraph "数据结构"
        DS_RES[资源数据]
        DS_PATH[路径数据]
        DS_COORD[坐标数据]
    end

    UI --> MANAGER
    MANAGER --> PARSER
    MANAGER --> VALIDATOR
    MANAGER --> RENDERER
    MANAGER --> EXPORTER

    PARSER --> DS_RES
    PARSER --> DS_PATH
    PARSER --> DS_COORD

    VALIDATOR --> DS_RES
    VALIDATOR --> DS_PATH
    VALIDATOR --> DS_COORD

    RENDERER --> RES_RUN
    RENDERER --> RES_PKG
    RENDERER --> RES_TWY
    RENDERER --> RES_LOT

    EXPORTER --> DS_RES
    EXPORTER --> DS_PATH
    EXPORTER --> DS_COORD

    style UI fill:#e3f2fd
    style MANAGER fill:#fff9c4
    style PARSER fill:#c8e6c9
    style VALIDATOR fill:#c8e6c9
    style RENDERER fill:#c8e6c9
    style EXPORTER fill:#c8e6c9
```

#### 5.1.2 数据结构设计

##### 资源数据结构

```json
{
  "version": "1.0.0",
  "resources": [
    {
      "id": "唯一资源编号",
      "name": "资源名称",
      "type": "资源类型(runway/parking/taxiway/parking_lot)",
      "tags": ["标签1", "标签2"],
      "position": {
        "x": "X坐标",
        "y": "Y坐标",
        "z": "Z坐标"
      },
      "size": {
        "width": "宽度",
        "height": "高度"
      },
      "rotation": "旋转角度",
      "length": "长度(仅跑道)",
      "width": "宽度(仅跑道)",
      "runwayEnds": [
        {
          "id": "跑道头编号",
          "name": "跑道头名称",
          "code": "跑道编码",
          "position": { "x": 0, "y": 0, "z": 0 },
          "sequence": 1
        }
      ],
      "coordinates": [
        {
          "id": "坐标点编号",
          "x": "X坐标",
          "y": "Y坐标",
          "z": "Z坐标",
          "isKeyPoint": "是否关键点",
          "neighbors": ["相邻坐标点编号"]
        }
      ],
      "attributes": {
        "扩展属性": "属性值"
      }
    }
  ],
  "paths": [
    {
      "id": "路径编号",
      "name": "路径名称",
      "type": "路径类型",
      "points": [
        {
          "x": "X坐标",
          "y": "Y坐标",
          "z": "Z坐标",
          "isKeyPoint": "是否关键点",
          "neighbors": ["相邻点编号"]
        }
      ],
      "width": "路径宽度"
    }
  ]
}
```

#### 5.1.3 核心功能流程

##### 跑道坐标点生成流程

```mermaid
flowchart TB
    START([开始生成跑道坐标点]) --> GET_RUNWAY[获取跑道信息]
    GET_RUNWAY --> GET_ENDS[获取跑道头坐标]
    GET_ENDS --> CALC_DIST[计算跑道长度]
    CALC_DIST --> SET_INTERVAL[设置间隔距离(20像素)]
    SET_INTERVAL --> CALC_NUM[计算坐标点数量]

    CALC_NUM --> INIT_LOOP([初始化坐标点生成循环])
    INIT_LOOP --> CURR_POS[获取当前坐标]
    CURR_POS --> GEN_ID[生成坐标点ID]
    GEN_ID --> DEC1{是否关键点}

    DEC1 -->|跑道头或中点| SET_KEY[设置isKeyPoint=true]
    DEC1 -->|其他点| SET_NOT_KEY[设置isKeyPoint=false]

    SET_KEY --> ADD_COORD[添加坐标点]
    SET_NOT_KEY --> ADD_COORD

    ADD_COORD --> DEC2{还有更多点}
    DEC2 -->|是| NEXT_POS[移动到下一个位置]
    NEXT_POS --> INIT_LOOP

    DEC2 -->|否| BUILD_NEIGHBOR[构建相邻关系]
    BUILD_NEIGHBOR --> DEC3{首尾点}
    DEC3 -->|是| SET_SINGLE[设置单个邻居]
    DEC3 -->|否| SET_DOUBLE[设置前后邻居]

    SET_SINGLE --> VALIDATE
    SET_DOUBLE --> VALIDATE[验证坐标点数据]

    VALIDATE --> DEC4{验证通过}
    DEC4 -->|否| ERR([生成失败])
    DEC4 -->|是| SAVE[保存坐标点数据]
    SAVE --> END([生成完成])

    style START fill:#4caf50,color:#fff
    style END fill:#4caf50,color:#fff
    style ERR fill:#f44336,color:#fff
    style DEC1 fill:#ff9800
    style DEC2 fill:#ff9800
    style DEC3 fill:#ff9800
    style DEC4 fill:#ff9800
    style INIT_LOOP fill:#9c27b0,color:#fff
```

### 5.2 流程编排模块

#### 5.2.1 模块架构

```mermaid
graph TB
    subgraph "流程编排模块"
        UI[流程编排界面]
        ENGINE[编排引擎]
        COMP_LIB[组件库]
        LIFE_MGR[生命周期管理器]
        PARAM_MGR[参数管理器]
        VALIDATOR[流程验证器]
    end

    subgraph "组件类型"
        COMP_DATA[数据组件]
        COMP_FLOW[流程组件]
        COMP_ENTITY[实体组件]
        COMP_ALGO[算法组件]
    end

    subgraph "生命周期"
        LIFE_INIT[Initialize]
        LIFE_START[Start]
        LIFE_UPDATE[Update]
        LIFE_LATE[LateUpdate]
        LIFE_PAUSE[Pause]
        LIFE_RESUME[Resume]
        LIFE_STOP[Stop]
        LIFE_DESTROY[Destroy]
    end

    UI --> ENGINE
    ENGINE --> COMP_LIB
    ENGINE --> LIFE_MGR
    ENGINE --> PARAM_MGR
    ENGINE --> VALIDATOR

    COMP_LIB --> COMP_DATA
    COMP_LIB --> COMP_FLOW
    COMP_LIB --> COMP_ENTITY
    COMP_LIB --> COMP_ALGO

    LIFE_MGR --> LIFE_INIT
    LIFE_MGR --> LIFE_START
    LIFE_MGR --> LIFE_UPDATE
    LIFE_MGR --> LIFE_LATE
    LIFE_MGR --> LIFE_PAUSE
    LIFE_MGR --> LIFE_RESUME
    LIFE_MGR --> LIFE_STOP
    LIFE_MGR --> LIFE_DESTROY

    style UI fill:#e3f2fd
    style ENGINE fill:#fff9c4
    style COMP_LIB fill:#c8e6c9
    style LIFE_MGR fill:#c8e6c9
    style PARAM_MGR fill:#c8e6c9
    style VALIDATOR fill:#c8e6c9
```

#### 5.2.2 组件详细设计

##### 数据组件

**基础数据组件**

- 功能：提供全局公共数据和仿真初始化数据
- 配置参数：
  - 基础参数：仿真开始时间、仿真持续时间、航班计划等
  - 自定义参数：用户自定义的动态数据
- 数据流向：全局变量存储

**静态数据组件**

- 功能：处理静态文件数据（Excel、JSON）
- 配置参数：
  - 数据类型：json、excel等
  - 文件路径：数据文件位置
  - 数据处理逻辑：数据转换代码
- 数据流向：全局变量存储

**API调用组件**

- 功能：调用外部API获取实时数据
- 配置参数：
  - API地址：外部API地址
  - 请求方法：GET、POST等
  - 请求参数：包含全局外部参数
  - 数据处理逻辑：数据转换代码
- 数据流向：全局变量存储

**坐标组件**

- 功能：设置实体生成坐标
- 配置参数：
  - 固定坐标：固定的坐标点
  - 实体资源坐标：从资源中获取坐标
- 数据流向：实体生成组件

##### 流程组件

**判断组件**

- 功能：根据条件判断执行不同分支
- 配置参数：
  - 判断条件类型：常规、调用方法、自定义逻辑
  - 常规条件：大于、小于、等于、包含、不包含、是否为空
  - 方法调用：组件内部或外部组件方法
  - 自定义逻辑：Java函数
- 数据流向：根据判断结果路由到不同分支

##### 实体组件

**实体生成组件**

- 功能：生成仿真实体（航空器、车辆、人员等）
- 配置参数：
  - 数据源：固定数据或全局变量
  - 实体类型：内置或自定义实体类型
  - 生成位置：固定坐标或动态坐标
  - 生成逻辑：Java代码实现生成时机判断
- 数据流向：实体队列

##### 算法组件

**寻路组件**

- 功能：根据当前位置和目标位置计算最优路径
- 配置参数：
  - 寻路算法：Dijkstra、A\*、直线等
  - 移动步长：每次移动距离（像素）
- 数据流向：实体位置更新

#### 5.2.3 生命周期详细说明

| 生命周期   | 执行时机       | 执行频率 | 说明                   |
| ---------- | -------------- | -------- | ---------------------- |
| Initialize | 组件实例化时   | 仅一次   | 初始化组件状态和资源   |
| Start      | 仿真开始时     | 仅一次   | 启动组件，开始执行任务 |
| Update     | 仿真时钟推进时 | 每帧执行 | 核心逻辑执行，状态更新 |
| LateUpdate | Update完成后   | 每帧执行 | 后处理逻辑             |
| Pause      | 仿真暂停时     | 按需执行 | 暂停组件执行           |
| Resume     | 仿真恢复时     | 按需执行 | 恢复组件执行           |
| Stop       | 仿真停止时     | 仅一次   | 停止组件执行           |
| Destroy    | 组件销毁时     | 仅一次   | 释放组件资源           |

### 5.3 仿真执行模块

#### 5.3.1 模块架构

```mermaid
graph TB
    subgraph "仿真执行模块"
        ENGINE[仿真引擎]
        CLOCK[时钟管理器]
        ENT_MGR[实体管理器]
        PATH_FINDER[寻路管理器]
        EVENT_MGR[事件管理器]
        STATE_MGR[状态管理器]
    end

    subgraph "实体类型"
        ENT_AIRCRAFT[航空器实体]
        ENT_VEHICLE[车辆实体]
        ENT_PERSON[人员实体]
    end

    subgraph "寻路算法"
        ALGO_DIJKSTRA[Dijkstra]
        ALGO_ASTAR[A*]
        ALGO_DIRECT[直线]
        ALGO_CUSTOM[自定义]
    end

    ENGINE --> CLOCK
    ENGINE --> ENT_MGR
    ENGINE --> PATH_FINDER
    ENGINE --> EVENT_MGR
    ENGINE --> STATE_MGR

    ENT_MGR --> ENT_AIRCRAFT
    ENT_MGR --> ENT_VEHICLE
    ENT_MGR --> ENT_PERSON

    PATH_FINDER --> ALGO_DIJKSTRA
    PATH_FINDER --> ALGO_ASTAR
    PATH_FINDER --> ALGO_DIRECT
    PATH_FINDER --> ALGO_CUSTOM

    style ENGINE fill:#fff9c4
    style CLOCK fill:#c8e6c9
    style ENT_MGR fill:#c8e6c9
    style PATH_FINDER fill:#c8e6c9
    style EVENT_MGR fill:#c8e6c9
    style STATE_MGR fill:#c8e6c9
```

#### 5.3.2 实体生命周期流程

```mermaid
stateDiagram-v2
    [*] --> Created: 生成
    Created --> Initialized: 初始化完成
    Initialized --> Moving: 开始移动
    Moving --> Moving: 持续移动
    Moving --> Waiting: 等待条件
    Waiting --> Moving: 条件满足
    Waiting --> Processing: 开始处理
    Processing --> Moving: 处理完成
    Processing --> Completed: 任务完成
    Completed --> [*]: 销毁
    Moving --> Paused: 暂停
    Paused --> Moving: 恢复
    Moving --> Error: 发生错误
    Error --> [*]: 销毁
```

#### 5.3.3 寻路算法流程

```mermaid
flowchart TB
    START([开始寻路]) --> GET_START[获取起始坐标]
    GET_START --> GET_TARGET[获取目标坐标]
    GET_TARGET --> SELECT_ALGO[选择寻路算法]

    SELECT_ALGO --> DEC1{算法类型}
    DEC1 -->|Dijkstra| DIJKSTRA[执行Dijkstra算法]
    DEC1 -->|A*| ASTAR[执行A*算法]
    DEC1 -->|直线| DIRECT[执行直线算法]
    DEC1 -->|自定义| CUSTOM[执行自定义算法]

    DIJKSTRA --> BUILD_GRAPH[构建路径图]
    BUILD_GRAPH --> CALC_PATH[计算最短路径]

    ASTAR --> CALC_HEURISTIC[计算启发式函数]
    CALC_HEURISTIC --> SEARCH_PATH[搜索最优路径]

    DIRECT --> CALC_LINE[计算直线路径]

    CUSTOM --> EXEC_CUSTOM[执行自定义逻辑]

    CALC_PATH --> OPTIMIZE
    SEARCH_PATH --> OPTIMIZE[路径优化]
    CALC_LINE --> OPTIMIZE
    EXEC_CUSTOM --> OPTIMIZE

    OPTIMIZE --> DEC2{路径有效}
    DEC2 -->|否| ERR([寻路失败])
    DEC2 -->|是| GEN_WAYPOINTS[生成路径点]

    GEN_WAYPOINTS --> SET_STEP[设置移动步长]
    SET_STEP --> CALC_STEPS[计算移动步数]
    CALC_STEPS --> QUEUE_ENT[加入移动队列]
    QUEUE_ENT --> RETURN[返回路径信息]
    RETURN --> END([寻路完成])

    style START fill:#4caf50,color:#fff
    style END fill:#4caf50,color:#fff
    style ERR fill:#f44336,color:#fff
    style DEC1 fill:#ff9800
    style DEC2 fill:#ff9800
    style DIJKSTRA fill:#2196f3,color:#fff
    style ASTAR fill:#2196f3,color:#fff
    style DIRECT fill:#2196f3,color:#fff
    style CUSTOM fill:#2196f3,color:#fff
```

---

## 6. 全业务流程

### 6.1 整体设计流程图

```mermaid
graph TB
    subgraph "设计阶段"
        D1[需求分析]
        D2[架构设计]
        D3[组件设计]
        D4[流程设计]
    end

    subgraph "配置阶段"
        C1[图源配置]
        C2[参数配置]
        C3[流程编排]
    end

    subgraph "开发阶段"
        DEV1[组件开发]
        DEV2[算法开发]
        DEV3[接口开发]
    end

    subgraph "测试阶段"
        TEST1[单元测试]
        TEST2[集成测试]
        TEST3[仿真测试]
    end

    subgraph "运行阶段"
        RUN1[数据初始化]
        RUN2[仿真执行]
        RUN3[结果输出]
    end

    D1 --> D2
    D2 --> D3
    D3 --> D4

    D4 --> C1
    C1 --> C2
    C2 --> C3

    C3 --> DEV1
    DEV1 --> DEV2
    DEV2 --> DEV3

    DEV3 --> TEST1
    TEST1 --> TEST2
    TEST2 --> TEST3

    TEST3 --> RUN1
    RUN1 --> RUN2
    RUN2 --> RUN3

    RUN3 --> EVAL[效果评估]
    EVAL --> DEC{满足需求}
    DEC -->|否| D2
    DEC -->|是| DEPLOY[部署上线]

    style D1 fill:#e3f2fd
    style D2 fill:#e3f2fd
    style D3 fill:#e3f2fd
    style D4 fill:#e3f2fd
    style C1 fill:#fff9c4
    style C2 fill:#fff9c4
    style C3 fill:#fff9c4
    style DEV1 fill:#c8e6c9
    style DEV2 fill:#c8e6c9
    style DEV3 fill:#c8e6c9
    style TEST1 fill:#f8bbd0
    style TEST2 fill:#f8bbd0
    style TEST3 fill:#f8bbd0
    style RUN1 fill:#e1bee7
    style RUN2 fill:#e1bee7
    style RUN3 fill:#e1bee7
```

### 6.2 端到端业务流程

```mermaid
sequenceDiagram
    autonumber
    participant User as 用户
    participant UI as 可视化界面
    participant Graph as 图源模块
    participant Orchest as 流程编排
    participant Data as 数据初始化
    participant Sim as 仿真引擎
    participant Store as 数据存储

    User->>UI: 开始配置仿真
    UI->>User: 显示欢迎界面

    rect rgb(200, 220, 240)
        Note over User,Graph: 图源配置阶段
        User->>UI: 上传图源JSON或在线绘制
        UI->>Graph: 保存图源数据
        Graph->>Store: 存储图源配置
        Store-->>Graph: 保存成功
        Graph-->>UI: 图源配置完成
        UI-->>User: 显示图源预览
    end

    rect rgb(240, 240, 200)
        Note over User,Data: 参数配置阶段
        User->>UI: 配置基础参数
        UI->>Data: 保存参数配置
        Data->>Store: 存储参数
        Store-->>Data: 保存成功
        Data-->>UI: 参数配置完成
    end

    rect rgb(200, 240, 200)
        Note over User,Orchest: 流程编排阶段
        User->>UI: 打开流程编排
        UI->>Orchest: 加载组件库
        Orchest-->>UI: 显示组件面板
        User->>UI: 拖拽组件并配置
        UI->>Orchest: 保存流程定义
        Orchest->>Store: 存储流程配置
        Store-->>Orchest: 保存成功
        Orchest-->>UI: 流程验证通过
        UI-->>User: 流程编排完成
    end

    rect rgb(240, 200, 240)
        Note over User,Sim: 仿真执行阶段
        User->>UI: 启动仿真
        UI->>Data: 开始数据初始化
        Data->>Store: 加载图源和参数
        Store-->>Data: 返回数据
        Data->>Orchest: 执行初始化流程
        Orchest-->>Data: 初始化完成
        Data-->>UI: 数据准备完成
        UI->>Sim: 启动仿真引擎
        Sim->>Store: 加载流程配置
        Store-->>Sim: 返回配置
        Sim->>Sim: 初始化仿真环境
        Sim-->>UI: 仿真开始

        loop 仿真循环
            Sim->>Sim: 推进仿真时钟
            Sim->>Orchest: 执行Update
            Orchest-->>Sim: 返回执行结果
            Sim->>Store: 更新运行状态
            Store-->>UI: 推送状态更新
            UI-->>User: 显示仿真进度
        end
    end

    rect rgb(240, 220, 180)
        Note over User,Store: 结果输出阶段
        User->>UI: 停止仿真
        UI->>Sim: 停止仿真引擎
        Sim->>Orchest: 执行Stop和Destroy
        Orchest-->>Sim: 清理完成
        Sim->>Store: 保存仿真结果
        Store-->>Sim: 保存成功
        Sim-->>UI: 仿真结束
        UI->>Store: 导出结果数据
        Store-->>UI: 返回结果
        UI-->>User: 显示结果报告
    end
```

### 6.3 关键业务规则说明

#### 6.3.1 图源数据规范

- **唯一性要求**: 每个资源ID必须在全局范围内唯一
- **坐标规范**: 所有坐标使用统一的坐标系，单位为像素
- **标签规范**: tags字段用于资源分类，建议使用标准化的标签体系
- **跑道特殊规则**:
  - 跑道必须包含2个跑道头
  - 跑道名称格式为"跑道头A-跑道头B"
  - 坐标点间隔建议为20像素

#### 6.3.2 流程编排规则

- **组件依赖**: 组件间的数据传递必须通过全局变量或组件参数
- **生命周期顺序**: 组件必须按照 Initialize → Start → Update → ... → Destroy 的顺序执行
- **异常处理**: 每个组件必须处理自身的异常情况，不应影响其他组件
- **资源释放**: 组件销毁时必须释放所有占用的资源

#### 6.3.3 仿真执行规则

- **时钟同步**: 所有实体必须使用统一的仿真时钟
- **步长控制**: 仿真步长应根据业务需求合理设置，过小影响性能，过大影响精度
- **队列管理**: 实体队列必须支持并发访问，需要适当的锁机制
- **状态一致性**: 实体状态变更必须保持一致性，避免状态冲突

---

## 附录

### A. 术语表

| 术语     | 英文            | 说明                               |
| -------- | --------------- | ---------------------------------- |
| 数字孪生 | Digital Twin    | 物理实体的数字化镜像               |
| 仿真     | Simulation      | 模拟真实系统的运行过程             |
| 流程编排 | Orchestration   | 协调多个组件按预定义逻辑执行       |
| 生命周期 | Lifecycle       | 组件从创建到销毁的完整过程         |
| 寻路算法 | Pathfinding     | 计算从起点到终点的最优路径的算法   |
| 图源     | Graph Source    | 仿真场景的基础资源数据             |
| 实体     | Entity          | 仿真中的对象，如航空器、车辆、人员 |
| 组件     | Component       | 可复用的功能模块                   |
| 节点     | Node            | 流程中的基本执行单元               |
| 全局变量 | Global Variable | 在整个仿真过程中可访问的变量       |

### B. 数据Schema

#### B.1 图源配置Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": ["version", "resources", "paths"],
  "properties": {
    "version": {
      "type": "string",
      "description": "配置文件版本"
    },
    "resources": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "name", "type", "tags", "position", "size", "rotation"],
        "properties": {
          "id": { "type": "string" },
          "name": { "type": "string" },
          "type": { "type": "string", "enum": ["runway", "parking", "taxiway", "parking_lot"] },
          "tags": { "type": "array", "items": { "type": "string" } },
          "position": {
            "type": "object",
            "required": ["x", "y", "z"],
            "properties": {
              "x": { "type": "number" },
              "y": { "type": "number" },
              "z": { "type": "number" }
            }
          },
          "size": {
            "type": "object",
            "required": ["width", "height"],
            "properties": {
              "width": { "type": "number" },
              "height": { "type": "number" }
            }
          },
          "rotation": { "type": "number" },
          "runwayEnds": {
            "type": "array",
            "items": {
              "type": "object",
              "required": ["id", "name", "code", "position", "sequence"]
            }
          },
          "coordinates": {
            "type": "array",
            "items": {
              "type": "object",
              "required": ["id", "x", "y", "z", "isKeyPoint", "neighbors"]
            }
          },
          "attributes": { "type": "object" }
        }
      }
    },
    "paths": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "name", "type", "points", "width"]
      }
    }
  }
}
```

### C. 配置示例

#### C.1 完整图源配置示例

```json
{
  "version": "1.0.0",
  "resources": [
    {
      "id": "RUN_001",
      "name": "05L-23R",
      "type": "runway",
      "tags": ["runway", "main", "international"],
      "position": {
        "x": 1000,
        "y": 500,
        "z": 0
      },
      "size": {
        "width": 3800,
        "height": 60
      },
      "rotation": 90,
      "length": 3800,
      "width": 60,
      "runwayEnds": [
        {
          "id": "RUN_END_00001",
          "name": "05L",
          "code": "05L",
          "position": {
            "x": -900,
            "y": 500,
            "z": 0
          },
          "sequence": 1
        },
        {
          "id": "RUN_END_00002",
          "name": "23R",
          "code": "23R",
          "position": {
            "x": 2900,
            "y": 500,
            "z": 0
          },
          "sequence": 2
        }
      ],
      "coordinates": [
        {
          "id": "COORD_00000",
          "x": -900,
          "y": 500,
          "z": 0,
          "isKeyPoint": true,
          "neighbors": ["COORD_00001"]
        },
        {
          "id": "COORD_00001",
          "x": -880,
          "y": 500,
          "z": 0,
          "isKeyPoint": false,
          "neighbors": ["COORD_00000", "COORD_00002"]
        },
        {
          "id": "COORD_00002",
          "x": -860,
          "y": 500,
          "z": 0,
          "isKeyPoint": false,
          "neighbors": ["COORD_00001", "COORD_00003"]
        },
        {
          "id": "COORD_00003",
          "x": -840,
          "y": 500,
          "z": 0,
          "isKeyPoint": false,
          "neighbors": ["COORD_00002", "COORD_00004"]
        },
        {
          "id": "COORD_00004",
          "x": -820,
          "y": 500,
          "z": 0,
          "isKeyPoint": false,
          "neighbors": ["COORD_00003", "COORD_00005"]
        },
        {
          "id": "COORD_00005",
          "x": -800,
          "y": 500,
          "z": 0,
          "isKeyPoint": false,
          "neighbors": ["COORD_00004", "COORD_00006"]
        }
      ],
      "attributes": {
        "surface": "asphalt",
        "lighting": true,
        "ils": true
      }
    },
    {
      "id": "PKG_001",
      "name": "廊桥机位101",
      "type": "parking",
      "tags": ["parking", "contact", "terminal1"],
      "position": {
        "x": 500,
        "y": 300,
        "z": 0
      },
      "size": {
        "width": 80,
        "height": 80
      },
      "rotation": 0,
      "attributes": {
        "aircraftType": "B737,A320,A321",
        "parkingType": "contact",
        "gateBridge": true,
        "capacity": 1
      }
    },
    {
      "id": "PKG_002",
      "name": "远机位201",
      "type": "parking",
      "tags": ["parking", "remote", "cargo"],
      "position": {
        "x": 800,
        "y": 800,
        "z": 0
      },
      "size": {
        "width": 100,
        "height": 100
      },
      "rotation": 45,
      "attributes": {
        "aircraftType": "B777,A350,B747",
        "parkingType": "remote",
        "gateBridge": false,
        "capacity": 2
      }
    },
    {
      "id": "PLOT_001",
      "name": "临时停车位1",
      "type": "parking_lot",
      "tags": ["parking_lot", "temporary"],
      "position": {
        "x": 1200,
        "y": 200,
        "z": 0
      },
      "size": {
        "width": 50,
```
