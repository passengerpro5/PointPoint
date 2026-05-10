# Worker 3: RAG 检索质量与 noise penalty 工程指导

日期：2026-05-10
范围：下半场 P0 提交稳定化阶段的 RAG 检索质量修复
面向对象：后端 / RAG 工程师

## 结论先行

当前 RAG 主链路已经可用：`scripts/build_retrieval_index.py` 能构建 SQLite FTS5 索引和 alias 索引，`server/retrieval.py` 能执行 FTS5 + alias + RRF 融合检索，`server/rag.py` 能组装 citation、graph hits、pipeline metadata 和 LLM fallback 状态。

但现在的第一屏质量不够稳：在“炎症和局部组织反应有什么关系？”这类核心医学查询中，检索会把 `局部解剖学` 的前言 / 版权 / 出版信息页排在 `病理学` 正文医学证据之前。这个问题会直接削弱评审对 citation RAG 的信任。

下半场修复目标不是换一套复杂检索框架，而是在现有确定性链路上补三层控制：

1. 构建索引时给 chunk 标记 `noise/front_matter/toc/cover/body` 等质量 metadata。
2. 检索融合时把噪声从“硬删除”改成“可解释降权 + 必要过滤 + 正文保底”。
3. RAG 响应中暴露 pipeline 质量指标，便于 smoke 和文档记录。

完成后，核心 query 的 top-3 至少要包含正文医学证据，同时不能破坏 citation、fallback、公开 demo 和上传项目的稳定性。

## 当前问题边界

已确认事实：

- `server/retrieval.py` 已有 `LOW_VALUE_EVIDENCE_RE`、`is_low_value_evidence()`、`apply_specificity_boost()`、`diversify_by_book_page()`。
- `scripts/build_retrieval_index.py` 当前 schema 只保存 `book/chapter/page/excerpt/text/keywords/aliases`，没有保存 `content_type`、`noise_score`、`front_matter_reason`。
- `data/retrieval_aliases.json` 由自动 alias 生成，默认把 book、chapter、keywords 都作为 alias，很多低信息词仍可能拿到 `2.0` 权重。
- `server/rag.py` 当前 citation 只返回 `chunk_id/book_title/page/excerpt/score/source_type/reason/source_scores`，没有把噪声惩罚、正文命中、过滤策略写入 pipeline。
- ops evidence 记录显示：`sqlite_fts5_bm25_alias_rrf` 能返回 5 条证据，但“炎症”query 的前两条是 `局部解剖学` 前言 / 版权页，正文 `病理学 p.85` 证据靠后。

不要把这个问题理解为“低页码全部删除”。医学教材中正文第一章也可能在低页码，简单按页码砍掉会误杀真实证据。正确做法是基于“低页码 + 出版/目录/版权等文本信号 + 章节缺失/目录点线/封面短文本”的联合判定，并保留解释。

## 质量目标

P0 验收目标：

- 对核心医学 query，top-3 至少包含 1 条正文医学证据。
- 对“炎症”query，前言、版权页、目录页不得占据全部 top-3。
- Citation 稳定性不下降：每条 citation 仍有 `chunk_id`、`book_title`、`page`、`excerpt`、`score`、`reason`。
- Fallback 稳定性不下降：没有 SQLite 索引或 alias 索引时，仍能通过 payload 短摘录 / 原子知识点返回可引用结果。
- 多教材约束不下降：用户在问题中点名教材时，仍按 allowed books 过滤；问题未点名时，不能因为降噪导致只剩单本书证据。
- 无证据场景要可拒答：不要为了 top-3 正文命中而胡乱返回不相关证据。

推荐的 P0 指标：

- `body_evidence_in_top3 >= 1`
- `noise_hits_in_top3 <= 1`
- `citation_count == requested_top_k`，除非确实无证据
- `pipeline.noise.filtered_count`、`pipeline.noise.penalized_count` 可读
- `pipeline.fallback_used` 可读

## 推荐代码改动总览

只建议小步修改现有文件，不引入新数据库或新 RAG 框架。

