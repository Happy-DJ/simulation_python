"""
FastAPI main application entry point
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from .config import settings
from .database.sqlite import init_db, close_db
from .api import (
    image_source,
    scenario,
    simulation,
    upload,
    component,
    resource_component,
    simulation_component,
    sse,
    offline_simulation,
    model,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    await init_db()
    # Migrate built-in components
    await component.migrate_builtin_components()
    yield
    # Shutdown
    await close_db()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="离散事件仿真平台 - 配置驱动的可视化仿真系统",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    swagger_ui_parameters={
        "displayRequestDuration": True,
        "filter": True,
        "tryItOutEnabled": True,
        "persistAuthorization": True,
        "defaultModelsExpandDepth": 1,
        "defaultModelExpandDepth": 1
    }
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for uploads
app.mount("/uploads", StaticFiles(directory=str(settings.UPLOAD_DIR)), name="uploads")

# Include routers
app.include_router(image_source.router, prefix="/api/image-sources", tags=["图源管理"])
app.include_router(scenario.router, prefix="/api/scenarios", tags=["场景管理"])
app.include_router(simulation.router, prefix="/api/simulations", tags=["仿真管理"])
app.include_router(upload.router, prefix="/api/upload", tags=["文件上传"])
app.include_router(component.router, prefix="/api/components", tags=["组件管理"])
app.include_router(resource_component.router, prefix="/api/resource-components", tags=["资源组件管理"])
app.include_router(simulation_component.router, prefix="/api/simulation-components", tags=["仿真组件管理"])
app.include_router(sse.router, prefix="/api/sse", tags=["实时事件"])
app.include_router(offline_simulation.router, prefix="/api/offline-simulations", tags=["离线仿真"])
app.include_router(model.router, prefix="/api/models", tags=["模型管理"])

app.openapi_tags = [
    {"name": "图源管理", "description": "图源配置、背景图上传与资源点位管理"},
    {"name": "场景管理", "description": "场景创建、编排、打包与下载"},
    {"name": "仿真管理", "description": "仿真执行、状态、帧与统计数据"},
    {"name": "文件上传", "description": "图片/Excel/图标等文件上传"},
    {"name": "组件管理", "description": "组件分类与组件定义管理"},
    {"name": "资源组件管理", "description": "拆分后的图源资源组件与分类管理"},
    {"name": "仿真组件管理", "description": "拆分后的仿真组件与分类管理"},
    {"name": "实时事件", "description": "SSE 实时事件推送"},
    {"name": "离线仿真", "description": "离线轨迹回放管理"},
    {"name": "模型管理", "description": "三维模型分类与模型管理"},
    {"name": "健康检查", "description": "服务健康检查"}
]


@app.get("/", tags=["健康检查"])
async def root():
    """Root endpoint - health check"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running"
    }


@app.get("/api/health", tags=["健康检查"])
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
