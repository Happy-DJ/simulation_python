# 最小可运行样例场景（示例配置）

> 说明：该示例用于验证 initFlow + simFlow 基本打通，不依赖复杂图源与路径。

## 示例配置（JSON）

```json
{
  "name": "最小样例",
  "description": "initFlow 写入 baseData，simFlow 读取 flightData 并生成航空器",
  "config": {
    "imageSourceId": null,
    "simulationDuration": 3600,
    "stepSize": 1,
    "baseData": {
      "flightData": [
        {
          "机号": "B-0001",
          "航班号": "CZ0001",
          "航班进出标志": "A",
          "计划到达时间": "2025-01-01 00:00:00",
          "跑道编号": "R1",
          "机位": "G1"
        }
      ]
    },
    "initFlow": [
      {
        "id": "api_data_1",
        "type": "api_data",
        "name": "示例API",
        "position": { "x": 200, "y": 120 },
        "properties": {
          "url": "https://example.com/api/flights",
          "method": "GET",
          "token": "your-token",
          "headers": { "Accept": "application/json" },
          "params": {},
          "outputKey": "flightData"
        },
        "connections": []
      }
    ],
    "simFlow": [
      {
        "id": "static_data_1",
        "type": "static_data",
        "name": "静态数据",
        "position": { "x": 200, "y": 300 },
        "properties": {
          "filePath": "/uploads/json/example.json",
          "dataType": "json",
          "outputKey": "flightData"
        },
        "connections": []
      },
      {
        "id": "aircraft_generator_1",
        "type": "aircraft_generator",
        "name": "航空器生成",
        "position": { "x": 520, "y": 300 },
        "properties": {
          "dataSource": { "ref": "static_data_1", "method": "getData", "params": [] },
          "positionSource": { "ref": "resource_coordinate_1", "method": "getPosition", "params": [] },
          "positionParam": "${flightData.跑道编号}"
        },
        "connections": []
      },
      {
        "id": "resource_coordinate_1",
        "type": "resource_coordinate",
        "name": "资源坐标",
        "position": { "x": 200, "y": 520 },
        "properties": {
          "baseDataKey": "imageSource"
        },
        "connections": []
      }
    ]
  }
}
```

## 运行要点
1. `initFlow` 可先置空（直接用 baseData.flightData 做最小验证）。
2. `static_data` 会写入 `baseData.flightData`（示例上传 JSON 后使用路径）。
3. `aircraft_generator` 依赖 `dataSource` 返回 flightData 列表。
4. 若未配置图源，`resource_coordinate` 会无法找到坐标，可先忽略位置要求。

## 最小 JSON 数据示例（example.json）
```json
[
  {
    "机号": "B-0001",
    "航班号": "CZ0001",
    "航班进出标志": "A",
    "计划到达时间": "2025-01-01 00:00:00",
    "跑道编号": "R1",
    "机位": "G1"
  }
]
```
