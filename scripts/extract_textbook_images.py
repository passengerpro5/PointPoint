#!/usr/bin/env python3
"""Extract page-aware textbook image metadata.

The default output is a JSONL inventory. It records every image object that
pypdf can enumerate, but avoids copying textbook images into public artifacts.
Use --asset-dir only for private runtime deployments that are allowed to show
source images.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

try:
    from pypdf import PdfReader
except ImportError as exc:  # pragma: no cover - runtime environment check
    raise SystemExit("Missing dependency: install pypdf first.") from exc


def stable_id(book: str, page: int, index: int, name: str, byte_size: int) -> str:
    raw = f"{book}|{page}|{index}|{name}|{byte_size}".encode("utf-8", "ignore")
    return hashlib.sha1(raw).hexdigest()[:16]


def parse_include_books(value: str) -> list[str]:
    return [part.strip() for part in value.replace("，", ",").split(",") if part.strip()]


def filter_pdfs(pdfs: list[Path], include_books: list[str]) -> list[Path]:
    if not include_books:
        return pdfs
    selected = [
        pdf for pdf in pdfs
        if any(token in pdf.stem or token in pdf.name for token in include_books)
    ]
    if not selected:
        raise SystemExit(f"No PDFs matched --include-books={','.join(include_books)}")
    return selected


def object_value(value: Any) -> Any:
    try:
        return value.get_object()
    except Exception:
        return value


def filters_for(obj: Any) -> list[str]:
    raw = obj.get("/Filter")
    if raw is None:
        return []
    if isinstance(raw, list):
        return [str(item) for item in raw]
    return [str(raw)]


def raw_byte_size(obj: Any) -> int:
    raw_data = getattr(obj, "_data", None)
    if isinstance(raw_data, bytes):
        return len(raw_data)
    try:
        return int(obj.get("/Length") or 0)
    except Exception:
        return 0


def iter_image_xobjects(container: Any, prefix: str = ""):
    resources = object_value(container.get("/Resources", {})) if hasattr(container, "get") else {}
    xobjects = object_value(resources.get("/XObject", {})) if hasattr(resources, "get") else {}
    if not xobjects:
        return

    for raw_name, raw_obj in xobjects.items():
        name = f"{prefix}{raw_name}"
        obj = object_value(raw_obj)
        subtype = str(obj.get("/Subtype", "")) if hasattr(obj, "get") else ""
        if subtype == "/Image":
            yield name, obj
        elif subtype == "/Form":
            yield from iter_image_xobjects(obj, prefix=f"{name}/")


def image_record(pdf_path: Path, page_number: int, image_index: int, name: str, image: Any) -> dict:
    name = str(name or f"image-{image_index}")
    byte_size = raw_byte_size(image)
    width = image.get("/Width")
    height = image.get("/Height")
    try:
        width = int(width) if width is not None else None
        height = int(height) if height is not None else None
    except Exception:
        width = height = None
    filter_names = filters_for(image)
    suffix = ""
    if "/DCTDecode" in filter_names:
        suffix = "jpg"
    elif "/JPXDecode" in filter_names:
        suffix = "jp2"
    elif "/JBIG2Decode" in filter_names:
        suffix = "jbig2"
    return {
        "id": stable_id(pdf_path.stem, page_number, image_index, name, byte_size),
        "book": pdf_path.stem,
        "file": str(pdf_path),
        "page": page_number,
        "image_index": image_index,
        "name": name,
        "format": suffix or None,
        "width": width,
        "height": height,
        "filters": filter_names,
        "color_space": str(image.get("/ColorSpace", "")) if hasattr(image, "get") else "",
        "bits_per_component": image.get("/BitsPerComponent") if hasattr(image, "get") else None,
        "byte_size": byte_size,
        "public_payload": "metadata_only",
        "ocr_status": "not_run",
        "vlm_status": "not_configured",
    }


def safe_filename(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in value)[:120] or "book"


def export_image_asset(record: dict, image: Any, asset_dir: Path) -> dict:
    raw_data = getattr(image, "_data", None)
    suffix = record.get("format")
    if not isinstance(raw_data, bytes) or suffix not in {"jpg", "jp2", "jbig2"}:
        record["asset_status"] = "unsupported_filter"
        return record
    book_dir = asset_dir / safe_filename(record["book"])
    book_dir.mkdir(parents=True, exist_ok=True)
    asset_path = book_dir / f"{record['id']}.{suffix}"
    asset_path.write_bytes(raw_data)
    record["asset_status"] = "available_private_runtime"
    record["asset_path"] = str(asset_path)
    record["asset_byte_size"] = len(raw_data)
    if suffix == "jpg":
        record["asset_mime_type"] = "image/jpeg"
    elif suffix == "jp2":
        record["asset_mime_type"] = "image/jp2"
    else:
        record["asset_mime_type"] = "application/octet-stream"
    return record


def extract_pdf_images(pdf_path: Path, limit_pages: int = 0, asset_dir: Path | None = None) -> tuple[list[dict], dict]:
    reader = PdfReader(str(pdf_path))
    pages = reader.pages[:limit_pages] if limit_pages else reader.pages
    records: list[dict] = []
    pages_with_images = 0

    for page_number, page in enumerate(pages, start=1):
        try:
            images = list(iter_image_xobjects(page) or [])
        except Exception as exc:
            print(f"[warn] image scan failed: {pdf_path.name} page {page_number}: {exc}", file=sys.stderr)
            images = []
        if images:
            pages_with_images += 1
        for image_index, (name, image) in enumerate(images, start=1):
            try:
                record = image_record(pdf_path, page_number, image_index, name, image)
                if asset_dir:
                    record = export_image_asset(record, image, asset_dir)
                records.append(record)
            except Exception as exc:
                print(
                    f"[warn] image metadata failed: {pdf_path.name} page {page_number} image {image_index}: {exc}",
                    file=sys.stderr,
                )

    stats = {
        "book": pdf_path.stem,
        "file": str(pdf_path),
        "pages": len(reader.pages),
        "processed_pages": len(pages),
        "pages_with_images": pages_with_images,
        "images": len(records),
    }
    return records, stats


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", default="textbooks", help="Directory containing PDF textbooks.")
    parser.add_argument("--out", default="data/textbook_images.jsonl", help="Output image inventory JSONL.")
    parser.add_argument("--manifest", default="data/textbook_images_manifest.json", help="Output image manifest JSON.")
    parser.add_argument("--limit-pages", type=int, default=0, help="For smoke tests only; 0 means all pages.")
    parser.add_argument(
        "--asset-dir",
        default="",
        help="Private runtime directory for exported image assets. Leave empty for metadata-only public artifacts.",
    )
    parser.add_argument(
        "--include-books",
        default="",
        help="Comma-separated filename/title filters for this run, e.g. 局部解剖学,病理学.",
    )
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    include_books = parse_include_books(args.include_books)
    pdfs = filter_pdfs(sorted(input_dir.glob("*.pdf")), include_books)
    if not pdfs:
        raise SystemExit(f"No PDFs found in {input_dir}")

    out_path = Path(args.out)
    manifest_path = Path(args.manifest)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    all_stats = []
    total_images = 0
    asset_dir = Path(args.asset_dir) if args.asset_dir else None
    with out_path.open("w", encoding="utf-8") as out:
        for pdf in pdfs:
            records, stats = extract_pdf_images(pdf, args.limit_pages, asset_dir)
            if args.limit_pages:
                stats["limit_pages"] = args.limit_pages
            for record in records:
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
            total_images += len(records)
            all_stats.append(stats)
            print(
                f"[ok] {pdf.name}: pages={stats['pages']} processed={stats['processed_pages']} "
                f"pages_with_images={stats['pages_with_images']} images={stats['images']}"
            )

    manifest = {
        "input_dir": str(input_dir),
        "output": str(out_path),
        "include_books": include_books,
        "books": all_stats,
        "total_books": len(all_stats),
        "total_images": total_images,
        "public_payload": "metadata_only",
        "asset_dir": str(asset_dir) if asset_dir else None,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[done] wrote {total_images} image metadata rows to {out_path}")
    print(f"[done] wrote manifest to {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
