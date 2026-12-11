# 本仓库如何运行、重启、打包和配置

这份指南按任务给命令。端口和脚本以当前仓库为准。通用安装见 [README.zh.md](README.zh.md) 和 [docs.openwebui.com](https://docs.openwebui.com/)。

本仓库本地开发用两个进程。浏览器打开 `http://localhost:6173`。API 在 `http://localhost:9090`。Vite 把 `/api`、`/ollama`、`/openai`、`/oauth`、`/ws` 转到后端。

## 准备

你需要这些工具。

- Python 3.12
- Node.js 22
- pnpm

在仓库根目录复制环境文件。不要把含密钥的 `.env` 提交进 git。

```bash
cp .env.example .env
```

本地开发在 `.env` 里至少设这些项。

```bash
PORT=9090
WEBUI_BACKEND_URL='http://localhost:9090'
CORS_ALLOW_ORIGIN='http://localhost:6173;http://localhost:9090'
```

`backend/dev.sh` 会覆盖 `CORS_ALLOW_ORIGIN`，写成 `http://localhost:6173;http://localhost:9090`。

## 第一次安装

在仓库根目录创建 Python 虚拟环境并安装后端依赖。

```bash
uv venv .venv --python 3.12
uv pip install -r backend/requirements.txt
```

没有 `uv` 时用标准 venv。

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
```

安装前端依赖。

```bash
nvm use 22.23.4
pnpm install
```

## 开发运行

开两个终端。都在仓库根目录。

终端 1 启动后端。脚本用项目 `.venv` 里的 uvicorn，监听 `PORT`（默认 9090），并打开 `--reload`。

```bash
./backend/dev.sh
```

终端 2 启动前端。需要 Node 22。`pnpm dev` 会拉 pyodide 并在 6173 启动 Vite。

```bash
nvm use 22.23.4
pnpm dev
```

打开 [http://localhost:6173](http://localhost:6173)。第一次访问会创建管理员账号。

确认后端存活。

```bash
curl -sf http://localhost:9090/health
```

确认数据库可达。

```bash
curl -sf http://localhost:9090/health/db
```

## 重启

先停旧进程，再按上一节重新启动。在对应终端按 `Ctrl+C`，然后再次运行 `./backend/dev.sh` 或 `pnpm dev`。

按改动类型决定重启哪一侧。

- 改 `.env` 里的进程环境变量。重启 `./backend/dev.sh`。
- 改 `ENABLE_PLUGINS`、`ENABLE_TOOLS`、`ENABLE_FUNCTIONS`、`ENABLE_TOOL_SERVERS`。重启后端。主开关会覆盖各功能开关。
- 改前端源码。Vite 热更新多数情况够用。整页黑屏闪一下时，重启 `pnpm dev` 或刷新浏览器。
- 只改管理后台里已保存的连接、模型和界面设置。不要重启。这些值写在持久配置里，启动后覆盖 `.env` 里同名项。

`backend/dev.sh` 带 `--reload`。改 Python 源码会自动重载。改 `.env` 不会自动重载。

## 配置模型与连接

聊天补全走 OpenAI 兼容接口时，在 `.env` 里设这些项，然后重启后端。

```bash
OPENAI_API_BASE_URL='http://host:port/v1'
OPENAI_API_KEY='your-key'
DEFAULT_MODELS='model-id'
```

管理员也可以在界面里加连接，路径是 **设置**、**管理员**、**连接**。保存后立即生效。界面里已保存的连接会盖过 `.env`。聊天模型列表来自这些连接返回的模型，不是「添加路由模型」。路由模型是另一套映射，不要把局域网 URL 填进那里。

Ollama 原生接口用 `OLLAMA_BASE_URL`。默认是 `http://localhost:11434`。不要把 `/v1` 接到这个变量上。

完整变量列表见 [.env.example](.env.example)。检索、分块、MFA 等项一旦写入持久配置，以后改 `.env` 不会改运行中的值。要改已写入的项，用管理后台，或清数据目录后按 `.env` 重新播种。

## 配置技能

技能是带 `SKILL.md` 的目录。Open WebUI 把它们当聊天说明用。Cursor 的 playbook、Task、Custom Mode 不会在这里执行。

### 在界面里管理

打开 [http://localhost:6173/workspace/skills](http://localhost:6173/workspace/skills)。用 **创建**、**导入**、**从 URL 导入**、**导入文件夹**。每个技能 id 只能是 `[a-z0-9_-]+`。单文件不超过 10 MiB。整个技能不超过 50 MiB。文件数不超过 1000。

### 用脚本导入 pstack 技能

先看会导入哪些目录，不调 API。

```bash
python3 scripts/import-pstack-skills.py --dry-run
```

默认源目录是 `~/.claude/plugins/cache/cursor-plugins/pstack/0.15.51/skills`。用 `PSTACK_SKILLS` 或 `--source` 改路径。

导入需要登录 JWT。在已登录的浏览器控制台执行 `localStorage.token`，复制结果。不要把 token 写进仓库。

```bash
WEBUI_URL=http://localhost:9090 WEBUI_TOKEN='你的token' \
	python3 scripts/import-pstack-skills.py --replace
```

`--replace` 会覆盖同 id 的技能。省略它时，已存在的 id 会失败并继续下一项。

核对导入结果。

```bash
curl -sf -H "Authorization: Bearer $WEBUI_TOKEN" \
	http://localhost:9090/api/v1/skills/ | python3 -m json.tool
```

## 打包

在仓库根目录构建前端静态资源。Node 需要较大堆内存。产物供后端在生产模式一并提供。

```bash
nvm use 22.23.4
pnpm build
```

只看构建后的前端，不经过 FastAPI。

```bash
pnpm preview
```

类型检查和导入检查。

```bash
pnpm check
```

## 单进程生产启动

先 `pnpm build`。后端默认端口是 8080。要沿用本地 9090，先导出 `PORT`。

```bash
export PORT=9090
./backend/start.sh
```

然后打开 `http://localhost:9090`。不要再开 `pnpm dev`。

## Docker

本仓库也带 Docker 入口。容器内应用端口是 8080。宿主机默认映射 3000。

```bash
./docker-run.sh
```

用 compose 时。

```bash
make install
```

停止。

```bash
make stop
```

重新构建并启动。

```bash
make startAndBuild
```

镜像标签和 GPU 选项见 [README.zh.md](README.zh.md)。

## 常见失败

后端报找不到 uvicorn。检查仓库根或 `backend/` 下是否有 `.venv`，并按「第一次安装」重建。

浏览器能开 6173，但接口 500 或连不上。确认 `./backend/dev.sh` 在跑，且 `.env` 里 `WEBUI_BACKEND_URL` 是 `http://localhost:9090`。

聊天模型选择器是空的。到 **设置**、**管理员**、**连接** 核对 Chat Completions 或 Ollama 是否可达。`.env` 里的 `OPENAI_API_*` 在界面已保存过连接后可能被忽略。

技能导入返回 401。重新从 `localStorage.token` 复制 JWT。
