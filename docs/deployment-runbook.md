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

## Upload Limits And 1GB-Class Inputs

The implemented backend enforces explicit upload limits and reports them from `/api/health`. Current config names:

```bash
POINTPOINT_MAX_UPLOAD_BYTES=1536MiB
POINTPOINT_UPLOAD_PREFLIGHT_OVERHEAD_BYTES=8MiB
POINTPOINT_UPLOAD_CHUNK_BYTES=32MiB
POINTPOINT_PDF_TEXT_MAX_PAGES=0
POINTPOINT_PDF_IMAGE_MAX_PAGES=120
POINTPOINT_PDF_IMAGE_MAX_RECORDS=300
POINTPOINT_PDF_IMAGE_ASSETS_ENABLED=0
POINTPOINT_PDF_IMAGE_ASSET_MAX_RECORDS=50
POINTPOINT_PDF_IMAGE_ASSET_MAX_BYTES=64MiB
```

`POINTPOINT_MAX_UPLOAD_BYTES=1073741824` is the exact byte minimum for a 1GiB input. The current `1536MiB` default covers the contest's seven-textbook package at roughly 826MB plus operational headroom, but it only proves the configured accept-and-store limit until a representative graph-generation smoke test passes.

Supported upload entry points:

```text
POST /api/projects/{project_id}/textbooks
PUT  /api/projects/{project_id}/textbooks/raw?filename=...
POST /api/projects/{project_id}/textbooks/chunked/init
PUT  /api/projects/{project_id}/textbooks/chunked/{upload_id}/parts/{part_index}
POST /api/projects/{project_id}/textbooks/chunked/{upload_id}/complete
```

Do not claim 1GB-class analysis support until a representative large-file upload and graph-generation smoke test has passed on the target deployment. The deployment must also provide:

- Reverse proxy/platform request body limit above `POINTPOINT_UPLOAD_CHUNK_BYTES`; large browser uploads should use the chunked endpoint, not one raw 1GB request.
- Request and worker timeout settings that allow upload plus task creation; long parsing should run as a background task.
- Persistent `POINTPOINT_RUNTIME_DIR` storage comfortably larger than the raw upload plus extracted chunks, image metadata/assets, retrieval index, report artifacts, and SQLite state.
- A durable `POINTPOINT_DB_PATH` if SQLite is not kept under the persistent runtime directory.
- Enough memory/CPU for parser behavior. Text extraction defaults to full pages with `POINTPOINT_PDF_TEXT_MAX_PAGES=0`; image scanning defaults to capped metadata and no image-byte export, so representative memory/time testing is still required before advertising large-file analysis.

The web UI reads `limits.max_upload_bytes` and `limits.upload_chunk_bytes`, displays the health-reported total limit, uses chunked upload for large files, and turns 413 responses into an explicit large-file error.

## Cloudflare Tunnel: point.passengerpro5.shop

Current public product URL:

```text
https://point.passengerpro5.shop/
https://point.passengerpro5.shop/api/health
```

This deployment is a Cloudflare Tunnel to the local FastAPI service, not a Cloudflare Workers/Pages native runtime. Cloudflare's 413 documentation lists plan-level single-request upload limits, so keep browser chunks below that request-body ceiling; the default 32MiB part size is intentionally conservative for the public tunnel.

The local origin is managed by:

```text
~/Library/LaunchAgents/com.passengerpro5.pointpoint-api.plist
```

It runs:

```bash
/Users/zhuyicheng/Codex\ Project/浙大极速黑客松/.venv/bin/python \
  -m uvicorn server.main:app --host 127.0.0.1 --port 8789
```

The tunnel is managed by:

```text
~/Library/LaunchAgents/com.passengerpro5.cloudflared.plist
~/.cloudflared/config.yml
```

The relevant ingress rule is:

```yaml
- hostname: point.passengerpro5.shop
  service: http://127.0.0.1:8789
```

Operational checks:

```bash
launchctl list | rg 'com\\.passengerpro5\\.(pointpoint-api|cloudflared)'
curl http://127.0.0.1:8789/api/health
curl https://point.passengerpro5.shop/api/health
/Users/zhuyicheng/.local/bin/cloudflared tunnel info passengerpro5-local
```

If the public URL returns Cloudflare `530` / `1033` while local health is OK, the tunnel has not registered with the Cloudflare edge yet. Check `~/.cloudflared/passengerpro5-local.err.log`, confirm `protocol: http2`, confirm the local proxy on `127.0.0.1:7897` if the LaunchAgent uses proxy environment variables, then restart the cloudflared LaunchAgent:

```bash
launchctl kickstart -k gui/$(id -u)/com.passengerpro5.cloudflared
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
fly volumes create pointpoint_runtime --size 10 --region hkg
fly deploy
```

If `pointpoint` is unavailable as an app name, change `app = "pointpoint"` in `fly.toml` before deploying. Mount a volume at `/app/runtime` before using uploads seriously. For 1GB-class inputs, size the volume from expected raw uploads plus derived artifacts; the 10GB example is a starting point, not proof of analysis capacity.

## Manual Credentials Still Needed

- GitHub account or deploy key with permission to create/push the target repository.
- Render, Railway, or Fly account authentication.
- Platform-specific project/app name selection.
- Optional persistent storage for runtime uploads and SQLite.
- Optional custom domain DNS and TLS setup.
