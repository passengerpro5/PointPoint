# Worker 1: 提交与部署工程 Runbook

Date: 2026-05-10

本文档只覆盖下半场的 **GitHub public 提交、公开部署、公网 smoke、证据回填**。当前判断很明确：PointPoint 已经有 FastAPI 服务、公开合成 demo、上传/任务/RAG/feedback 本地 smoke 证据，所以下半场第一优先级不是继续扩功能，而是先保证评审能打开公开仓库和公网 URL。

## 0. 当前执行判断

P0 顺序：

1. 先保 GitHub public：只提交代码、文档、public-safe payload，不能提交赛题 PDF、教材 PDF、真实教材全文、运行时数据库、上传文件、私有 demo。
2. 再保公网部署：Render/Railway/Fly 三选一，优先 Render，因为仓库已带 `render.yaml`，Docker build 由平台完成，路径最短。
3. 最后做公网 smoke：必须覆盖 `/api/health`、`/docs`、首页、public demo graph、项目创建、上传、任务、RAG、feedback。
4. smoke 通过后，把 GitHub URL、公网 URL、commit hash、平台 build 信息、逐项 smoke 结果写回 `docs/ops/evidence-index.md`。

不要假设已经有公网部署。即使 remote 已存在，也必须在最终提交前确认 remote、分支、staged files 和 public URL。

## 1. 绝不能进公开仓库的文件

如果下列任何文件出现在 `git add -n .` 或 `git diff --cached --name-only` 中，立即停止，不要 commit：

- `*.pdf`，包括 `第一届AI全栈黑客松赛题.pdf`、教材 PDF、导出的报告 PDF。
- `textbooks/*.pdf`、`textbook/*.pdf`。
- `data/textbook_chunks*.jsonl`：完整教材正文 chunk。
- `data/textbook_manifest*.json`：完整解析清单。
- `data/textbook_images*.jsonl`、`data/textbook_images_manifest*.json`、`data/textbook_image_assets/`：图片 metadata 或图片资产。
- `data/retrieval_index*.sqlite`、`data/retrieval_aliases*.json`：本地检索索引或别名表。
- `web/data/pointpoint_demo.json`：如果来自真实教材抽取，必须留在本地。
- `runtime/`、`uploads/`、`tmp/`、`temp/`。
- `output/`、`output/pdf/*.pdf`。
- `*.sqlite`、`*.sqlite3`、`*.db`、`*.duckdb`、`*.parquet`、`*.feather`。
- `.env`、`.env.*`、`*.pem`、`*.key`、`*.cert`、`*.crt`、`*.p12`、`*.pfx`。
- 文件名包含 `secret`、`secrets` 的本地凭据或配置。
- `docs/ops/evidence/*.png|jpg|jpeg|webp`，除非总控明确确认图片只含公开合成 demo 且允许提交；默认不提交。

允许公开的关键文件：

- `server/`、`scripts/`、`web/index.html`、`web/styles.css`、`web/app.js`。
- `web/data/pointpoint_public_demo.json`。
- `README.md`、`docs/*.md`、`report/整合报告.md`、部署配置文件。
- 本 runbook 和其他 public-safe 工程文档。

## 2. Git preflight

在仓库根目录执行：

```bash
pwd
git status --short --ignored
git branch --show-current
git remote -v
```

确认工作目录是：

```text
/Users/zhuyicheng/Codex Project/浙大极速黑客松
```

确认 remote。当前状态说明 remote 已存在，但仍需最终确认：

```bash
git remote get-url origin
git ls-remote --heads origin main
```

如果 `origin` 不存在，先不要随便创建到错误仓库；向总控确认 GitHub owner/repo 后再执行：

```bash
git remote add origin git@github.com:<owner>/<repo>.git
```

### 2.1 语法与配置检查

```bash
python3 -m py_compile scripts/*.py server/*.py
node --check web/app.js
python3 -m json.tool railway.json >/dev/null
python3 -m json.tool web/data/pointpoint_public_demo.json >/dev/null
```

`render.yaml` 和 `fly.toml` 当前是平台配置文件。若机器上有对应解析工具，可额外检查：

```bash
ruby -e 'require "yaml"; YAML.load_file("render.yaml"); puts "render yaml ok"'
python3 - <<'PY'
import tomllib
tomllib.load(open("fly.toml", "rb"))
print("fly toml ok")
PY
```

