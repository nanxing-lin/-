# ScriptToShoot

影视项目前期开发 Agent。当前版本是第一条最小闭环：

```text
上传剧本 -> 文档解析 -> 场景结构化 -> 场景/分镜/连续性结果 -> 导出
```

## 技术栈

- 前端：React + Vite + TypeScript（VS Code）
- 后端：FastAPI + Python 3.13+（PyCharm，当前环境已用 3.14 验证）
- 数据：本地内存存储 + 上传文件落盘
- Agent：当前为可替换的 Mock 工作流，后续接入 LangGraph

## 目录

```text
film-agent/
├─ backend/       # PyCharm 打开
├─ frontend/      # VS Code 打开
├─ samples/       # 示例剧本
├─ docs/
└─ README.md
```

## 后端启动（PyCharm）

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- API 文档：http://127.0.0.1:8000/docs
- 健康检查：http://127.0.0.1:8000/api/v1/health

## 前端启动（VS Code）

```powershell
cd frontend
npm install
npm run dev
```

打开 http://localhost:5173。

Vite 会把 `/api` 代理到 `http://127.0.0.1:8000`，开发时前后端分别启动即可。

## 当前 API

| 方法 | 路径 | 用途 |
|---|---|---|
| GET | `/api/v1/health` | 健康检查 |
| POST | `/api/v1/projects` | 创建项目 |
| POST | `/api/v1/projects/{id}/script` | 上传剧本 |
| POST | `/api/v1/projects/{id}/analyze` | 启动分析任务 |
| GET | `/api/v1/jobs/{job_id}` | 查询任务 |
| GET | `/api/v1/projects/{id}` | 获取项目结果 |
| PATCH | `/api/v1/scenes/{scene_id}` | 编辑场景 |
| GET | `/api/v1/projects/{id}/export?format=md` | 导出 Markdown |
| GET | `/api/v1/projects/{id}/export?format=csv` | 导出 CSV |

## 测试

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -q
```

## 下一步

1. 把 Mock 工作流替换为 LangGraph 状态机。
2. 增加角色/道具编辑与单场分镜重生成。
3. 用 SQLite 替换内存存储。
4. 增加 Trace JSONL、Bad Case 回归测试和真实模型 Provider。


