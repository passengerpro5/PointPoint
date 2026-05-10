# 指指点点 PointPoint

PointPoint 是面向第一届 AI 全栈黑客松 P0 赛题的通用教材知识整合工作台。它允许用户输入任意支持格式的教材，把教材解析为带出处的章节、chunk、原子知识点和图片 metadata，再构建单本知识图谱，跨教材做语义对齐、merge / keep / remove 决策和压缩统计，最后提供可交互图谱、citation RAG、教师反馈修改和整合报告。

本项目不是医学问答助手，也不提供诊断、处方或真实患者数据处理能力。当前第一版测试案例只使用 `01_局部解剖学.pdf` 和 `05_病理学.pdf` 两本书，用来验证“任意教材输入 -> 原子知识点/图片节点 -> 整合图谱”的产品链路；这些教材不是产品边界。

## 快速运行

建议先跑 smoke 数据确认环境，再跑完整教材解析。

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 1. 生成 smoke chunk 和 manifest
python3 scripts/extract_textbook_chunks.py \
  --include-books 局部解剖学,病理学 \
  --limit-pages 2 \
  --out data/textbook_chunks_smoke.jsonl \
  --manifest data/textbook_manifest_smoke.json

# 2. 搜索 smoke chunk，检查 page/book citation 是否可用
python3 scripts/search_textbook_chunks.py 炎症 \
  --chunks data/textbook_chunks_smoke.jsonl \
  --top-k 3

# 3. 生成完整本地解析数据
python3 scripts/extract_textbook_chunks.py \
  --include-books 局部解剖学,病理学 \
  --out data/textbook_chunks.jsonl \
  --manifest data/textbook_manifest.json

# 4. 生成每张教材图片的本地 metadata 清单，不导出图片字节
python3 scripts/extract_textbook_images.py \
  --include-books 局部解剖学,病理学 \
  --out data/textbook_images.jsonl \
  --manifest data/textbook_images_manifest.json
```

P0 完整版 demo 数据由 Builder Worker 生成到：

```text
web/data/pointpoint_demo.json
```

该文件是紧凑前端 payload，内部包含 `books`、`chunks`、`graph`、`integration`、`rag`、`report` 等逻辑区块。若后续拆分为多文件，建议保持这些区块名称不变。

约定 demo 生成命令：

```bash
python3 scripts/build_pointpoint_demo.py \
  --include-books 局部解剖学,病理学 \
  --chunks data/textbook_chunks_smoke.jsonl \
  --manifest data/textbook_manifest_smoke.json \
  --images data/textbook_images_smoke.jsonl \
  --out web/data/pointpoint_demo.json