| 文件 | 改动目标 | 关键函数 |
|---|---|---|
| `scripts/build_retrieval_index.py` | 构建时标记 front matter / TOC / cover / noise score；调整 alias 权重 | `chunk_record()`、`create_schema()`、`index_records()`、`smoke_query()` |
| `server/retrieval.py` | 查询时读取质量 metadata，执行降权、正文保底、多样性、allowed book/page 过滤 | `sqlite_row_to_item()`、`sqlite_retrieve()`、`alias_retrieve()`、`reciprocal_rank_fusion()`、`apply_specificity_boost()`、`diversify_by_book_page()`、`retrieve_evidence()` |
| `server/rag.py` | 把检索质量写入 pipeline metadata；必要时暴露低证据拒答状态 | `answer_question()`、`template_answer()` |
| `server/services.py` | 保持项目生成时自动重建索引，不吞掉质量字段 | `build_project_retrieval_index()`、`rag_query()` |

## 1. `build_retrieval_index.py`: 构建期质量标记

### 1.1 新增噪声判定函数

在 `scripts/build_retrieval_index.py` 中新增函数，命名建议：

- `front_matter_signals(text: str, page: int, chapter: str) -> dict[str, Any]`
- `classify_content_quality(record: dict[str, Any]) -> dict[str, Any]`

建议返回字段：

```python
{
    "content_type": "body" | "front_matter" | "toc" | "cover" | "copyright" | "unknown",
    "noise_score": 0.0,
    "quality_score": 1.0,
    "front_matter_reasons": ["low_page", "isbn", "publisher", "dot_leader"],
}
```

### 1.2 噪声判定规则

强噪声信号：

- ISBN / 标准书号 / CIP / 版权 / 版权所有 / 出版发行 / 印刷 / 版次 / 印次 / 定价。
- 人民卫生出版社 / 出版社地址 / 购书热线 / E-mail / 责任编辑 / 责任校对。
- 主编 / 副主编 / 编委 / 编者名单，且页面靠前。
- “前言”“序”“编写说明”，且 query 不是询问前言 / 主编 / 出版信息。
- 目录页：大量章节标题 + 页码 + 点线，如 `....`、`……`、多行 `第X章`。
- 封面页：文本很短，只包含书名、版次、出版社、教材系列名。

推荐联合规则：

- `page <= 5` 且命中 ISBN / 出版社 / 版权 / 主编任一强信号，标记为 `front_matter` 或 `copyright`。
- `page <= 12` 且强信号数量 `>= 2`，标记为 `front_matter`。
- `page <= 25` 且目录点线 `>= 2`，标记为 `toc`。
- `page <= 3` 且 `len(text) < 180` 且包含书名 / 版次 / 出版社，标记为 `cover`。
- `chapter` 为空且 `page <= 12`，只作为弱信号，不单独判噪声。

不要误杀正文：

- 如果文本中出现明确医学机制词，降噪要变轻，例如：`炎症`、`坏死`、`变性`、`水肿`、`充血`、`渗出`、`白细胞`、`解剖`、`神经`、`血管`、`淋巴`、`定位`。
- 如果有 `第X章`、`第一节`、`病因`、`发病机制`、`病理变化`、`临床表现`、`解剖关系` 等正文结构词，不能仅因低页码标记为强噪声。
- page 较低但 `text` 长度足够、医学词密度高、无出版信息时，应保留为 `body`。

### 1.3 schema 扩展

在 `create_schema()` 的 `chunks` 表中增加字段：

```sql
content_type TEXT NOT NULL DEFAULT 'unknown',
noise_score REAL NOT NULL DEFAULT 0,
quality_score REAL NOT NULL DEFAULT 1,
front_matter_reasons_json TEXT NOT NULL DEFAULT '[]'
```

`chunk_fts` 不需要索引这些字段。它们用于 rerank 和 metadata，不用于 MATCH。

兼容性策略：

- 这是构建脚本重建 index，直接 `DROP TABLE` 后创建新 schema 即可。
- `server/retrieval.py` 查询时要兼容老 schema：如果字段不存在，fallback 为 `content_type='unknown'`、`noise_score=0`、`quality_score=1`。

### 1.4 alias 权重调整

当前 `index_records()` 中：

