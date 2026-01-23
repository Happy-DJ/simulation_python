# 初始化流程示例

## 目标
演示 initFlow 使用 API 数据 → 数据处理 → 静态 JSON 数据加载。

## 示例配置片段

```json
{
  "baseData": {
    "token": "your-token"
  },
  "initFlow": [
    {
      "id": "api_data_1",
      "type": "api_data",
      "name": "拉取航班数据",
      "position": { "x": 200, "y": 120 },
      "properties": {
        "url": "https://example.com/api/flights",
        "method": "GET",
        "token": "${baseData.token}",
        "headers": { "Accept": "application/json" },
        "params": { "date": "2025-03-10" },
        "outputKey": "flightData"
      },
      "connections": []
    },
    {
      "id": "data_process_1",
      "type": "data_process",
      "name": "提取航班列表",
      "position": { "x": 520, "y": 120 },
      "properties": {
        "inputKey": "flightData",
        "expression": "${input}",
        "outputKey": "flightList"
      },
      "connections": []
    },
    {
      "id": "static_data_1",
      "type": "static_data",
      "name": "加载静态配置",
      "position": { "x": 200, "y": 320 },
      "properties": {
        "filePath": "/uploads/json/example.json",
        "dataType": "json",
        "outputKey": "staticConfig"
      },
      "connections": []
    }
  ]
}
```

## 说明
- `api_data` 组件会把响应写入 `baseData.flightData`。
- `data_process` 通过表达式 `${baseData.flightData}` 取值后写入 `baseData.flightList`。
- `static_data` 支持 JSON/CSV（CSV 需要 `dataType: "csv"`）。

## 运行方式
1. 在场景编辑中切换到“初始化流程”。
2. 添加 `api_data / data_process / static_data` 组件并配置。
3. 保存场景，启动仿真时会先执行 initFlow。
