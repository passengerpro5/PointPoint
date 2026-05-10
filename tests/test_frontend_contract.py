from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_frontend_exposes_submission_status_and_semantic_feedback():
    app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    styles = (ROOT / "web" / "styles.css").read_text(encoding="utf-8")
    report = (ROOT / "report" / "整合报告.md").read_text(encoding="utf-8")

    for marker in [
        "验收状态",
        "Excel",
        "LLM",
        "Embedding",
        "7 本报告",
        "反馈语义",
        "应用语义",
        "inferFeedbackPatch",
        "applyFeedbackToGraph",
        "teacher-feedback",
    ]:
        assert marker in app

    assert ".acceptance-status-card" in styles
    assert ".review-actions .semantic" in styles
    for entry in ["integrationEntry", "ragEntry", "dialogEntry", "reportEntry"]:
        assert entry in html
    assert "自然语言反馈" in report
    assert "822.8 MiB" in report
    assert "64,409" in report
    assert "22,593" in report


def test_frontend_exposes_excel_support_status():
    app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    assert "PDF/TXT/MD/DOCX/CSV/XLSX/XLS" in app
    assert "表格会转为带工作表出处的 chunk" in app


def test_frontend_uses_official_graph_view_modes():
    app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")

    for marker in ["力导向图", "树状图", "矩阵热力图", "桑基图"]:
        assert marker in app
        assert marker in html

    for mode in ['data-graph-view="force"', 'data-graph-view="tree"', 'data-graph-view="matrix"', 'data-graph-view="sankey"']:
        assert mode in html

    assert "层级图" not in html
    assert "决策流" not in html
