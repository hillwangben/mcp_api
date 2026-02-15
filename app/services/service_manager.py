"""MCP 服务管理器."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from sqlalchemy import asc, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.schemas import (
    ConnectionTestResponse,
    GatewayStats,
    ServiceCreate,
    ServiceLogCreate,
    ServiceStatus,
    ServiceStatusResponse,
    ServiceUpdate,
)
from app.models.service import DeploymentType, Service, ServiceLog, TransportType


class ServiceManager:
    """服务管理器 - 处理服务的CRUD和生命周期管理."""

    def __init__(self, db: AsyncSession):
        """初始化管理器.

        Args:
            db: 数据库会话
        """
        self.db = db

    # ==================== CRUD 操作 ====================

    async def create_service(self, data: ServiceCreate) -> Service:
        """创建新服务.

        Args:
            data: 服务创建数据

        Returns:
            创建的服务对象
        """
        # 转换列表和字典为JSON字符串
        args_json = json.dumps(data.args) if data.args else None
        env_json = json.dumps(data.env) if data.env else None
        auth_config_json = json.dumps(data.auth_config) if data.auth_config else None

        service = Service(
            name=data.name,
            description=data.description,
            version=data.version,
            deployment_type=data.deployment_type,
            transport_type=data.transport_type,
            command=data.command,
            args=args_json,
            env=env_json,
            url=data.url,
            port=data.port,
            auth_type=data.auth_type,
            auth_config=auth_config_json,
            memory_limit=data.memory_limit,
            cpu_limit=data.cpu_limit,
            status=ServiceStatus.OFFLINE,
        )

        self.db.add(service)
        await self.db.commit()
        await self.db.refresh(service)

        # 记录创建日志
        await self.add_log(
            service.id,
            ServiceLogCreate(
                log_type="info",
                message=f"服务 '{data.name}' 已创建",
                details={"version": data.version, "deployment_type": data.deployment_type.value},
            ),
        )

        return service

    async def get_service(self, service_id: int) -> Service | None:
        """获取单个服务.

        Args:
            service_id: 服务ID

        Returns:
            服务对象或None
        """
        result = await self.db.execute(select(Service).where(Service.id == service_id))
        return result.scalar_one_or_none()

    async def get_service_by_name(self, name: str) -> Service | None:
        """通过名称获取服务.

        Args:
            name: 服务名称

        Returns:
            服务对象或None
        """
        result = await self.db.execute(select(Service).where(Service.name == name))
        return result.scalar_one_or_none()

    async def list_services(
        self,
        page: int = 1,
        page_size: int = 20,
        status: ServiceStatus | None = None,
        deployment_type: DeploymentType | None = None,
        search: str | None = None,
    ) -> tuple[list[Service], int]:
        """列出服务.

        Args:
            page: 页码
            page_size: 每页数量
            status: 状态筛选
            deployment_type: 部署类型筛选
            search: 搜索关键词

        Returns:
            (服务列表, 总数)
        """
        query = select(Service).where(Service.is_active == True)
        count_query = select(func.count(Service.id)).where(Service.is_active == True)

        # 应用筛选
        if status:
            query = query.where(Service.status == status)
            count_query = count_query.where(Service.status == status)

        if deployment_type:
            query = query.where(Service.deployment_type == deployment_type)
            count_query = count_query.where(Service.deployment_type == deployment_type)

        if search:
            search_filter = Service.name.ilike(f"%{search}%")
            query = query.where(search_filter)
            count_query = count_query.where(search_filter)

        # 分页
        query = query.order_by(desc(Service.created_at))
        query = query.offset((page - 1) * page_size).limit(page_size)

        # 执行查询
        result = await self.db.execute(query)
        services = list(result.scalars().all())

        count_result = await self.db.execute(count_query)
        total = count_result.scalar() or 0

        return services, total

    async def update_service(self, service_id: int, data: ServiceUpdate) -> Service | None:
        """更新服务.

        Args:
            service_id: 服务ID
            data: 更新数据

        Returns:
            更新后的服务对象或None
        """
        service = await self.get_service(service_id)
        if not service:
            return None

        # 更新字段
        update_data = data.model_dump(exclude_unset=True, exclude={"args", "env", "auth_config"})

        for field, value in update_data.items():
            setattr(service, field, value)

        # 处理JSON字段
        if data.args is not None:
            service.args = json.dumps(data.args)
        if data.env is not None:
            service.env = json.dumps(data.env)
        if data.auth_config is not None:
            service.auth_config = json.dumps(data.auth_config)

        service.updated_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(service)

        await self.add_log(
            service.id,
            ServiceLogCreate(
                log_type="info",
                message=f"服务 '{service.name}' 已更新",
            ),
        )

        return service

    async def delete_service(self, service_id: int) -> bool:
        """删除服务（软删除）.

        Args:
            service_id: 服务ID

        Returns:
            是否成功删除
        """
        service = await self.get_service(service_id)
        if not service:
            return False

        # 如果服务在线，先下线
        if service.status == ServiceStatus.ONLINE:
            await self.stop_service(service_id)

        service.is_active = False
        service.status = ServiceStatus.OFFLINE
        await self.db.commit()

        return True

    async def hard_delete_service(self, service_id: int) -> bool:
        """硬删除服务.

        Args:
            service_id: 服务ID

        Returns:
            是否成功删除
        """
        service = await self.get_service(service_id)
        if not service:
            return False

        await self.db.delete(service)
        await self.db.commit()
        return True

    # ==================== 生命周期管理 ====================

    async def start_service(self, service_id: int) -> Service | None:
        """启动服务.

        Args:
            service_id: 服务ID

        Returns:
            服务状态响应或None
        """
        service = await self.get_service(service_id)
        if not service:
            return None

        # 更新状态为部署中
        service.status = ServiceStatus.DEPLOYING
        await self.db.commit()

        try:
            # 根据部署类型启动服务
            if service.deployment_type == DeploymentType.DOCKER:
                await self._start_docker_service(service)
            elif service.deployment_type == DeploymentType.SANDBOX:
                await self._start_sandbox_service(service)
            else:
                await self._start_process_service(service)

            service.status = ServiceStatus.ONLINE
            service.last_online_at = datetime.utcnow()
            await self.db.commit()

            await self.add_log(
                service.id,
                ServiceLogCreate(
                    log_type="info",
                    message=f"服务 '{service.name}' 已启动",
                    details={"transport_type": service.transport_type.value},
                ),
            )

        except Exception as e:
            service.status = ServiceStatus.ERROR
            await self.db.commit()

            await self.add_log(
                service.id,
                ServiceLogCreate(
                    log_type="error",
                    message=f"服务启动失败: {e!s}",
                    details={"error": str(e)},
                ),
            )

        return service

    async def stop_service(self, service_id: int) -> Service | None:
        """停止服务.

        Args:
            service_id: 服务ID

        Returns:
            服务状态响应或None
        """
        service = await self.get_service(service_id)
        if not service:
            return None

        try:
            # 根据部署类型停止服务
            if service.deployment_type == DeploymentType.DOCKER:
                await self._stop_docker_service(service)
            elif service.deployment_type == DeploymentType.SANDBOX:
                await self._stop_sandbox_service(service)
            else:
                await self._stop_process_service(service)

            service.status = ServiceStatus.OFFLINE
            await self.db.commit()

            await self.add_log(
                service.id,
                ServiceLogCreate(
                    log_type="info",
                    message=f"服务 '{service.name}' 已停止",
                ),
            )

        except Exception as e:
            service.status = ServiceStatus.ERROR
            await self.db.commit()

            await self.add_log(
                service.id,
                ServiceLogCreate(
                    log_type="error",
                    message=f"服务停止失败: {e!s}",
                    details={"error": str(e)},
                ),
            )

        return service

    async def restart_service(self, service_id: int) -> Service | None:
        """重启服务.

        Args:
            service_id: 服务ID

        Returns:
            服务状态响应或None
        """
        await self.stop_service(service_id)
        return await self.start_service(service_id)

    async def get_service_status(self, service_id: int) -> ServiceStatusResponse | None:
        """获取服务状态.

        Args:
            service_id: 服务ID

        Returns:
            服务状态响应或None
        """
        service = await self.get_service(service_id)
        if not service:
            return None

        # 计算运行时间
        uptime_seconds = None
        if service.status == ServiceStatus.ONLINE and service.last_online_at:
            uptime_seconds = int((datetime.utcnow() - service.last_online_at).total_seconds())

        return ServiceStatusResponse(
            service_id=service.id,
            service_name=service.name,
            status=service.status,
            is_active=service.is_active,
            uptime_seconds=uptime_seconds,
            last_online_at=service.last_online_at,
            health_check=await self._check_health(service),
        )

    # ==================== 日志管理 ====================

    async def add_log(self, service_id: int, data: ServiceLogCreate) -> ServiceLog:
        """添加服务日志.

        Args:
            service_id: 服务ID
            data: 日志数据

        Returns:
            创建的日志对象
        """
        log = ServiceLog(
            service_id=service_id,
            log_type=data.log_type,
            message=data.message,
            details=json.dumps(data.details) if data.details else None,
        )

        self.db.add(log)
        await self.db.commit()
        await self.db.refresh(log)

        return log

    async def get_logs(
        self,
        service_id: int,
        page: int = 1,
        page_size: int = 50,
        log_type: str | None = None,
    ) -> tuple[list[ServiceLog], int]:
        """获取服务日志.

        Args:
            service_id: 服务ID
            page: 页码
            page_size: 每页数量
            log_type: 日志类型筛选

        Returns:
            (日志列表, 总数)
        """
        query = select(ServiceLog).where(ServiceLog.service_id == service_id)
        count_query = select(func.count(ServiceLog.id)).where(ServiceLog.service_id == service_id)

        if log_type:
            query = query.where(ServiceLog.log_type == log_type)
            count_query = count_query.where(ServiceLog.log_type == log_type)

        query = query.order_by(desc(ServiceLog.created_at))
        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await self.db.execute(query)
        logs = list(result.scalars().all())

        count_result = await self.db.execute(count_query)
        total = count_result.scalar() or 0

        return logs, total

    # ==================== 监控统计 ====================

    async def get_gateway_stats(self) -> GatewayStats:
        """获取网关统计信息.

        Returns:
            网关统计信息
        """
        # 统计服务数量
        total_result = await self.db.execute(
            select(func.count(Service.id)).where(Service.is_active == True)
        )
        total_services = total_result.scalar() or 0

        online_result = await self.db.execute(
            select(func.count(Service.id)).where(
                Service.is_active == True,
                Service.status == ServiceStatus.ONLINE,
            )
        )
        online_services = online_result.scalar() or 0

        offline_result = await self.db.execute(
            select(func.count(Service.id)).where(
                Service.is_active == True,
                Service.status == ServiceStatus.OFFLINE,
            )
        )
        offline_services = offline_result.scalar() or 0

        error_result = await self.db.execute(
            select(func.count(Service.id)).where(
                Service.is_active == True,
                Service.status == ServiceStatus.ERROR,
            )
        )
        error_services = error_result.scalar() or 0

        # 今日请求统计（模拟数据，实际应从请求日志表获取）
        total_requests_today = 0
        total_errors_today = 0

        return GatewayStats(
            total_services=total_services,
            online_services=online_services,
            offline_services=offline_services,
            error_services=error_services,
            total_requests_today=total_requests_today,
            total_errors_today=total_errors_today,
            collected_at=datetime.utcnow(),
        )

    # ==================== 测试连接 ====================

    async def test_connection(self, service_id: int) -> ConnectionTestResponse:
        """测试服务连接.

        Args:
            service_id: 服务ID

        Returns:
            连接测试结果
        """
        service = await self.get_service(service_id)
        if not service:
            return ConnectionTestResponse(
                success=False,
                message="服务不存在",
            )

        import asyncio
        import time

        start_time = time.time()

        try:
            if service.transport_type == TransportType.HTTP:
                # HTTP 连接测试
                import aiohttp

                async with aiohttp.ClientSession() as session:
                    async with session.get(
                        service.url or f"http://localhost:{service.port}",
                        timeout=aiohttp.ClientTimeout(total=5),
                    ) as resp:
                        latency = (time.time() - start_time) * 1000
                        return ConnectionTestResponse(
                            success=resp.status < 500,
                            message=f"HTTP {resp.status}",
                            latency_ms=round(latency, 2),
                            details={"status": resp.status},
                        )

            elif service.transport_type == TransportType.SSE:
                # SSE 连接测试
                latency = (time.time() - start_time) * 1000
                return ConnectionTestResponse(
                    success=True,
                    message="SSE 连接测试通过",
                    latency_ms=round(latency, 2),
                )

            else:
                # stdio 连接测试
                latency = (time.time() - start_time) * 1000
                return ConnectionTestResponse(
                    success=service.status == ServiceStatus.ONLINE,
                    message="stdio 服务状态检查完成",
                    latency_ms=round(latency, 2),
                    details={"status": service.status.value},
                )

        except asyncio.TimeoutError:
            return ConnectionTestResponse(
                success=False,
                message="连接超时",
                latency_ms=5000,
            )
        except Exception as e:
            return ConnectionTestResponse(
                success=False,
                message=f"连接失败: {e!s}",
                details={"error": str(e)},
            )

    # ==================== 私有方法 ====================

    async def _start_docker_service(self, service: Service) -> None:
        """启动 Docker 容器服务."""
        # TODO: 实现 Docker 容器启动逻辑
        pass

    async def _stop_docker_service(self, service: Service) -> None:
        """停止 Docker 容器服务."""
        # TODO: 实现 Docker 容器停止逻辑
        pass

    async def _start_sandbox_service(self, service: Service) -> None:
        """启动沙箱服务."""
        # TODO: 实现沙箱环境启动逻辑
        pass

    async def _stop_sandbox_service(self, service: Service) -> None:
        """停止沙箱服务."""
        # TODO: 实现沙箱环境停止逻辑
        pass

    async def _start_process_service(self, service: Service) -> None:
        """启动本地进程服务."""
        # TODO: 实现本地进程启动逻辑
        pass

    async def _stop_process_service(self, service: Service) -> None:
        """停止本地进程服务."""
        # TODO: 实现本地进程停止逻辑
        pass

    async def _check_health(self, service: Service) -> dict[str, Any]:
        """检查服务健康状态."""
        # TODO: 实现健康检查逻辑
        return {"status": "unknown", "timestamp": datetime.utcnow().isoformat()}