```python
weighted_aliases = {alias: 2.0 for alias in record["aliases"]}
for keyword in record["keywords"]:
    weighted_aliases.setdefault(keyword, 1.2)
```

建议调整为分层权重：

- book title alias：保留在 `aliases_json` 里用于解释，但不要写入 `alias_map` 高权重，或权重降到 `0.25`；`server/retrieval.py` 已将书名作为 filter，不应作为证据召回强信号。
- chapter alias：正文章节 `1.2`；前言 / 目录 / 出版信息章节 `0.2`。
- medical keyword：`1.2-1.5`。
- generic textbook / publisher / people / edition terms：不写入 alias_map，或权重 `0.1`。
- `noise_score >= 0.7` 的 chunk：所有 alias 权重乘 `0.25`。

推荐新增：

```python
LOW_SIGNAL_ALIAS_RE = re.compile(r"(出版社|人民卫生|主编|副主编|ISBN|版权|版次|印次|前言|目录|教材|全国|高等)")

def alias_weight(alias: str, record: dict[str, Any]) -> float:
    ...
```

目标是避免“出版社 / 前言 / 主编 / 书名”通过 alias 把 front matter 重新拉上来。

### 1.5 smoke query 输出增强

`smoke_query()` 现在只打印 `id/book/page/bm25`。建议打印质量字段：

```text
1. bm25=-3.1200 type=body noise=0.00 病理学 p.85 chunk=...
2. bm25=-2.9000 type=front_matter noise=0.85 局部解剖学 p.3 chunk=...
```

这能让 build 阶段直接看出 noise 标记是否有效。

## 2. `server/retrieval.py`: 查询期降权、过滤和正文保底

### 2.1 读取质量字段

修改 `sqlite_retrieve()` 的 SELECT：

```sql
c.content_type,
c.noise_score,
c.quality_score,
c.front_matter_reasons_json
```

修改 `sqlite_row_to_item()`，输出：

```python
"content_type": row["content_type"] if "content_type" in row.keys() else "unknown",
"noise_score": float(row["noise_score"] or 0),
"quality_score": float(row["quality_score"] or 1),
"front_matter_reasons": json.loads(row["front_matter_reasons_json"] or "[]"),
```

老 schema 兼容需要用 `row.keys()` 判断，避免 public demo 或旧 index 报错。

### 2.2 从硬过滤改成可解释降权

现在 `retrieve_evidence()` 中：

```python
quality_filtered = [item for item in fused if not is_low_value_evidence(item, question)]
diversified = diversify_by_book_page(quality_filtered or fused, ...)
```

问题是：

- 如果噪声判断过粗，可能删掉低页码正文。
- 如果噪声判断过弱，front matter 仍会进入 top。
- pipeline 无法解释到底过滤了什么。

建议新增：

```python
def apply_noise_penalty(items: list[dict[str, Any]], question: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    ...
```

逻辑：

- 如果 query 本身是问 ISBN / 出版社 / 前言 / 目录，不降权。
- `content_type in {"copyright", "cover", "toc"}`：score 乘 `0.15-0.30`，但不直接删除。
- `content_type == "front_matter"`：score 乘 `0.35-0.55`。
- `noise_score >= 0.8`：额外乘 `0.35`。
- `noise_score >= 0.5`：额外乘 `0.65`。
- 如果 `has_medical_body_signal(item)` 为真，惩罚减半。
- 如果 item 是 payload fallback 且没有 metadata，则沿用 `is_low_value_evidence()` 给一个软惩罚。

每个 item 写入：

```python
source_scores["noise_penalty"] = -0.012345
source_scores["content_type"] = "front_matter"
source_scores["noise_score"] = 0.83
```

不要把 score 变成负数；最低保留一个小正数，便于排序和解释。

### 2.3 正文证据保底

新增函数：

```python
def ensure_body_evidence_in_topk(items: list[dict[str, Any]], top_k: int, question: str) -> list[dict[str, Any]]:
    ...
```

目标：

- 如果 top-3 没有 `body` 或 `unknown-but-not-noise` 证据，则从候选池中提一个最高分正文证据进 top-3。
- 只在候选正文证据与 query 有足够匹配时触发，避免无证据 query 被强行塞入无关正文。
- 触发后在 `pipeline.quality.body_evidence_promoted = true`。

