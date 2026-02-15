"""日志管理 API 路由."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.schemas import ServiceLogCreate, ServiceLogResponse
from app.models.service import ServiceLog

router = APIRouter(prefix="/api/logs", tags=["logs"])


@router.get("", response_model=dict)
async def list_logs(
    service_id: int | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
    log_type: str | None = None,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """列出所有日志.

    Args:
        service_id: 服务ID筛选
        page: 页码
        page_size: 每页数量
        log_type: 日志类型筛选
        db: 数据库会话

    Returns:
        日志列表和分页信息
    """
    query = select(ServiceLog)
    count_query = select(func.count(ServiceLog.id))

    if service_id:
        query = query.where(ServiceLog.service_id == service_id)
        count_query = count_query.where(ServiceLog.service_id == service_id)

    if log_type:
        query = query.where(ServiceLog.log_type == log_type)
        count_query = count_query.where(ServiceLog.log_type == log_type)

    query = query.order_by(desc(ServiceLog.created_at))
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    logs = list(result.scalars().all())

    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0

    return {
        "items": logs,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{log_id}", response_model=ServiceLogResponse)
async def get_log(
    log_id: int,
    db: AsyncSession = Depends(get_db),
) -> ServiceLog:
    """获取单个日志详情.

    Args:
        log_id: 日志ID
        db: 数据库会话

    Returns:
        日志详情

    Raises:
        HTTPException: 日志不存在
    """
    result = await db.execute(select(ServiceLog).where(ServiceLog.id == log_id))
    log = result.scalar_one_or_none()

    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"日志 ID {log_id} 不存在",
        )

    return log


@router.delete("/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_log(
    log_id: int,
    db: AsyncSession = Depends(get_db),
) -> None:
    """删除日志.

    Args:
        log_id: 日志ID
        db: 数据库会话

    Raises:
        HTTPException: 日志不存在
    """
    result = await db.execute(select(ServiceLog).where(ServiceLog.id == log_id))
    log = result.scalar_one_or_none()

    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"日志 ID {log_id} 不存在",
        )

    await db.delete(log)
    await db.commit()
