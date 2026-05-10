# PointPoint Deployment Runbook

PointPoint now deploys as a persistent FastAPI service that also serves the static web app. The production service supports project metadata, uploads, background graph-generation tasks, graph reads, citation RAG, and teacher-feedback persistence through SQLite.

The public repository and Docker build context must not include local contest textbooks, extracted full text, image inventories, generated PDFs, runtime uploads, SQLite files, logs, or secrets.

## Publishable Surface

Safe to publish:

- `server/` FastAPI service code.
- `scripts/` extraction/build utilities.
- `web/index.html`, `web/styles.css`, `web/app.js`, and assets.
- `web/data/pointpoint_public_demo.json`, the synthetic public default graph.
- Source docs, runbooks, and public-safe smoke metadata.

Do not publish:

- `*.pdf`, including textbooks, the race prompt PDF, and generated `output/pdf/*.pdf`.
- `data/textbook_chunks*.jsonl`.
- `data/textbook_manifest*.json`.
- `data/textbook_images*.jsonl`.
- `data/textbook_images_manifest*.json`.
- `docs/ops/evidence/*.png` and other local verification screenshots that may contain textbook-derived snippets/pages.
- `web/data/pointpoint_demo.json` if generated from real textbook excerpts.
- `runtime/`, `uploads/`, `output/`, SQLite/DB files, logs, or secrets.

## Local API Run

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
POINTPOINT_DEFAULT_PAYLOAD=web/data/pointpoint_public_demo.json \
  .venv/bin/uvicorn server.main:app --host 127.0.0.1 --port 8789
```

Open:

```text
http://127.0.0.1:8789/
http://127.0.0.1:8789/api/health
http://127.0.0.1:8789/docs
```

Smoke commands:

```bash
curl http://127.0.0.1:8789/api/health
curl http://127.0.0.1:8789/api/projects
curl http://127.0.0.1:8789/api/demo
curl -X POST http://127.0.0.1:8789/api/projects/default/rag/query \
  -H 'content-type: application/json' \
  -d '{"question":"什么是知识图谱？","top_k":3}'
```

## GitHub Preflight

```bash
python3 -m py_compile scripts/*.py server/*.py
node --check web/app.js
python3 - <<'PY'
import json
for p in ['railway.json']:
    json.load(open(p))
print('json ok')
PY
```

Before the first push:

```bash
git init
git add .
git status --short --ignored
git diff --cached --name-only
```

If any PDF, full chunk JSONL, image inventory, `web/data/pointpoint_demo.json`, runtime upload, DB, generated output, or secret appears in staged files, stop and fix `.gitignore` before committing.

```bash
git commit -m "Prepare PointPoint production API deployment"
git branch -M main
git remote add origin git@github.com:<owner>/<repo>.git
git push -u origin main
```

## Docker

The Docker image runs FastAPI on `${PORT:-8000}` and serves `web/` from the same process.

```bash
docker build -t pointpoint-api:local .
docker run --rm -p 8000:8000 pointpoint-api:local
```

Open `http://localhost:8000/api/health` and `http://localhost:8000/`.

## Render

`render.yaml` is configured as a Docker web service.

1. Push the repository to GitHub.
2. In Render, create from the repository or import the blueprint.
3. Confirm health check path is `/api/health`.
4. Keep `POINTPOINT_DEFAULT_PAYLOAD=/app/web/data/pointpoint_public_demo.json`.
5. If persistent uploaded projects matter after restarts, attach persistent disk to `/app/runtime`.
6. Optional LLM synthesis uses `POINTPOINT_LLM_BASE_URL`, `POINTPOINT_LLM_API_KEY`, and `POINTPOINT_LLM_MODEL`. Leave unset for deterministic citation/template mode.
7. Optional image OCR/VLM uses `POINTPOINT_CODEX_LOCAL_BASE_URL`, `POINTPOINT_CODEX_LOCAL_API_KEY`, `POINTPOINT_VLM_MODEL=gpt-5.5`, and `POINTPOINT_VLM_REASONING_EFFORT=high`.

## Railway

Railway uses `railway.json` and the Dockerfile.

```bash
railway login
railway link
railway up
```

Health check path is `/api/health`. Use a volume or managed database before relying on uploads across restarts.

## Fly.io

Fly uses `fly.toml` and the Dockerfile.

```bash
fly auth login
fly launch --no-deploy --name <unique-app-name>
fly volumes create pointpoint_runtime --size 1 --region hkg
fly deploy
```

If `pointpoint` is unavailable as an app name, change `app = "pointpoint"` in `fly.toml` before deploying. Mount a volume at `/app/runtime` before using uploads seriously.

## Manual Credentials Still Needed

- GitHub account or deploy key with permission to create/push the target repository.
- Render, Railway, or Fly account authentication.
- Platform-specific project/app name selection.
- Optional persistent storage for runtime uploads and SQLite.
- Optional custom domain DNS and TLS setup.