### 2.2 dry-run staging

先 dry-run，不要直接 `git add .`：

```bash
git add -n . | tee /tmp/pointpoint-git-add-dryrun.txt
```

检查 dry-run 里是否出现禁止文件：

```bash
rg -n "(\.pdf|^add 'textbooks/|^add 'textbook/|data/textbook_chunks|data/textbook_manifest|data/textbook_images|data/textbook_image_assets|data/retrieval_index|data/retrieval_aliases|web/data/pointpoint_demo\.json|runtime/|uploads/|output/|\.sqlite|\.sqlite3|\.db|\.env|secret|secrets|docs/ops/evidence/.*\.(png|jpg|jpeg|webp))" /tmp/pointpoint-git-add-dryrun.txt
```

期望：这条 `rg` 没有输出。若有输出，先修 `.gitignore` 或从 staging 方案里移除，不要提交。

再查未跟踪但被忽略的高风险文件，确认它们确实处于 ignored 状态：

```bash
git status --short --ignored | rg "(\.pdf|textbooks/|textbook/|data/textbook_chunks|data/textbook_manifest|data/textbook_images|data/retrieval_index|web/data/pointpoint_demo\.json|runtime/|uploads/|output/|\.sqlite|\.db|\.env|docs/ops/evidence/)"
```

这里看到 `!!` ignored 是正常的；看到 `??` 未跟踪则不正常，需要确认是否会被误提交。

### 2.3 正式 staging 后再查一次

```bash
git add .
git diff --cached --name-only | tee /tmp/pointpoint-staged-files.txt
```

检查禁止文件：

```bash
rg -n "(\.pdf|^textbooks/|^textbook/|data/textbook_chunks|data/textbook_manifest|data/textbook_images|data/textbook_image_assets|data/retrieval_index|data/retrieval_aliases|web/data/pointpoint_demo\.json|runtime/|uploads/|output/|\.sqlite|\.sqlite3|\.db|\.env|secret|secrets|docs/ops/evidence/.*\.(png|jpg|jpeg|webp))" /tmp/pointpoint-staged-files.txt
```

期望：没有输出。

检查是否已有高风险文件被历史跟踪：

```bash
git ls-files | rg "(\.pdf|^textbooks/|^textbook/|data/textbook_chunks|data/textbook_manifest|data/textbook_images|data/textbook_image_assets|data/retrieval_index|data/retrieval_aliases|web/data/pointpoint_demo\.json|runtime/|uploads/|output/|\.sqlite|\.sqlite3|\.db|\.env|secret|secrets|docs/ops/evidence/.*\.(png|jpg|jpeg|webp))"
```

期望：没有输出。若有输出，说明风险文件已经被 Git 跟踪，必须先请总控确认清理方式，不能在 Worker 之间互相回滚。

### 2.4 staged diff secret scan

```bash
git diff --cached | rg -n "(sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{20,}|api[_-]?key|secret|token|password|BEGIN (RSA |OPENSSH |PRIVATE )?KEY)"
```

期望：没有真实 secret。若只命中文档里的占位词，例如 `<API_KEY>`、`POINTPOINT_LLM_API_KEY`，人工确认后可以继续；如果命中真实值，立刻停止。

## 3. 本地服务 smoke

如果 `.venv` 未准备：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

启动本地 FastAPI：

```bash
POINTPOINT_DEFAULT_PAYLOAD=web/data/pointpoint_public_demo.json \
  .venv/bin/uvicorn server.main:app --host 127.0.0.1 --port 8789
```

另开终端检查：

```bash
curl -fsS http://127.0.0.1:8789/api/health
curl -fsS http://127.0.0.1:8789/api/projects
curl -fsS http://127.0.0.1:8789/api/demo | python3 -m json.tool >/tmp/pointpoint-local-demo.json
curl -fsS -X POST http://127.0.0.1:8789/api/projects/default/rag/query \
  -H 'content-type: application/json' \
  -d '{"question":"什么是知识图谱？","top_k":3}' | python3 -m json.tool
```

浏览器检查：

- `http://127.0.0.1:8789/` 能打开首页。
- `http://127.0.0.1:8789/docs` 能打开 OpenAPI 文档。
- 首页能加载 public demo graph；如果图谱区域空白，优先看浏览器 console 是否是 CDN 加载失败。