```

## 启动生产 API 服务

PointPoint 现在以 FastAPI 常驻服务运行：同一个进程提供 `/api/*`、上传、任务轮询、RAG、教师反馈持久化，并托管 `web/` 前端。

**一键 Docker 启动：**

```bash
docker compose up --build
```

浏览器打开 `http://127.0.0.1:8000`，API 文档在 `http://127.0.0.1:8000/docs`。Compose 复用根目录 `Dockerfile`，只启动一个 FastAPI 服务，并把容器内 `/app/runtime` 持久化到 `pointpoint-runtime` volume。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
POINTPOINT_DEFAULT_PAYLOAD=web/data/pointpoint_public_demo.json \
  .venv/bin/uvicorn server.main:app --host 127.0.0.1 --port 8789
```

浏览器打开：

```text
http://127.0.0.1:8789
```

API 文档：

```text
http://127.0.0.1:8789/docs
```

上传限制由后端环境变量控制：

```bash
export POINTPOINT_MAX_UPLOAD_BYTES=1536MiB
export POINTPOINT_UPLOAD_PREFLIGHT_OVERHEAD_BYTES=8MiB
export POINTPOINT_UPLOAD_CHUNK_BYTES=32MiB
```

默认单文件接收上限是 1536MiB，覆盖赛方 7 本教材约 826MB 的输入规模并留出 multipart 开销。`GET /api/health` 会返回 `max_upload_bytes` 和当前 upload/parser limits；超限请求会返回 413，并带上配置上限、观测大小或 `Content-Length`。

上传接口：

```text
POST /api/projects/{project_id}/textbooks                 # 兼容现有 multipart/form-data
PUT  /api/projects/{project_id}/textbooks/raw?filename=... # 原始请求体流式落盘
POST /api/projects/{project_id}/textbooks/chunked/init     # 客户端分片上传初始化
PUT  /api/projects/{project_id}/textbooks/chunked/{upload_id}/parts/{part_index}
POST /api/projects/{project_id}/textbooks/chunked/{upload_id}/complete
```

这解决的是后端接收与落盘上限，不等于完整 1GB 解析流水线已经流式化。当前 PDF 解析仍是文件落盘后的后台任务，并通过 `POINTPOINT_PDF_TEXT_MAX_PAGES`、`POINTPOINT_PDF_IMAGE_MAX_PAGES`、`POINTPOINT_PDF_IMAGE_MAX_RECORDS` 和图片资产开关控制耗时与派生 artifact。公开宣称 1GB 级分析前，还需要在最终部署平台验证反向代理 body limit、请求超时、持久磁盘空间、SQLite/DB 路径和代表性大文件 smoke test。

运行时持久化采用三层结构：

- 主 SQLite：`runtime/pointpoint.sqlite3`，保存项目、上传文件、任务状态、artifact 注册表、RAG 查询日志、教师反馈日志和教师/system 消息流。
- 项目 artifact：`runtime/artifacts/{project_id}/`，保存图谱 payload、解析 chunks、图片 metadata、section summary 和报告状态；`GET /api/projects/{project_id}/artifacts` 可查看已生成 artifact。
- 项目检索索引：`runtime/artifacts/{project_id}/source/retrieval_index.sqlite` 与 `retrieval_aliases.json`，用于 FTS5/BM25、alias/RRF 和可选 embedding 缓存。

这是一套面向比赛 P0 的 artifact-first 架构：它能支撑上传、图谱、RAG、反馈和报告链路，并保持公开仓库不包含教材全文。长期生产化时，应把 SQLite control plane 迁移到托管数据库，把教材和图片资产放入对象存储，并按需要接入 FAISS/Chroma/Qdrant 等向量库。

审计/演示接口：

```text
GET /api/projects/{project_id}/artifacts
GET /api/projects/{project_id}/rag/logs
GET /api/projects/{project_id}/feedback/messages
```

可选 LLM 合成配置。未配置时，RAG 仍会在服务端执行 FTS5/BM25 + alias + RRF 检索、citation 组装，并明确返回 `llm_synthesis: not_configured`：

```bash
export POINTPOINT_LLM_BASE_URL=https://your-openai-compatible-endpoint/v1
export POINTPOINT_LLM_API_KEY=...
export POINTPOINT_LLM_MODEL=...
```

LUI 对话使用项目知识库检索结果作为上下文，并在有 Codex local / OpenAI-compatible Responses API 时调用 `gpt-5.5` + reasoning `high` 生成回答，同时返回可自动聚焦的图谱节点动作。未配置 Codex local 时，接口仍返回知识库检索回答、引用和确定性节点调度，并明确返回 `lui.status: not_configured`：

```bash
export POINTPOINT_CODEX_LOCAL_BASE_URL=http://127.0.0.1:<port>/v1
export POINTPOINT_CODEX_LOCAL_API_KEY=    # 本地服务不需要鉴权时可留空
export POINTPOINT_LUI_MODEL=gpt-5.5
export POINTPOINT_LUI_REASONING_EFFORT=high
```

接口：

```text
POST /api/projects/{project_id}/lui/query
```

可选 AiHubMix / OpenAI-compatible embedding 增强。开启后，构建检索索引时会把 chunk 的短上下文发送到 embedding endpoint，向量缓存进私有 SQLite；查询时只发送问题文本，并与 BM25/alias 结果做 RRF 融合。未开启或调用失败时自动回退到本地确定性检索：

```bash
export POINTPOINT_MODEL_BASE_URL=https://aihubmix.com/v1
export POINTPOINT_MODEL_API_KEY=...
export POINTPOINT_EMBEDDING_MODEL=text-embedding-v4
export POINTPOINT_EMBEDDING_DIMENSIONS=1024
export POINTPOINT_EMBEDDING_ENABLED=1

.venv/bin/python scripts/build_retrieval_index.py \
  --chunks data/textbook_chunks.jsonl \
  --out data/retrieval_index.sqlite \
  --alias-out data/retrieval_aliases.json \
  --include-books '局部解剖学,病理学' \
  --with-embeddings \
  --embedding-dimensions 1024 \
  --smoke-query 炎症
```

可选 Codex 本地 VLM/OCR 配置。用于私有 runtime 图片资产的语义理解，默认模型为 `gpt-5.5`，reasoning effort 为 `high`：

```bash
export POINTPOINT_CODEX_LOCAL_BASE_URL=http://127.0.0.1:<port>/v1
export POINTPOINT_CODEX_LOCAL_API_KEY=    # 本地服务不需要鉴权时可留空
export POINTPOINT_VLM_MODEL=gpt-5.5
export POINTPOINT_VLM_REASONING_EFFORT=high
```

接口：

```text
POST /api/projects/{project_id}/images/{image_id}/analyze
```

图谱主舞台已全量接入 AntV G6 v5，通过 CDN 加载 `@antv/g6@5.1.1`，不需要本地 npm 构建。G6 负责节点/边渲染、力导向布局、拖拽、缩放、重排、小地图、tooltip、节点高亮和教师反馈后的图谱状态同步。API 不可用时，前端回退到 `web/data/pointpoint_public_demo.json` 合成公开样例。

## 数据准备

本地教材放在 `textbooks/`。产品能力面向任意教材输入，脚本通过输入目录和 `--include-books` 控制本轮处理哪些教材。第一版测试案例只跑两本 PDF：

- `01_局部解剖学.pdf`
- `05_病理学.pdf`

赛方提供的其他教材可以作为后续回归或扩展测试材料，但不代表系统输入上限。

当前可生成的本地解析 artifact：

- `data/textbook_manifest.json`：解析清单，教材数量、页数、chunk 数由本次输入和 `--include-books` 决定。
- `data/textbook_chunks.jsonl`：完整 chunk 数据，包含 `book`、`page`、`chunk_index`、`text`、`char_count`。
- `data/textbook_images.jsonl`：完整图片 metadata 清单，包含每个 PDF image object 的 `book`、`page`、`image_index`、尺寸、格式、字节数；默认不保存图片文件。
- `data/textbook_manifest_smoke.json`：每本前 2 页 smoke 解析清单。
- `data/textbook_chunks_smoke.jsonl`：smoke chunk 数据，用于快速开发和公开 demo 脱敏替代。
- `data/textbook_images_smoke.jsonl`：smoke 图片 metadata，用于快速验证图片节点链路。

当前 demo 的原子层会写入 `web/data/pointpoint_demo.json`：

- `atomic.knowledgePoints`：每条可教学知识点生成一个原子知识点节点，保留教材、页码、chunk 和句段出处。
- `atomic.imageFigures`：每个 pypdf 可枚举的 PDF image object 生成一个图片节点。
- `atomic.edges`：知识点到概念、图片到同页知识点的关联边。

## 目录结构

```text
.
├── README.md
├── PLANS.md
├── AGENTS.md
├── data/
│   ├── textbook_manifest.json
│   ├── textbook_manifest_smoke.json
│   ├── textbook_images.jsonl
│   ├── textbook_images_manifest.json
│   ├── textbook_chunks.jsonl
│   └── textbook_chunks_smoke.jsonl
├── docs/
│   ├── 需求分析.md
│   ├── 系统设计.md
│   ├── Agent 架构说明.md
│   ├── ops/
│   └── research/
├── report/
│   └── 整合报告.md
├── server/
│   ├── main.py
│   ├── services.py
│   ├── db.py
│   ├── config.py
│   └── schemas.py
├── scripts/
│   ├── extract_textbook_chunks.py
│   ├── search_textbook_chunks.py
│   └── search_hackathon_reference.py
├── textbooks/
└── web/
    ├── index.html
    ├── styles.css
    ├── app.js
    └── data/
        └── pointpoint_demo.json
        └── pointpoint_public_demo.json
```

`web/data/pointpoint_public_demo.json` 是可公开发布的合成默认 payload。`web/data/pointpoint_demo.json` 如果来自真实教材抽取，必须留在本地或私有运行时，不应推送到公开 GitHub。

## 公开仓库注意事项

不要提交教材 PDF，也不要提交包含完整教材正文的 `data/textbook_chunks*.jsonl`。部署和 GitHub 发布步骤见 `docs/deployment-runbook.md`。当前 `.gitignore` 已排除：

```text
*.pdf
textbooks/*.pdf
textbook/*.pdf
data/textbook_chunks*.jsonl
data/textbook_manifest*.json
data/textbook_images*.jsonl
data/textbook_images_manifest*.json
data/textbook_image_assets/
docs/ops/evidence/*.png
runtime/
uploads/
output/
*.sqlite
*.sqlite3
*.db
.env
.env.*
```

公开仓库建议提交：

- 源代码、README、需求/系统/Agent 文档、整合报告。
- `web/data/pointpoint_public_demo.json` 和不含全文的 smoke metadata。
- 能复现解析流程的脚本。

公开部署默认使用合成 demo。用户上传的教材、生成的 chunks、图片 metadata、可选私有图片资产、SQLite 和 artifact 都进入 `runtime/`，不进入仓库。上传 PDF 生成图谱时，可枚举的 JPEG/JP2/JBIG2 图片会导出到项目私有 runtime，并通过 `/api/projects/{project_id}/images/{image_id}/asset` 在权限检查后服务；公开 demo 仍不包含图片字节。

## 部署

当前项目是常驻 FastAPI API 服务，容器内同时托管前端静态文件。Render/Railway/Fly 均使用仓库根目录 Dockerfile。

```bash
# 本地 API 预览
POINTPOINT_DEFAULT_PAYLOAD=web/data/pointpoint_public_demo.json \
  .venv/bin/uvicorn server.main:app --host 127.0.0.1 --port 8789

# Docker 预览
docker build -t pointpoint-api:local .
docker run --rm -p 8000:8000 pointpoint-api:local
```

平台配置文件：

- `render.yaml`：Render Docker Web Service，健康检查 `/api/health`。
- `railway.json`：Railway Dockerfile 部署，健康检查 `/api/health`。
- `fly.toml`：Fly.io Dockerfile 部署，容器端口 `8000`。