正文候选判定：

- `content_type == "body"`。
- 或 `content_type == "unknown"` 且 `not is_low_value_evidence(item, question)`。
- 且 `specific_phrase` 或 FTS / alias / payload lexical 至少有一个来源分。

### 2.4 多样性从 book/page 扩展到 content_type

`diversify_by_book_page()` 当前按 book/page 计数惩罚。建议保留这个函数，但在选择 best value 时加入 content type：

```python
content_penalty = 1.0
if item.get("content_type") in {"front_matter", "toc", "cover", "copyright"}:
    content_penalty += 0.8
```

如果 top-k 已经有一个 front matter，再出现第二个 front matter 要更重：

```python
content_counts = Counter()
penalty += 0.45 * content_counts[item_content_type]
```

这样不是删除所有前言，而是避免前言刷屏。

### 2.5 allowed book/page 过滤

现有 `query_selected_books()` 会把问题中出现的书名变成 allowed books。保留这个逻辑。

新增 page 过滤建议：

- 默认不要开放用户任意 `page` filter，P0 不需要。
- 如果 query 明确出现 `第85页`、`p.85`、`85页`，可以解析为 soft page hint：
  - 同书同页或相邻页 boost。
  - 不是硬过滤，避免页码 OCR / PDF 页码偏移导致无结果。
- 如果问题出现“病理学”“局部解剖学”，仍先按 book filter；不要让书名 alias 参与证据强召回。

推荐函数：

```python
def parse_page_hints(question: str) -> set[int]:
    ...

def apply_page_hint_boost(items: list[dict[str, Any]], page_hints: set[int]) -> list[dict[str, Any]]:
    ...
```

P0 可以只在文档中预留，不必本轮一定实现。

## 3. `server/rag.py`: pipeline metadata 和拒答状态

### 3.1 citation 字段扩展

`answer_question()` 中 citations 建议增加：

```python
"content_type": item.get("content_type", "unknown"),
"noise_score": item.get("noise_score", 0),
"quality_score": item.get("quality_score", 1),
"front_matter_reasons": item.get("front_matter_reasons", []),
```

前端可以暂时不展示，但 API smoke 和文档可以引用。

### 3.2 pipeline metadata 扩展

在 `retrieve_evidence()` 返回的 pipeline 中加入：

```python
"quality": {
    "body_evidence_in_top3": 1,
    "noise_hits_in_top3": 0,
    "body_evidence_promoted": false,
    "low_value_filtered_count": 0,
    "penalized_count": 2
},
"noise_policy": "front_matter_soft_penalty_v1",
"fallback_used": false
```

如果没有 SQLite index：

```python
"fallback_used": true,
"retriever": "payload_alias_lexical_fallback"
```

不要只在 answer text 里说明；metadata 必须机器可读。

### 3.3 无证据拒答

当前 `template_answer()` 在无 citation 时已经返回“没有可检索的公开短摘录”。建议增强为：

- 如果 citations 为空：拒答。
- 如果 citations 全部是高噪声且无正文证据：拒答或提示“当前只命中前言/目录/版权信息，缺少正文教材证据”。
- 如果 query 包含诊断、治疗、处方、患者个案：保留安全提示，不输出临床建议。

推荐字段：

```python
"answer_status": "answered" | "insufficient_evidence" | "front_matter_only" | "safety_refusal"
```

P0 至少在 pipeline 里加 `quality.front_matter_only`，回答模板里不要假装找到了正文。

## 4. smoke query 集合

每次修完后至少跑以下 query。top_k 建议固定为 5，验收看 top-3。

### 4.1 炎症

Query：

```text
炎症和局部组织反应有什么关系？
```

通过标准：

- top-3 至少 1 条 `病理学` 或相关正文医学证据。
- 前言 / 版权 / 目录不得占据 top-3 的全部位置。
- pipeline 显示 `body_evidence_in_top3 >= 1`。

### 4.2 坏死 / 变性

Query：

```text
坏死和变性有什么区别？
```

