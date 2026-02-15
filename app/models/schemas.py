"""Pydantic 数据模型 (schemas)."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.service import DeploymentType, ServiceStatus, TransportType


# ==================== 基础配置 ====================

class ServiceBase(BaseModel):
    """服务基础模型."""

    name: str = Field(..., min_length=1, max_length=255, description="服务名称")
    description: str | None = Field(None, description="服务描述")
    version: str = Field("1.0.0", description="服务版本")


class ServiceCreate(ServiceBase):
    """创建服务请求模型."""

    deployment_type: DeploymentType = Field(DeploymentType.PROCESS, description="部署类型")
    transport_type: TransportType = Field(TransportType.STDIO, description="传输类型")

    # 连接配置
    command: str | None = Field(None, description="启动命令")
    args: list[str] | None = Field(None, description="命令参数")
    env: dict[str, str] | None = Field(None, description="环境变量")
    url: str | None = Field(None, description="服务URL")
    port: int | None = Field(None, ge=1, le=65535, description="服务端口")

    # 认证配置
    auth_type: str | None = Field(None, description="认证类型")
    auth_config: dict[str, Any] | None = Field(None, description="认证配置")

    # 资源限制
    memory_limit: str | None = Field(None, description="内存限制")
    cpu_limit: float | None = Field(None, ge=0.1, le=100, description="CPU限制")


class ServiceUpdate(BaseModel):
    """更新服务请求模型."""

    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    version: str | None = None

    deployment_type: DeploymentType | None = None
    transport_type: TransportType | None = None

    command: str | None = None
    args: list[str] | None = None
    env: dict[str, str] | None = None
    url: str | None = None
    port: int | None = Field(None, ge=1, le=65535)

    auth_type: str | None = None
    auth_config: dict[str, Any] | None = None

    memory_limit: str | None = None
    cpu_limit: float | None = Field(None, ge=0.1, le=100)

    is_active: bool | None = None

    model_config = ConfigDict(extra="forbid")


class ServiceResponse(ServiceBase):
    """服务响应模型."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    deployment_type: DeploymentType
    transport_type: TransportType

    command: str | None
    args: list[str] | None
    env: dict[str, str] | None
    url: str | None
    port: int | None

    status: ServiceStatus
    is_active: bool

    auth_type: str | None
    auth_config: dict[str, Any] | None

    memory_limit: str | None
    cpu_limit: float | None

    created_at: datetime
    updated_at: datetime
    last_online_at: datetime | None


class ServiceListResponse(BaseModel):
    """服务列表响应."""

    items: list[ServiceResponse]
    total: int
    page: int
    page_size: int


# ==================== 状态管理 ====================

class ServiceStatusUpdate(BaseModel):
    """服务状态更新请求."""

    status: ServiceStatus
    message: str | None = None


class ServiceStatusResponse(BaseModel):
    """服务状态响应."""

    service_id: int
    service_name: str
    status: ServiceStatus
    is_active: bool
    uptime_seconds: int | None = None
    last_online_at: datetime | None = None
    health_check: dict[str, Any] | None = None


# ==================== 日志 ====================

class ServiceLogCreate(BaseModel):
    """创建日志请求."""

    log_type: str = Field("info", pattern="^(info|warning|error)$")
    message: str = Field(..., min_length=1)
    details: dict[str, Any] | None = None


class ServiceLogResponse(BaseModel):
    """日志响应模型."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    service_id: int
    log_type: str
    message: str
    details: dict[str, Any] | None
    created_at: datetime


class ServiceLogListResponse(BaseModel):
    """日志列表响应."""

    items: list[ServiceLogResponse]
    total: int
    page: int
    page_size: int


# ==================== 监控 ====================

class ServiceMetrics(BaseModel):
    """服务指标."""

    service_id: int
    service_name: str

    # 请求统计
    total_requests: int
    success_requests: int
    error_requests: int
    avg_response_time_ms: float | None = None

    # 资源使用
    memory_usage_mb: float | None = None
    cpu_usage_percent: float | None = None

    # 时间戳
    collected_at: datetime


class GatewayStats(BaseModel):
    """网关统计信息."""

    total_services: int
    online_services: int
    offline_services: int
    error_services: int

    total_requests_today: int
    total_errors_today: int

    # 系统资源
    system_cpu_percent: float | None = None
    system_memory_percent: float | None = None

    collected_at: datetime


# ==================== 测试 ====================

class ConnectionTestRequest(BaseModel):
    """连接测试请求."""

    transport_type: TransportType
    url: str | None = None
    port: int | None = Field(None, ge=1, le=65535)
    command: str | None = None


class ConnectionTestResponse(BaseModel):
    """连接测试结果."""

    success: bool
    message: str
    latency_ms: float | None = None
    details: dict[str, Any] | None = None


# ==================== MCP 协议 ====================

class MCPMessage(BaseModel):
    """MCP 消息."""

    jsonrpc: str = "2.0"
    id: str | int | None = None
    method: str | None = None
    params: dict[str, Any] | None = None
    result: Any | None = None
    error: dict[str, Any] | None = None


class MCPProxyRequest(BaseModel):
    """MCP 代理请求."""

    service_id: int
    message: MCPMessage


class MCPProxyResponse(BaseModel):
    """MCP 代理响应."""

    service_id: int
    response: MCPMessage | None = None
    error: str | None = None
