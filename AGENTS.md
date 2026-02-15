# 仓库指南

## 项目概述

本项目是一个 MCP 部署和管理平台，主要功能包括：

### 核心功能
1. **MCP 网关管理**
   - 支持 MCP 服务的上线、下线、监控和日志跟踪
   - 支持 HTTPS 和 SSE 两种接入方式
   - 完整的生命周期管理
   - 实时状态监控和性能指标

2. **灵活的部署方式**
   - 支持容器部署（如 Docker）
   - 支持沙箱环境部署
   - 多种隔离和运行时选项

3. **统一的鉴权与接入管理**
   - 统一的 MCP 服务接入鉴权
   - 标准化的接入方式和协议
   - 安全的访问控制

4. **多语言 SDK 支持**
   - 提供 Python SDK
   - 提供 Java SDK
   - 提供 Go SDK
   - 便于外部系统集成和使用 MCP 服务

5. **测试界面**
   - 提供统一的测试界面对不同的 MCP 进行测试验证
   - 测试前支持连通性检查提示
   - 便于快速诊断和问题排查

## 项目结构与模块组织
- `app/main.py`：FastAPI 入口点、API 路由和模板/静态文件挂载。
- `templates/`：服务端呈现的 HTML 模板（目前是 `index.html`）。
- `static/css/` 和 `static/ts/`：从 `/static` 提供的前端资源（TypeScript/JavaScript）。
- `pyproject.toml`：项目元数据和 Python 依赖。
- `uv.lock`：uv 依赖锁文件，确保可复现的环境。
- `README.md`：快速开始和 API 示例。
- `tests/`（推荐）：项目增长时在此处添加单元/集成测试。

将后端逻辑保留在 `app/` 中，避免将业务代码直接放在模板或浏览器脚本中。

## 构建、测试和开发命令
- `uv venv`：创建虚拟环境（uv 自动管理）。
- `uv sync`：安装和同步所有依赖（包括开发依赖）。
- `uv run uvicorn app.main:app --reload`：在 `http://127.0.0.1:8000` 运行本地开发服务器。
- `uv run python3 -m compileall app`：对后端代码进行快速语法验证。
- `uv run pytest`：运行测试（添加 `tests/` 目录后）。
- `uv pip compile`：更新依赖锁文件（在修改 pyproject.toml 后）。

## 编码风格与命名约定
- 对于新的 Python 代码，遵循 PEP 8，使用 4 个空格缩进和类型提示。
- 为 Python 函数/变量和模块名称使用 `snake_case`。
- 对于 TypeScript 代码，遵循 Google TypeScript 风格指南，使用 2 个空格缩进。
- 为 TypeScript 变量、函数使用 `camelCase`，为类和接口使用 `PascalCase`。
- 在 `/api/...` 下使用清晰的路由名称（例如 `/api/health`）。
- 前端文件使用小写名称（`styles.css`、`app.ts`）；使用 TypeScript 进行类型安全的开发。
- 前端代码应遵循 TypeScript 最佳实践，使用类型注解和严格的 tsconfig 配置。
- 保持 HTML 模板最小化；优先将可重用的后端逻辑移到 Python 模块中。

## 测试指南
- 框架：`pytest`（通过开发依赖配置）。
- 将测试放在 `tests/` 中，并将文件命名为 `test_*.py`。
- 按行为命名测试，例如 `test_health_returns_ok`。
- 对于 API 测试，使用 FastAPI 的测试客户端模式，涵盖成功和输入验证情况。

## 提交与拉取请求指南
- 目前没有提交历史；今后使用 Conventional Commits：
  - `feat: add echo validation`
  - `fix: handle empty message payload`
- PRs 应包括：
  - 变更内容的简洁摘要，
  - 测试证据（`pytest` 输出或手动 API 检查），
  - 适用于 UI/模板更改的截图/GIF，
  - 链接的问题/任务。

## 安全与配置提示
- 不要提交密钥或 `.env` 文件。
- 在添加数据库或外部集成之前，验证和清理请求输入。
