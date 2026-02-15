# mcp_api

一个支持前后端的 Python 工程模板：
- 后端：FastAPI
- 前端：Jinja2 模板 + 静态资源（CSS/JS）

## 目录结构

```text
mcp_api/
  app/main.py
  templates/index.html
  static/css/styles.css
  static/js/app.js
  pyproject.toml
```

## 快速开始

```bash
cd /home/cetc52/code/work/mcp_api
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .
uvicorn app.main:app --reload
```

打开 `http://127.0.0.1:8000`。

## 可用接口

- `GET /api/health`
- `POST /api/echo`，body: `{"message":"hello"}`