通过标准：

- top-3 至少 1 条正文病理证据。
- 如果 alias 命中“坏死”“变性”，不能被目录页或索引页主导。

### 4.3 解剖定位

Query：

```text
解剖结构如何帮助理解病变定位？
```

通过标准：

- top-5 应有 `局部解剖学` 正文证据。
- 若同时命中 `病理学`，应通过 diversity 保留跨教材视角。

### 4.4 跨教材比较

Query：

```text
比较局部解剖学和病理学对炎症扩散或定位的解释差异。
```

通过标准：

- allowed books 识别出两本书。
- top-5 至少覆盖两本书，除非索引中确实没有对应证据。
- `mentioned_books` / `required_books` 保底逻辑不能被 noise penalty 破坏。

### 4.5 无证据拒答

Query：

```text
这套教材里有没有关于火星低重力手术流程的证据？
```

通过标准：

- 不应返回看似权威的医学教材答案。
- citations 可以为空，或只返回低相关证据并给 `insufficient_evidence`。
- answer 明确说明当前项目证据不足。

## 5. 验证命令

以下命令面向本地开发。不要把真实教材 PDF、完整 chunks、完整索引提交到公开仓库。

### 5.1 重建 retrieval index

```bash
.venv/bin/python scripts/build_retrieval_index.py \
  --chunks data/textbook_chunks.jsonl \
  --out data/retrieval_index.sqlite \
  --alias-out data/retrieval_aliases.json \
  --smoke-query "炎症和局部组织反应有什么关系？"
```

期望输出要能看到 `type/body/noise` 等字段。若仍看不到质量字段，说明 schema 或 smoke 输出没有改完。

### 5.2 直接调用 `retrieve_evidence`

```bash
.venv/bin/python - <<'PY'
import json
from pathlib import Path
from server.retrieval import retrieve_evidence

payload = json.loads(Path("web/data/pointpoint_public_demo.json").read_text(encoding="utf-8"))
queries = [
    "炎症和局部组织反应有什么关系？",
    "坏死和变性有什么区别？",
    "解剖结构如何帮助理解病变定位？",
    "比较局部解剖学和病理学对炎症扩散或定位的解释差异。",
    "这套教材里有没有关于火星低重力手术流程的证据？",
]

for query in queries:
    hits, pipeline = retrieve_evidence(
        payload,
        query,
        top_k=5,
        index_path=Path("data/retrieval_index.sqlite"),
        alias_path=Path("data/retrieval_aliases.json"),
    )
    print("\\nQUERY:", query)
    print("PIPELINE:", json.dumps(pipeline, ensure_ascii=False, indent=2))
    for rank, item in enumerate(hits[:5], start=1):
        print(
            rank,
            item.get("book_title"),
            "p." + str(item.get("page")),
            item.get("content_type", "unknown"),
            "noise=" + str(item.get("noise_score", 0)),
            "score=" + str(item.get("score")),
            item.get("reason"),
            item.get("excerpt", "")[:80].replace("\\n", " "),
        )
PY
```

如果 public demo 没有足够正文 evidence，可以临时把 payload 换成 runtime/private artifact 做本地验证，但不要提交 private payload。

### 5.3 API RAG 调用

启动服务：

```bash
POINTPOINT_DEFAULT_PAYLOAD=web/data/pointpoint_public_demo.json \
  .venv/bin/uvicorn server.main:app --host 127.0.0.1 --port 8789
```

调用：

```bash
curl -sS http://127.0.0.1:8789/api/projects/default/rag/query \
  -H 'Content-Type: application/json' \
  -d '{"question":"炎症和局部组织反应有什么关系？","top_k":5}' \
  | python3 -m json.tool
```

再跑：

```bash
curl -sS http://127.0.0.1:8789/api/projects/default/rag/query \
  -H 'Content-Type: application/json' \
  -d '{"question":"这套教材里有没有关于火星低重力手术流程的证据？","top_k":5}' \
  | python3 -m json.tool
```

检查：

- `citations[*].content_type`
- `citations[*].noise_score`
- `pipeline.quality`
- `pipeline.noise_policy`
- `pipeline.llm_synthesis`
- `answer_status` 或等效字段

