"""服务数据库模型."""

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from sqlalchemy.orm import Relationship


class ServiceStatus(str, enum.Enum):
    """服务状态枚举."""

    OFFLINE = "offline"
    ONLINE = "online"
    ERROR = "error"
    DEPLOYING = "deploying"


class DeploymentType(str, enum.Enum):
    """部署类型枚举."""

    DOCKER = "docker"
    SANDBOX = "sandbox"
    PROCESS = "process"


class TransportType(str, enum.Enum):
    """传输类型枚举."""

    STDIO = "stdio"
    SSE = "sse"
    HTTP = "http"


class Service(Base):
    """MCP 服务模型."""

    __tablename__ = "services"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    version: Mapped[str] = mapped_column(String(50), default="1.0.0")

    # 部署配置
    deployment_type: Mapped[DeploymentType] = mapped_column(
        Enum(DeploymentType), default=DeploymentType.PROCESS
    )
    transport_type: Mapped[TransportType] = mapped_column(
        Enum(TransportType), default=TransportType.STDIO
    )

    # 连接配置
    command: Mapped[str | None] = mapped_column(String(500), nullable=True)
    args: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON 字符串
    env: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON 字符串
    url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    port: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # 状态
    status: Mapped[ServiceStatus] = mapped_column(
        Enum(ServiceStatus), default=ServiceStatus.OFFLINE
    )
    is_active: Mapped[bool] = mapped_column(default=True)

    # 认证配置
    auth_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    auth_config: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON 字符串

    # 资源限制
    memory_limit: Mapped[str | None] = mapped_column(String(50), nullable=True)
    cpu_limit: Mapped[float | None] = mapped_column(Float, nullable=True)

    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    last_online_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # 关联
    logs: Mapped[list["ServiceLog"]] = relationship(
        "ServiceLog", back_populates="service", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Service(id={self.id}, name='{self.name}', status='{self.status.value}')>"


class ServiceLog(Base):
    """服务日志模型."""

    __tablename__ = "service_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id", ondelete="CASCADE"), nullable=False
    )

    log_type: Mapped[str] = mapped_column(String(50), default="info")  # info, warning, error
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON 字符串

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # 关联
    service: Mapped["Service"] = relationship("Service", back_populates="logs")

    def __repr__(self) -> str:
        return f"<ServiceLog(id={self.id}, service_id={self.service_id}, type='{self.log_type}')>"
