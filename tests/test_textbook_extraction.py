import json
import zipfile

from scripts.extract_textbook_chunks import (
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    clean_pdf_page_lines,
    detect_repeated_margins,
    extract_csv_file,
    extract_docx_file,
    extract_xlsx_file,
    split_lines,
)
from server import services
from server.config import Settings


def write_minimal_xlsx(path, rows):
    shared_strings = []
    shared_index = {}

    def shared(value):
        if value not in shared_index:
            shared_index[value] = len(shared_strings)
            shared_strings.append(value)
        return shared_index[value]

    row_xml = []
    for row_index, row in enumerate(rows, start=1):
        cells = []
        for col_index, value in enumerate(row):
            col = chr(ord("A") + col_index)
            cells.append(f'<c r="{col}{row_index}" t="s"><v>{shared(str(value))}</v></c>')
        row_xml.append(f'<row r="{row_index}">{"".join(cells)}</row>')

    shared_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        f'count="{len(shared_strings)}" uniqueCount="{len(shared_strings)}">'
        + "".join(f"<si><t>{value}</t></si>" for value in shared_strings)
        + "</sst>"
    )
    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(row_xml)}</sheetData></worksheet>'
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="知识点" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/></Relationships>'
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("xl/workbook.xml", workbook_xml)
        archive.writestr("xl/_rels/workbook.xml.rels", rels_xml)
        archive.writestr("xl/sharedStrings.xml", shared_xml)
        archive.writestr("xl/worksheets/sheet1.xml", sheet_xml)


def write_minimal_docx(path, paragraphs):
    body = "".join(
        f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p>"
        for text in paragraphs
    )
    document_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body}</w:body></w:document>"
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("word/document.xml", document_xml)


def test_csv_and_xlsx_are_extracted_as_table_text(tmp_path):
    csv_path = tmp_path / "教材表.csv"
    csv_path.write_text("章节,概念,说明\n第一章,知识图谱,跨教材整合\n第二章,RAG,引用教材页码\n", encoding="utf-8")
    csv_records, csv_stats = extract_csv_file(csv_path, "表格教材")

    assert csv_stats["parser"] == "csv"
    assert csv_stats["rows"] == 3
    assert csv_stats["chunks"] >= 1
    assert csv_records[0]["content_type"] == "table_text"
    assert "概念: 知识图谱" in csv_records[0]["text"]

    xlsx_path = tmp_path / "教材表.xlsx"
    write_minimal_xlsx(
        xlsx_path,
        [["章节", "概念", "说明"], ["第一章", "知识图谱", "跨教材整合"], ["第二章", "RAG", "引用教材页码"]],
    )
    xlsx_records, xlsx_stats = extract_xlsx_file(xlsx_path, "Excel教材")

    assert xlsx_stats["parser"] == "xlsx"
    assert xlsx_stats["sheets"] == 1
    assert xlsx_records[0]["chapter"] == "工作表：知识点"
    assert "概念: RAG" in xlsx_records[0]["text"]


def test_docx_is_extracted_with_default_chunk_contract(tmp_path):
    docx_path = tmp_path / "教材.docx"
    write_minimal_docx(docx_path, ["第一章 教材整合", "知识图谱需要保留章节、页码和引用证据。"])

    records, stats = extract_docx_file(docx_path, "Word教材")

    assert stats["parser"] == "docx_xml"
    assert stats["chunks"] == 1
    assert records[0]["chapter"] == "第一章 教材整合"
    assert records[0]["char_count"] <= DEFAULT_CHUNK_SIZE


def test_pdf_line_cleaning_tracks_chapters_and_marks_visual_noise():
    pages = [
        "局部解剖学\n第十二章 头颈部\n本章介绍筋膜间隙和毗邻关系\n图12-1 颈部筋膜示意图\n1 2 3 4 5 6\n人民卫生出版社",
        "局部解剖学\n颈动脉鞘与周围结构关系密切\n11 22 33 44 55 66\n人民卫生出版社",
        "局部解剖学\n第十三章 胸部\n胸膜腔和纵隔结构用于定位\n人民卫生出版社",
    ]
    repeated = detect_repeated_margins([split_lines(page) for page in pages])
    text, chapter, counts, annotations = clean_pdf_page_lines(split_lines(pages[0]), repeated, "未识别章节")

    assert "局部解剖学" not in text
    assert "人民卫生出版社" not in text
    assert chapter == "第十二章 头颈部"
    assert "[图表说明] 图12-1 颈部筋膜示意图" in text
    assert "1 2 3 4 5 6" not in text
    assert counts["headers_footers_removed"] == 2
    assert counts["table_noise_removed"] == 1
    assert any(item.startswith("figure_or_table_caption") for item in annotations)


def test_uploaded_graph_input_compilation_uses_csv_parser(tmp_path, monkeypatch):
    runtime_dir = tmp_path / "runtime"
    upload_dir = runtime_dir / "uploads" / "proj-test"
    upload_dir.mkdir(parents=True)
    csv_path = upload_dir / "tb-001-教材表.csv"
    csv_path.write_text("章节,概念,说明\n第一章,知识图谱,跨教材整合\n第二章,RAG,引用教材页码\n", encoding="utf-8")

    monkeypatch.setattr(
        services,
        "settings",
        Settings(runtime_dir=runtime_dir, db_path=runtime_dir / "pointpoint.sqlite3"),
    )
    monkeypatch.setattr(
        services,
        "list_project_textbooks",
        lambda project_id, owner_id="demo": [
            {
                "id": "tb-001",
                "filename": "教材表.csv",
                "storage_path": str(csv_path),
                "content_type": "text/csv",
                "byte_size": csv_path.stat().st_size,
            }
        ],
    )
    statuses = []
    monkeypatch.setattr(services, "update_textbook_status", lambda textbook_id, status: statuses.append(status))

    chunks_path, manifest_path, images_path, include_books, parser_summary = services.compile_project_inputs("proj-test", {}, "demo")

    rows = [json.loads(line) for line in chunks_path.read_text(encoding="utf-8").splitlines()]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    assert parser_summary["mode"] == "uploaded_runtime"
    assert parser_summary["totals"]["chunks"] == len(rows) >= 1
    assert parser_summary["books"][0]["parser"] == "csv"
    assert manifest["chunk_size"] == DEFAULT_CHUNK_SIZE
    assert manifest["overlap"] == DEFAULT_CHUNK_OVERLAP
    assert images_path.read_text(encoding="utf-8") == ""
    assert include_books == ["教材表"]
    assert statuses == ["parsing", "parsed"]
