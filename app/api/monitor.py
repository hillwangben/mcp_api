"""监控统计 API 路由."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.schemas import GatewayStats
from app.services.service_manager import ServiceManager

router = APIRouter(prefix="/api/monitor", tags=["monitor"])


def get_service_manager(db: AsyncSession = Depends(get_db)) -> ServiceManager:
    """获取服务管理器实例."""
    return ServiceManager(db)


@router.get("/stats", response_model=GatewayStats)
async def get_gateway_stats(
    manager: ServiceManager = Depends(get_service_manager),
) -> GatewayStats:
    """获取网关统计信息.

    Args:
        manager: 服务管理器

    Returns:
        网关统计信息
    """
    return await manager.get_gateway_stats()


@router.get("/health")
async def get_gateway_health() -> dict:
    """获取网关健康状态.

    Returns:
        网关健康状态
    """
    return {
        "status": "healthy",
        "version": "0.1.0",
        "components": {
            "database": "connected",
            "gateway": "running",
        },
    }
