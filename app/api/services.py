"""服务管理 API 路由."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.schemas import (
    ConnectionTestResponse,
    ServiceCreate,
    ServiceListResponse,
    ServiceResponse,
    ServiceStatusResponse,
    ServiceUpdate,
)
from app.models.service import DeploymentType, Service, ServiceStatus, TransportType
from app.services.service_manager import ServiceManager

router = APIRouter(prefix="/api/services", tags=["services"])


def get_service_manager(db: AsyncSession = Depends(get_db)) -> ServiceManager:
    """获取服务管理器实例."""
    return ServiceManager(db)


@router.post("", response_model=ServiceResponse, status_code=status.HTTP_201_CREATED)
async def create_service(
    data: ServiceCreate,
    manager: ServiceManager = Depends(get_service_manager),
) -> Service:
    """创建新的 MCP 服务.

    Args:
        data: 服务创建数据
        manager: 服务管理器

    Returns:
        创建的服务

    Raises:
        HTTPException: 服务名称已存在
    """
    # 检查服务名称是否已存在
    existing = await manager.get_service_by_name(data.name)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"服务名称 '{data.name}' 已存在",
        )

    return await manager.create_service(data)


@router.get("", response_model=ServiceListResponse)
async def list_services(
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    status: ServiceStatus | None = None,
    deployment_type: DeploymentType | None = None,
    search: str | None = None,
    manager: ServiceManager = Depends(get_service_manager),
) -> dict:
    """列出所有服务.

    Args:
        page: 页码
        page_size: 每页数量
        status: 状态筛选
        deployment_type: 部署类型筛选
        search: 搜索关键词
        manager: 服务管理器

    Returns:
        服务列表和分页信息
    """
    services, total = await manager.list_services(
        page=page,
        page_size=page_size,
        status=status,
        deployment_type=deployment_type,
        search=search,
    )

    return {
        "items": services,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{service_id}", response_model=ServiceResponse)
async def get_service(
    service_id: int,
    manager: ServiceManager = Depends(get_service_manager),
) -> Service:
    """获取单个服务详情.

    Args:
        service_id: 服务ID
        manager: 服务管理器

    Returns:
        服务详情

    Raises:
        HTTPException: 服务不存在
    """
    service = await manager.get_service(service_id)
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"服务 ID {service_id} 不存在",
        )
    return service


@router.patch("/{service_id}", response_model=ServiceResponse)
async def update_service(
    service_id: int,
    data: ServiceUpdate,
    manager: ServiceManager = Depends(get_service_manager),
) -> Service:
    """更新服务.

    Args:
        service_id: 服务ID
        data: 更新数据
        manager: 服务管理器

    Returns:
        更新后的服务

    Raises:
        HTTPException: 服务不存在
    """
    # 检查服务是否存在
    service = await manager.get_service(service_id)
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"服务 ID {service_id} 不存在",
        )

    # 检查名称是否冲突
    if data.name and data.name != service.name:
        existing = await manager.get_service_by_name(data.name)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"服务名称 '{data.name}' 已存在",
            )

    updated = await manager.update_service(service_id, data)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新服务失败",
        )

    return updated


@router.delete("/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_service(
    service_id: int,
    manager: ServiceManager = Depends(get_service_manager),
) -> None:
    """删除服务（软删除）.

    Args:
        service_id: 服务ID
        manager: 服务管理器

    Raises:
        HTTPException: 服务不存在
    """
    service = await manager.get_service(service_id)
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"服务 ID {service_id} 不存在",
        )

    success = await manager.delete_service(service_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="删除服务失败",
        )


@router.post("/{service_id}/start", response_model=ServiceStatusResponse)
async def start_service(
    service_id: int,
    manager: ServiceManager = Depends(get_service_manager),
) -> ServiceStatusResponse:
    """启动服务.

    Args:
        service_id: 服务ID
        manager: 服务管理器

    Returns:
        服务状态

    Raises:
        HTTPException: 服务不存在
    """
    service = await manager.get_service(service_id)
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"服务 ID {service_id} 不存在",
        )

    await manager.start_service(service_id)

    status_response = await manager.get_service_status(service_id)
    if not status_response:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取服务状态失败",
        )

    return status_response


@router.post("/{service_id}/stop", response_model=ServiceStatusResponse)
async def stop_service(
    service_id: int,
    manager: ServiceManager = Depends(get_service_manager),
) -> ServiceStatusResponse:
    """停止服务.

    Args:
        service_id: 服务ID
        manager: 服务管理器

    Returns:
        服务状态

    Raises:
        HTTPException: 服务不存在
    """
    service = await manager.get_service(service_id)
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"服务 ID {service_id} 不存在",
        )

    await manager.stop_service(service_id)

    status_response = await manager.get_service_status(service_id)
    if not status_response:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取服务状态失败",
        )

    return status_response


@router.post("/{service_id}/restart", response_model=ServiceStatusResponse)
async def restart_service(
    service_id: int,
    manager: ServiceManager = Depends(get_service_manager),
) -> ServiceStatusResponse:
    """重启服务.

    Args:
        service_id: 服务ID
        manager: 服务管理器

    Returns:
        服务状态

    Raises:
        HTTPException: 服务不存在
    """
    service = await manager.get_service(service_id)
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"服务 ID {service_id} 不存在",
        )

    await manager.restart_service(service_id)

    status_response = await manager.get_service_status(service_id)
    if not status_response:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取服务状态失败",
        )

    return status_response


@router.get("/{service_id}/status", response_model=ServiceStatusResponse)
async def get_service_status(
    service_id: int,
    manager: ServiceManager = Depends(get_service_manager),
) -> ServiceStatusResponse:
    """获取服务状态.

    Args:
        service_id: 服务ID
        manager: 服务管理器

    Returns:
        服务状态

    Raises:
        HTTPException: 服务不存在
    """
    status_response = await manager.get_service_status(service_id)
    if not status_response:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"服务 ID {service_id} 不存在",
        )

    return status_response


@router.post("/{service_id}/test", response_model=ConnectionTestResponse)
async def test_connection(
    service_id: int,
    manager: ServiceManager = Depends(get_service_manager),
) -> ConnectionTestResponse:
    """测试服务连接.

    Args:
        service_id: 服务ID
        manager: 服务管理器

    Returns:
        连接测试结果
    """
    return await manager.test_connection(service_id)


@router.get("/{service_id}/logs", response_model=dict)
async def get_service_logs(
    service_id: int,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
    log_type: str | None = None,
    manager: ServiceManager = Depends(get_service_manager),
) -> dict:
    """获取服务日志.

    Args:
        service_id: 服务ID
        page: 页码
        page_size: 每页数量
        log_type: 日志类型筛选
        manager: 服务管理器

    Returns:
        日志列表和分页信息
    """
    service = await manager.get_service(service_id)
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"服务 ID {service_id} 不存在",
        )

    logs, total = await manager.get_logs(
        service_id=service_id,
        page=page,
        page_size=page_size,
        log_type=log_type,
    )

    return {
        "items": logs,
        "total": total,
        "page": page,
        "page_size": page_size,
    }