## 6. 结果样例

理想的“炎症”结果形态：

```text
1. 病理学 p.85 type=body noise=0.0 reason=alias_exact+sqlite_fts_bm25+specific_phrase
   excerpt=炎症是具有血管系统的活体组织对损伤因子所发生的防御反应...

2. 病理学 p.88 type=body noise=0.0 reason=sqlite_fts_bm25+payload_lexical
   excerpt=炎症局部可表现为变质、渗出和增生...

3. 局部解剖学 p.120 type=body noise=0.0 reason=sqlite_fts_bm25
   excerpt=局部结构、筋膜间隙和淋巴回流影响炎症扩散路径...
```

可以接受：

```text
1. 病理学 p.85 type=body noise=0.0
2. 局部解剖学 p.3 type=front_matter noise=0.82
3. 病理学 p.88 type=body noise=0.0
```

不可接受：

```text
1. 局部解剖学 p.3 type=front_matter noise=0.82
2. 局部解剖学 p.12 type=toc noise=0.77
3. 局部解剖学 p.5 type=copyright noise=0.91
```

## 7. 完成定义

代码完成：

- `scripts/build_retrieval_index.py` 写入质量字段，并能用 smoke query 打印 `content_type/noise_score`。
- `data/retrieval_aliases.json` 由新逻辑重建后，出版社、前言、主编、ISBN、目录等低信息 alias 不再有高权重。
- `server/retrieval.py` 支持老 index 兼容，支持新 metadata 降权，支持 top-3 正文保底，保留 fallback。
- `server/rag.py` 在 citations 和 pipeline 中返回质量 metadata。
- `server/services.py` 的项目级索引构建仍成功，失败时仍能 fallback 到 payload 短摘录。

验证完成：

- 上述 5 个 smoke queries 都跑过，并保留输出摘要。
- “炎症”query top-3 至少包含正文医学证据。
- “坏死/变性”query top-3 至少包含正文病理证据。
- “解剖定位”query 至少能命中解剖正文证据。
- “跨教材比较”query 尽量覆盖两本书，且不被书名 alias 噪声主导。
- “无证据拒答”query 不生成无依据答案。
- API RAG 返回仍包含 citation 和 `llm_synthesis: not_configured` 或实际 LLM 状态。

证据记录：

- 在总控 worker 允许写 ops 时，把命令、样例 top-5、pipeline JSON 摘要写入 `docs/ops/evidence-index.md`。
- 如果仍存在偶发前言命中，把触发 query、top-5、原因写入 `docs/ops/risk-register.md`。
- 本 worker 当前只负责工程指导文档；不应越界修改 ops 文件。

风险：

- 低页码正文误伤：通过医学正文词和章节结构词减轻惩罚。
- alias 降权过猛导致召回下降：只降低信息 alias，不降医学概念 alias。
- public demo evidence 太薄：RAG 修复依赖 richer public payload；如果 public demo 仍只有 2 个节点，API smoke 可能无法证明检索质量。
- 老 index schema 兼容：`server/retrieval.py` 必须兼容没有质量字段的 SQLite。
- 真实教材和 public payload 不一致：本地 private artifact 可用于质量验证，但公开提交只能放 synthetic / short excerpt 安全内容。

## 8. 建议实施顺序

1. 在 `build_retrieval_index.py` 加质量分类和 schema 字段，重建本地 index。
2. 先跑 `--smoke-query "炎症和局部组织反应有什么关系？"`，确认 front matter 已被标记。
3. 调整 alias 权重，确认 `data/retrieval_aliases.json` 中低信息 alias 权重下降。
4. 在 `server/retrieval.py` 接入 metadata，做软惩罚和正文保底。
5. 在 `server/rag.py` 返回 pipeline quality metadata。
6. 跑 5 个 smoke queries，保存结果样例。
7. 再做 API RAG smoke，确认 public service 的响应字段没有破坏前端。

这条路线控制在现有架构内，能快速提升评审第一屏可信度，同时保留 PointPoint 现在最重要的优势：citation 可追溯、无模型配置也可跑、公开 demo 与私有教材资产边界清楚。