## 4. commit / push 流程

确认 staged 文件列表：

```bash
git status --short
git diff --cached --stat
```

建议 commit message：

```bash
git commit -m "Stabilize PointPoint submission deployment"
```

确认分支并 push：

```bash
git branch --show-current
git branch -M main
git push -u origin main
```

push 后记录：

```bash
git rev-parse HEAD
git remote get-url origin
```

如果 push 失败：

- 认证失败：切换到已有 GitHub 登录方式或 SSH key；不要把 token 写入仓库。
- protected branch：创建临时分支并让总控合并。
- remote 指向错误仓库：停止，找总控确认，不要强推。

## 5. 部署路径选择

### 推荐：Render

推荐 Render 作为最快路径：

- 仓库已有 `render.yaml`。
- 使用 Docker runtime，health check 已是 `/api/health`。
- 不要求本地 Docker 可用，Render 可从 GitHub remote build。
- 免费 web service 足够完成评审访问和 smoke。

操作：

1. 在 Render 选择从 GitHub repo 创建 Web Service，或导入 blueprint。
2. 确认 service 类型是 Docker web service。
3. 确认 health check path：

```text
/api/health
```

4. 确认 env：

```text
POINTPOINT_RUNTIME_DIR=/app/runtime
POINTPOINT_DEFAULT_PAYLOAD=/app/web/data/pointpoint_public_demo.json
```

5. 如果评审需要上传项目在重启后仍存在，给 `/app/runtime` 挂 persistent disk。若只做即时 smoke，ephemeral runtime 可以先用，但必须在证据里写清楚“上传数据不保证跨重启持久”。
6. 部署完成后复制公网 URL，例如：

```text
https://pointpoint.onrender.com
```

7. 进入第 6 节公网 smoke。

### 备选 A：Railway

适合已有 Railway 登录态、想快速从 CLI 部署：

```bash
railway login
railway link
railway up
```

确认 `railway.json`：

- builder: `DOCKERFILE`
- healthcheckPath: `/api/health`
- restartPolicyType: `ON_FAILURE`

部署后在 Railway 控制台生成 public domain，再进入公网 smoke。

注意：如果没有 Railway volume 或外部数据库，`runtime/` 可能随重启丢失。public demo 不受影响，上传项目持久性受影响。

### 备选 B：Fly.io

适合需要更明确地区域和 volume 控制：

```bash
fly auth login
fly launch --no-deploy --name <unique-app-name>
fly volumes create pointpoint_runtime --size 1 --region hkg
fly deploy
```

`fly.toml` 默认：

- `primary_region = "hkg"`
- 容器内部端口 `8000`
- `min_machines_running = 1`

如果 `pointpoint` app 名已被占用，先改 `fly.toml` 中的 `app = "pointpoint"` 为唯一名称，再 deploy。

## 6. 公网 smoke checklist

先设置公网 base URL：

```bash
export BASE="https://<public-deploy-url>"
```

### 6.1 基础入口

```bash
curl -fsS "$BASE/api/health" | tee /tmp/pointpoint-public-health.json
curl -fsSI "$BASE/docs" | tee /tmp/pointpoint-public-docs.headers
curl -fsSI "$BASE/" | tee /tmp/pointpoint-public-home.headers
```

通过标准：

- `/api/health` 返回 2xx 且 JSON 可读。
- `/docs` 返回 2xx。
- `/` 返回 2xx。

### 6.2 OpenAPI 路径确认

不同 worker 可能已经改过 API schema。执行具体项目/上传/任务 smoke 前，先导出 OpenAPI，确认当前公网服务的实际路径：

```bash
curl -fsS "$BASE/openapi.json" > /tmp/pointpoint-public-openapi.json
python3 - <<'PY'
import json
p = json.load(open("/tmp/pointpoint-public-openapi.json"))["paths"]
for path, methods in sorted(p.items()):
    if any(key in path.lower() for key in ["demo", "project", "upload", "task", "graph", "rag", "feedback"]):
        print(path, ",".join(sorted(methods)))
PY
```

下面命令按当前已知 API 形态写。如果返回 `404` 或 `422`，不要猜；打开 `$BASE/docs`，按 OpenAPI schema 调整 request body，再把最终可用命令写入 evidence。

