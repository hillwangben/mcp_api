"""MCP Gateway - FastAPI 主应用入口."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api import logs, monitor, services
from app.core.database import init_db

BASE_DIR = Path(__file__).resolve().parent.parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理."""
    # 启动时初始化数据库
    await init_db()
    yield
    # 关闭时清理资源


app = FastAPI(
    title="MCP Gateway",
    description="MCP 服务部署和管理平台",
    version="0.1.0",
    lifespan=lifespan,
)

# 挂载静态文件
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

# 模板配置
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


# ==================== 页面路由 ====================

@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    """主页 - 服务管理界面."""
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "title": "MCP Gateway - 服务管理"},
    )


@app.get("/services", response_class=HTMLResponse)
async def services_page(request: Request) -> HTMLResponse:
    """服务列表页面."""
    return templates.TemplateResponse(
        "services.html",
        {"request": request, "title": "服务列表 - MCP Gateway"},
    )


@app.get("/services/{service_id}", response_class=HTMLResponse)
async def service_detail_page(request: Request, service_id: int) -> HTMLResponse:
    """服务详情页面."""
    return templates.TemplateResponse(
        "service_detail.html",
        {"request": request, "title": "服务详情 - MCP Gateway", "service_id": service_id},
    )


@app.get("/logs", response_class=HTMLResponse)
async def logs_page(request: Request) -> HTMLResponse:
    """日志页面."""
    return templates.TemplateResponse(
        "logs.html",
        {"request": request, "title": "日志管理 - MCP Gateway"},
    )


# ==================== API 路由 ====================

# 服务管理 API
app.include_router(services.router)

# 监控统计 API
app.include_router(monitor.router)

# 日志管理 API
app.include_router(logs.router)


# ==================== 健康检查 ====================

@app.get("/api/health")
async def health() -> dict[str, str]:
    """健康检查端点."""
    return {"status": "ok", "service": "mcp-gateway"}
