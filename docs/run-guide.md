# 运行指南

## 环境准备

### 后端
```bash
pip install -r requirements.txt
uvicorn backend.app.main:app --reload
```

### 前端
```bash
cd frontend
npm install
npm run dev
```

## 初始化流程使用步骤
1. 打开“场景编辑”页面
2. 通过右下角切换“初始化流程 / 仿真流程”
3. 在初始化流程中添加 `api_data / static_data / data_process`
4. 保存场景后启动仿真，initFlow 会先执行一次

## 文件上传说明
| 类型 | 接口 | 返回路径 | 说明 |
| --- | --- | --- | --- |
| CSV/Excel | `/api/upload/excel` | `/uploads/excel/<file>` | 静态数据 CSV/Excel |
| JSON | `/api/upload/json` | `/uploads/json/<file>` | 静态数据 JSON |
| 图片 | `/api/upload/image` | `/uploads/images/<file>` | 图源背景 |
| 图标 | `/api/upload/icon` | `/uploads/icons/<file>` | 资源图标 |