### 6.3 public demo graph

API payload 检查：

```bash
curl -fsS "$BASE/api/demo" > /tmp/pointpoint-public-demo.json
python3 - <<'PY'
import json
d = json.load(open("/tmp/pointpoint-public-demo.json"))
print("top keys:", sorted(d.keys()))
graph = d.get("graph") or {}
nodes = graph.get("nodes") or d.get("nodes") or []
edges = graph.get("edges") or d.get("edges") or []
print("nodes:", len(nodes), "edges:", len(edges))
assert len(nodes) >= 2
PY
```

浏览器检查：

- 打开 `$BASE/`。
- 图谱区域有节点和边，不是空白。
- 可缩放、拖拽或点击节点。
- 右侧信息面板能显示节点/决策/RAG/反馈中的至少一种。

### 6.4 项目创建

优先使用 OpenAPI 中的精确 schema。当前预期形态：

```bash
export PROJECT_ID="public-smoke-$(date +%Y%m%d%H%M%S)"
curl -fsS -X POST "$BASE/api/projects" \
  -H 'content-type: application/json' \
  -d "{\"project_id\":\"$PROJECT_ID\",\"name\":\"Public smoke $PROJECT_ID\"}" \
  | tee /tmp/pointpoint-public-project-create.json
```

如果服务自动生成 project id，则改用 `/docs` 中的 schema，并把返回的 id 写入：

```bash
export PROJECT_ID="<id-from-response>"
```

通过标准：

- 返回 2xx。
- 响应里能看到 project id 或项目名称。
- 后续上传/任务/RAG 都使用同一个 project id。

### 6.5 上传 smoke

用合成 Markdown，不要上传真实教材或赛题 PDF 做公网 smoke：

```bash
cat >/tmp/pointpoint-smoke.md <<'EOF'
# 合成教材片段 A

炎症反应通常包含血管反应、细胞渗出和组织修复三个教学层次。

# 合成教材片段 B

知识图谱可以把概念、证据、章节和教师反馈连接起来，帮助学生比较不同教材的表述差异。
EOF
```

当前预期上传形态可能是 multipart。先以 `/docs` 为准；若路径为 `/api/projects/{project_id}/uploads`，执行：

```bash
curl -fsS -X POST "$BASE/api/projects/$PROJECT_ID/uploads" \
  -F "files=@/tmp/pointpoint-smoke.md;type=text/markdown" \
  | tee /tmp/pointpoint-public-upload.json
```

通过标准：

- 返回 2xx。
- 响应包含上传文件名、文件 id、项目 id 或后续 task 信息。
- 不要求跨平台重启后仍持久，除非部署平台已经挂载 persistent disk。

### 6.6 graph task smoke

任务路径以 `/docs` 为准。当前预期形态：

```bash
curl -fsS -X POST "$BASE/api/projects/$PROJECT_ID/tasks/graph" \
  -H 'content-type: application/json' \
  -d '{}' | tee /tmp/pointpoint-public-task-create.json
```

从响应里取 task id。若没有 `jq`，用 Python：

```bash
export TASK_ID="$(python3 - <<'PY'
import json
d = json.load(open("/tmp/pointpoint-public-task-create.json"))
print(d.get("task_id") or d.get("id") or "")
PY
)"
echo "$TASK_ID"
```

轮询任务：

```bash
for i in 1 2 3 4 5 6 7 8 9 10; do
  curl -fsS "$BASE/api/projects/$PROJECT_ID/tasks/$TASK_ID" | tee /tmp/pointpoint-public-task-status.json
  python3 - <<'PY'
import json
d = json.load(open("/tmp/pointpoint-public-task-status.json"))
print(d.get("status") or d.get("state") or d)
PY
  sleep 3
done
```

通过标准：

- 任务最终进入 `succeeded`、`completed`、`done` 或 OpenAPI 定义的成功状态。
- 若小样本节点少或压缩比不达标，不算部署失败；记录为 public smoke limitation。

读取项目图谱：

```bash
curl -fsS "$BASE/api/projects/$PROJECT_ID/graph" | tee /tmp/pointpoint-public-project-graph.json
```

### 6.7 RAG smoke

