import json
import logging
import os
import uuid
from typing import Any, Dict, Optional

from ..config import EXPORT_DIR
from ..core.enums import ExportFormat
from ..core.dtos import ExportResult, ExportRequest
from ..core.exceptions import ExportException

logger = logging.getLogger(__name__)


class ExportService:

    def __init__(self):
        os.makedirs(EXPORT_DIR, exist_ok=True)
        os.makedirs(os.path.join(EXPORT_DIR, "pdf"), exist_ok=True)
        os.makedirs(os.path.join(EXPORT_DIR, "word"), exist_ok=True)
        os.makedirs(os.path.join(EXPORT_DIR, "image"), exist_ok=True)
        os.makedirs(os.path.join(EXPORT_DIR, "xml"), exist_ok=True)
        os.makedirs(os.path.join(EXPORT_DIR, "dsl"), exist_ok=True)

    def export(self, request: ExportRequest, dsl_structure: Dict[str, Any]) -> ExportResult:
        format_handlers = {
            ExportFormat.XML: self._export_xml,
            ExportFormat.DSL: self._export_dsl,
            ExportFormat.PDF: self._export_pdf,
            ExportFormat.WORD: self._export_word,
            ExportFormat.IMAGE: self._export_image,
        }

        handler = format_handlers.get(request.format)
        if not handler:
            return ExportResult(success=False, format=request.format, error_message=f"Unsupported format: {request.format}")

        try:
            return handler(request, dsl_structure)
        except Exception as e:
            logger.error(f"Export failed: {e}", exc_info=True)
            return ExportResult(success=False, format=request.format, error_message=str(e))

    def _export_xml(self, request: ExportRequest, dsl: Dict[str, Any]) -> ExportResult:
        filename = f"{request.task_id}_{uuid.uuid4().hex[:8]}.xml"
        filepath = os.path.join(EXPORT_DIR, "xml", filename)

        xml_content = self._dsl_to_xml(dsl)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(xml_content)

        return ExportResult(
            success=True,
            format=ExportFormat.XML,
            file_path=filepath,
            download_url=f"/api/exports/download/xml/{filename}",
        )

    def _export_dsl(self, request: ExportRequest, dsl: Dict[str, Any]) -> ExportResult:
        filename = f"{request.task_id}_{uuid.uuid4().hex[:8]}.json"
        filepath = os.path.join(EXPORT_DIR, "dsl", filename)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(dsl, f, ensure_ascii=False, indent=2)

        return ExportResult(
            success=True,
            format=ExportFormat.DSL,
            file_path=filepath,
            download_url=f"/api/exports/download/dsl/{filename}",
        )

    def _export_pdf(self, request: ExportRequest, dsl: Dict[str, Any]) -> ExportResult:
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.units import mm
        except ImportError:
            return ExportResult(
                success=False,
                format=ExportFormat.PDF,
                error_message="reportlab not installed. Install with: pip install reportlab",
            )

        filename = f"{request.task_id}_{uuid.uuid4().hex[:8]}.pdf"
        filepath = os.path.join(EXPORT_DIR, "pdf", filename)

        doc = SimpleDocTemplate(filepath, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []

        title_style = ParagraphStyle("CustomTitle", parent=styles["Heading1"], fontSize=18, spaceAfter=12)
        story.append(Paragraph("Document Export", title_style))
        story.append(Spacer(1, 12))

        doc_meta = dsl.get("document", {})
        metadata = doc_meta.get("metadata", {})
        if metadata:
            story.append(Paragraph(f"Type: {doc_meta.get('type', 'N/A')}", styles["Normal"]))
            story.append(Paragraph(f"Title: {metadata.get('title', 'N/A')}", styles["Normal"]))
            story.append(Paragraph(f"Date: {metadata.get('date', 'N/A')}", styles["Normal"]))
            story.append(Spacer(1, 12))

        nodes = dsl.get("nodes", [])
        node_map = {n["id"]: n for n in nodes}
        children_map: Dict[str, list] = {}
        for n in nodes:
            for child_id in n.get("children", []):
                children_map.setdefault(child_id, []).append(n["id"])

        top_nodes = [n for n in nodes if n["id"] not in children_map]

        for node in top_nodes:
            self._render_node_to_pdf(node, node_map, story, styles)

        doc.build(story)

        return ExportResult(
            success=True,
            format=ExportFormat.PDF,
            file_path=filepath,
            download_url=f"/api/exports/download/pdf/{filename}",
        )

    def _render_node_to_pdf(self, node, node_map, story, styles, level=0):
        node_type = node.get("type", "field")
        label = node.get("label", "")
        value = node.get("value", "")

        if node_type == "field":
            style = styles["Normal"] if level == 0 else styles["BodyText"]
            story.append(Paragraph(f"<b>{label}:</b> {value or 'N/A'}", style))

        elif node_type == "section":
            story.append(Paragraph(f"<b>{label}</b>", styles["Heading2" if level == 0 else "Heading3"]))
            story.append(Spacer(1, 6))

        elif node_type == "repeating_group":
            story.append(Paragraph(f"<b>{label}</b>", styles["Heading3"]))

        elif node_type == "table":
            headers = node.get("headers", [])
            rows = node.get("rows", [])
            if headers:
                table_data = [headers] + rows
                t = Table(table_data)
                t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("GRID", (0, 0), (-1, -1), 1, colors.black),
                ]))
                story.append(t)
                story.append(Spacer(1, 6))

        for child_id in node.get("children", []):
            child = node_map.get(child_id)
            if child:
                self._render_node_to_pdf(child, node_map, story, styles, level + 1)

    def _export_word(self, request: ExportRequest, dsl: Dict[str, Any]) -> ExportResult:
        try:
            from docx import Document
            from docx.shared import Inches, Pt
        except ImportError:
            return ExportResult(
                success=False,
                format=ExportFormat.WORD,
                error_message="python-docx not installed. Install with: pip install python-docx",
            )

        filename = f"{request.task_id}_{uuid.uuid4().hex[:8]}.docx"
        filepath = os.path.join(EXPORT_DIR, "word", filename)

        doc = Document()

        doc_meta = dsl.get("document", {})
        metadata = doc_meta.get("metadata", {})
        title = metadata.get("title", "Document Export")
        doc.add_heading(title, 0)

        nodes = dsl.get("nodes", [])
        node_map = {n["id"]: n for n in nodes}
        children_map: Dict[str, list] = {}
        for n in nodes:
            for child_id in n.get("children", []):
                children_map.setdefault(child_id, []).append(n["id"])

        top_nodes = [n for n in nodes if n["id"] not in children_map]

        for node in top_nodes:
            self._render_node_to_word(node, node_map, doc, 1)

        doc.save(filepath)

        return ExportResult(
            success=True,
            format=ExportFormat.WORD,
            file_path=filepath,
            download_url=f"/api/exports/download/word/{filename}",
        )

    def _render_node_to_word(self, node, node_map, doc, level):
        node_type = node.get("type", "field")
        label = node.get("label", "")
        value = node.get("value", "")

        if node_type == "field":
            p = doc.add_paragraph()
            run_bold = p.add_run(f"{label}: ")
            run_bold.bold = True
            p.add_run(str(value or "N/A"))

        elif node_type == "section":
            doc.add_heading(label, level=min(level + 1, 3))

        elif node_type == "repeating_group":
            doc.add_heading(label, level=min(level + 1, 3))

        elif node_type == "table":
            headers = node.get("headers", [])
            rows = node.get("rows", [])
            if headers:
                table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
                table.style = "Table Grid"
                for i, h in enumerate(headers):
                    table.rows[0].cells[i].text = h
                for r, row in enumerate(rows):
                    for c, cell_val in enumerate(row):
                        table.rows[r + 1].cells[c].text = str(cell_val)

        for child_id in node.get("children", []):
            child = node_map.get(child_id)
            if child:
                self._render_node_to_word(child, node_map, doc, level + 1)

    def _export_image(self, request: ExportRequest, dsl: Dict[str, Any]) -> ExportResult:
        try:
            from PIL import Image, ImageDraw, ImageFont
        except ImportError:
            return ExportResult(
                success=False,
                format=ExportFormat.IMAGE,
                error_message="Pillow not installed. Install with: pip install Pillow",
            )

        filename = f"{request.task_id}_{uuid.uuid4().hex[:8]}.png"
        filepath = os.path.join(EXPORT_DIR, "image", filename)

        img = Image.new("RGB", (800, 600), "white")
        draw = ImageDraw.Draw(img)

        try:
            font = ImageFont.truetype("arial.ttf", 16)
            font_bold = ImageFont.truetype("arialbd.ttf", 18)
        except Exception:
            font = ImageFont.load_default()
            font_bold = font

        y_offset = 20
        doc_meta = dsl.get("document", {})
        metadata = doc_meta.get("metadata", {})
        title = metadata.get("title", "Document Export")

        draw.text((20, y_offset), title, fill="black", font=font_bold)
        y_offset += 30

        nodes = dsl.get("nodes", [])
        node_map = {n["id"]: n for n in nodes}
        children_map: Dict[str, list] = {}
        for n in nodes:
            for child_id in n.get("children", []):
                children_map.setdefault(child_id, []).append(n["id"])

        top_nodes = [n for n in nodes if n["id"] not in children_map]

        for node in top_nodes:
            y_offset = self._render_node_to_image(node, node_map, draw, 20, y_offset, font, font_bold)

        img.save(filepath, "PNG")

        return ExportResult(
            success=True,
            format=ExportFormat.IMAGE,
            file_path=filepath,
            download_url=f"/api/exports/download/image/{filename}",
        )

    def _render_node_to_image(self, node, node_map, draw, x, y, font, font_bold):
        label = node.get("label", "")
        value = node.get("value", "")
        node_type = node.get("type", "field")

        if node_type == "field":
            draw.text((x, y), f"{label}: {value or 'N/A'}", fill="black", font=font)
            y += 22
        elif node_type in ("section", "repeating_group"):
            draw.text((x, y), label, fill="black", font=font_bold)
            y += 26
        elif node_type == "table":
            y += 22

        for child_id in node.get("children", []):
            child = node_map.get(child_id)
            if child:
                y = self._render_node_to_image(child, node_map, draw, x + 20, y, font, font_bold)

        return y

    def _dsl_to_xml(self, dsl: Dict[str, Any]) -> str:
        from xml.dom import minidom

        doc = minidom.Document()
        root = doc.createElement("document")
        doc.appendChild(root)

        doc_meta = dsl.get("document", {})
        root.setAttribute("type", doc_meta.get("type", "unknown"))

        metadata = doc_meta.get("metadata", {})
        meta_elem = doc.createElement("metadata")
        for k, v in metadata.items():
            elem = doc.createElement(k)
            elem.appendChild(doc.createTextNode(str(v)))
            meta_elem.appendChild(elem)
        root.appendChild(meta_elem)

        nodes_elem = doc.createElement("nodes")
        node_map = {n["id"]: n for n in dsl.get("nodes", [])}
        children_map: Dict[str, list] = {}
        for n in dsl.get("nodes", []):
            for child_id in n.get("children", []):
                children_map.setdefault(child_id, []).append(n["id"])
        top_nodes = [n for n in dsl.get("nodes", []) if n["id"] not in children_map]

        for node in top_nodes:
            self._node_to_xml(node, node_map, nodes_elem, doc)

        root.appendChild(nodes_elem)

        return doc.toprettyxml(indent="  ")

    def _node_to_xml(self, node, node_map, parent_elem, doc):
        node_type = node.get("type", "field")
        elem = doc.createElement(node_type)
        elem.setAttribute("id", node.get("id", ""))
        elem.setAttribute("label", str(node.get("label", "")))

        if node_type == "field":
            elem.setAttribute("key", str(node.get("key", "")))
            elem.setAttribute("data_type", str(node.get("data_type", "string")))
            elem.appendChild(doc.createTextNode(str(node.get("value", ""))))
        else:
            for child_id in node.get("children", []):
                child = node_map.get(child_id)
                if child:
                    self._node_to_xml(child, node_map, elem, doc)

        parent_elem.appendChild(elem)
