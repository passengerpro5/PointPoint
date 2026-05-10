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

可选 LLM 合成配置。未配置时，RAG 仍会在服务端执行 hybrid keyword + hashed embedding 检索、rerank 和 citation 组装，并明确返回 `llm_synthesis: not_configured`：

```bash
export POINTPOINT_LLM_BASE_URL=https://your-openai-compatible-endpoint/v1
export POINTPOINT_LLM_API_KEY=...
export POINTPOINT_LLM_MODEL=...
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
