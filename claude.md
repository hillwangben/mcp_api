# Claude 开发指南

## 项目概述

本项目是一个 **MCP（Model Context Protocol）部署和管理平台**，目标是为 MCP 服务提供统一的网关管理、部署和监控能力。

### 核心功能目标

1. **MCP 网关管理**
   - MCP 服务的上线、下线、监控和日志跟踪
   - 支持 HTTPS 和 SSE 两种接入方式
   - 完整的生命周期管理
   - 实时状态监控和性能指标

2. **灵活的部署方式**
   - 容器部署（Docker）
   - 沙箱环境部署
   - 多种隔离和运行时选项

3. **统一的鉴权与接入管理**
   - 统一的 MCP 服务接入鉴权
   - 标准化的接入方式和协议
   - 安全的访问控制

4. **多语言 SDK 支持**
   - Python SDK
   - Java SDK
   - Go SDK
   - 便于外部系统集成和使用 MCP 服务

5. **测试界面**
   - 统一的测试界面对不同的 MCP 进行测试验证
   - 测试前支持连通性检查提示
   - 快速诊断和问题排查

## 当前状态

当前项目处于初始阶段，仅包含基础的 FastAPI 框架和简单的示例接口：

- `GET /api/health` - 健康检查
- `POST /api/echo` - 回显测试

## 技术栈

- **后端**: FastAPI + Python 3.10+
- **前端**: Jinja2 模板 + 原生 CSS/TypeScript
- **部署**: Uvicorn ASGI 服务器
- **包管理**: uv (现代 Python 包管理器)

## 开发规范

### Python 代码规范
- 遵循 PEP 8，4 个空格缩进
- 使用类型提示
- 函数/变量使用 `snake_case`
- 类名使用 `PascalCase`
- API 路由前缀使用 `/api/...`

### TypeScript 代码规范
- 遵循 Google TypeScript 风格指南
- 2 个空格缩进
- 变量/函数使用 `camelCase`
- 类/接口使用 `PascalCase`
- 使用严格 tsconfig 配置

## 常用命令

```bash
# 安装依赖
uv sync

# 运行开发服务器
uv run uvicorn app.main:app --reload

# 语法检查
uv run python3 -m compileall app

# 运行测试
uv run pytest
```

## 项目结构

```
mcp_api/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 入口和路由
│   ├── models/              # Pydantic 数据模型
│   ├── services/            # 业务逻辑服务
│   └── api/                 # API 路由模块
├── templates/               # Jinja2 HTML 模板
├── static/                  # 静态资源
│   ├── css/
│   └── ts/ 或 js/
├── tests/                   # 测试目录
├── pyproject.toml           # 项目配置
└── uv.lock                  # 依赖锁定
```

## MCP 协议参考

MCP（Model Context Protocol）是 Anthropic 提出的开放协议，用于标准化 AI 模型与外部数据源、工具的集成。

### 关键概念

1. **Server**: 提供上下文和工具的 MCP 服务端
2. **Client**: 连接 MCP Server 的客户端
3. **Resources**: 可被访问的数据资源
4. **Tools**: 可被调用的功能工具
5. **Prompts**: 可复用的提示模板

### 传输方式

- **stdio**: 标准输入输出（本地进程）
- **SSE**: Server-Sent Events（HTTP 流）
- **HTTP**: 标准 HTTP 请求

## 开发任务清单

### Phase 1: 核心框架
- [ ] 设计数据库模型（服务注册、配置、状态）
- [ ] 实现 MCP 服务注册 API
- [ ] 实现服务生命周期管理（上线/下线）
- [ ] 基础监控和日志收集

### Phase 2: 网关功能
- [ ] 实现 HTTPS 接入代理
- [ ] 实现 SSE 流式接入
- [ ] 请求路由和负载均衡
- [ ] 统一鉴权中间件

### Phase 3: 部署支持
- [ ] Docker 容器管理
- [ ] 沙箱环境支持
- [ ] 自动扩缩容

### Phase 4: SDK 和界面
- [ ] Python SDK 封装
- [ ] 管理 Web 界面
- [ ] 测试工具页面

## 注意事项

- 不要提交密钥或 `.env` 文件
- 所有 API 输入需要验证和清理
- 保持向后兼容性
- 编写清晰的测试用例
- 使用 Conventional Commits 提交格式

## 参考资源

- [MCP 官方文档](https://modelcontextprotocol.io/)
- [FastAPI 文档](https://fastapi.tiangolo.com/)
- [Anthropic MCP GitHub](https://github.com/modelcontextprotocol)