```bash
curl -fsS -X POST "$BASE/api/projects/$PROJECT_ID/rag/query" \
  -H 'content-type: application/json' \
  -d '{"question":"炎症反应有哪些教学层次？","top_k":3}' \
  | tee /tmp/pointpoint-public-rag.json
```

通过标准：

- 返回 2xx。
- 响应包含 answer、citations、chunks、sources 或等价字段。
- 如果 `llm_synthesis` 是 `not_configured`，不算失败；这是可接受的 deterministic fallback，但要记录。
- 至少有 1 条 citation 或 evidence 指向刚才上传的合成内容，或 public demo 的合成 citation。

### 6.8 feedback smoke

先从图谱或 demo payload 取一个 decision id：

```bash
python3 - <<'PY'
import json
for path in ["/tmp/pointpoint-public-project-graph.json", "/tmp/pointpoint-public-demo.json"]:
    try:
        d = json.load(open(path))
    except FileNotFoundError:
        continue
    integration = d.get("integration") or {}
    decisions = integration.get("decisions") or d.get("decisions") or []
    if decisions:
        print(decisions[0].get("id") or decisions[0].get("decision_id") or "")
        break
PY
```

设置：

```bash
export DECISION_ID="<decision-id-from-previous-command>"
```

反馈路径以 `/docs` 为准。当前预期形态：

```bash
curl -fsS -X POST "$BASE/api/projects/$PROJECT_ID/feedback" \
  -H 'content-type: application/json' \
  -d "{\"decision_id\":\"$DECISION_ID\",\"action\":\"approve\",\"comment\":\"Public smoke feedback\"}" \
  | tee /tmp/pointpoint-public-feedback.json
```

通过标准：

- 返回 2xx。
- 响应能看到 feedback 被记录，或对应 decision 状态变化。
- 前端刷新后能看到反馈状态同步，至少不报错。

## 7. 失败应急

### 7.1 Docker 不可用

症状：

- 本地 `docker build` 失败。
- Docker Desktop 未启动。
- Apple Silicon/平台镜像问题。

处理：

1. 不要把本地 Docker 作为唯一门槛。先跑 Python 语法检查、本地 uvicorn smoke。
2. 使用 Render 或 Railway 从 GitHub remote build。
3. 在 evidence 中记录“未做本地 Docker build，使用平台 Docker build log 作为部署证据”。
4. 如果平台 build 也失败，优先看 `requirements.txt` 安装日志和 Python 版本，不要改大架构。

### 7.2 CDN 失败导致图谱空白

当前前端通过 CDN 加载 AntV G6。症状：

- `/api/demo` 正常。
- 首页打开但图谱区域空白。
- 浏览器 console 出现 `@antv/g6`、`lucide`、`Floating UI` 等加载失败。

处理：

1. 先确认 API payload 正常：

```bash
curl -fsS "$BASE/api/demo" > /tmp/pointpoint-public-demo.json
```

2. 刷新浏览器、换网络、清缓存。
3. 如果评审网络可能阻断 CDN，短期方案是把页面仍可展示的文字/表格/RAG/反馈 smoke 作为证据；中期方案由前端 worker vendor 依赖或加无 G6 fallback。
4. 不要在提交/部署主线中临时大改图谱架构。

### 7.3 平台无持久盘

症状：

- 上传后能生成图谱，但服务重启后项目丢失。
- SQLite 或 `runtime/artifacts` 回到初始状态。

处理：

1. public demo 不依赖持久盘，可以继续作为评审默认入口。
2. 上传 smoke 必须在同一次部署生命周期内完成。
3. 若平台支持，挂载 `/app/runtime`：
   - Render: persistent disk path `/app/runtime`。
   - Railway: volume 挂到 runtime 路径。
   - Fly: volume 挂到 `/app/runtime`。
4. 如果来不及挂盘，在 evidence 中明确：当前公网 demo 可用，上传项目为 ephemeral smoke，不保证跨重启持久。

### 7.4 API key 未配置

症状：

- RAG 返回 `llm_synthesis: not_configured`。
- VLM/OCR 接口无法调用外部模型。

处理：

1. 当前提交主线允许无 API key。RAG 应回退到 hybrid keyword + citation/template 组装。
2. 不要把 API key 写入仓库、README 示例或 evidence。
3. 如果总控提供 key，只在平台环境变量里设置：

```text
POINTPOINT_LLM_BASE_URL
POINTPOINT_LLM_API_KEY
POINTPOINT_LLM_MODEL
POINTPOINT_CODEX_LOCAL_BASE_URL
POINTPOINT_CODEX_LOCAL_API_KEY
POINTPOINT_VLM_MODEL
POINTPOINT_VLM_REASONING_EFFORT
```

4. 设置后重新跑 RAG smoke，并记录“LLM configured / not configured”，不要记录 secret 值。

### 7.5 上传不持久或上传失败

症状：

- multipart 上传 4xx/5xx。
- 文件上传成功但 task 找不到文件。
- 重启后上传项目消失。

处理：

1. 先用合成 `.md` 或 `.txt`，不要用大 PDF 排查基础链路。
2. 打开 `$BASE/docs` 确认上传字段名，常见差异是 `file` vs `files`。
3. 检查平台日志中 `/app/runtime` 是否可写。
4. 没有持久盘时，只要求当前生命周期 smoke 通过；跨重启持久性写成限制。
5. 如果上传始终失败，至少保留 public demo graph + RAG + feedback 的 smoke 证据，并把上传失败原因写入 risk。

## 8. 完成定义

Worker/总控完成提交部署时，必须能回答下面问题：

- GitHub public repo URL 是什么？
- 部署平台是哪一个：Render、Railway、Fly？
- 公网 URL 是什么？
- 当前 commit hash 是什么？
- `/api/health` 是否 2xx？
- `/docs` 是否 2xx？
- 首页是否 2xx 且能看到 public demo graph？
- 是否完成项目创建？
- 是否完成合成 Markdown/TXT 上传？
- 是否完成 graph task，任务状态是什么？
- 是否完成 RAG query，返回了几条 citation/evidence？
- 是否完成 feedback，反馈作用到哪个 decision id？
- 是否配置 persistent disk？如果没有，上传数据是否标注为 ephemeral？
- 是否配置 LLM/API key？如果没有，RAG fallback 是否正常？
- 是否发现 CDN 风险？

## 9. 证据回填到 `docs/ops/evidence-index.md`

部署 smoke 完成后，向 `docs/ops/evidence-index.md` 增加一条或多条证据记录。至少包含：

```text
Date: 2026-05-10
Scope: P0 public submission/deploy smoke
GitHub URL: <repo-url>
Commit: <git rev-parse HEAD>
Platform: Render | Railway | Fly
Public URL: <BASE>
Build/deploy log: <platform build URL or deploy id>
Runtime persistence: persistent disk attached | ephemeral /app/runtime
LLM config: configured | not configured fallback
Smoke:
- /api/health: pass, status=<status>, evidence=/tmp/pointpoint-public-health.json
- /docs: pass, status=<status>
- /: pass, status=<status>
- /api/demo graph: pass, nodes=<n>, edges=<m>
- project create: pass, project_id=<id>
- upload: pass, file=pointpoint-smoke.md, synthetic only
- graph task: pass, task_id=<id>, final_status=<status>
- RAG: pass, question="炎症反应有哪些教学层次？", citations=<n>, llm_synthesis=<value>
- feedback: pass, decision_id=<id>, action=approve
Risks/notes:
- CDN: ok | failed and fallback evidence recorded
- Upload persistence: persistent | ephemeral
- Secrets: no staged secrets found by preflight scan
```

不要把 secret、API key、真实教材片段、赛题 PDF、教材截图写进 evidence。公网 smoke 使用合成 Markdown/TXT 和 public demo 即可。

## 10. 最后交付顺序

建议总控按这个顺序收尾：

1. Git preflight 全部通过。
2. 本地 smoke 通过。
3. commit + push 到 public GitHub。
4. Render 部署优先；失败再切 Railway；需要 volume 控制再切 Fly。
5. 公网 smoke 全项跑完。
6. evidence-index 写入 GitHub URL、公网 URL、commit、smoke 结果。
7. 如果 evidence/risk/handoff 有更新，再做最后一次小 commit + push。

最后一次提交前再跑：

```bash
git status --short
git add -n .
git diff --cached --name-only
```

确认仍然没有 PDF、教材正文、私有 demo、runtime、DB、secret、evidence 图片进入仓库。
