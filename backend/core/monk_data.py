import json
import os
from typing import Any, Dict, Optional

INVOICE_MOCK_DATA: Dict[str, Any] = {
    "document_type": "invoice",
    "raw_text": (
        "INVOICE\n"
        "Invoice No: INV-2024-001\n"
        "Date: 2024-01-15\n"
        "Vendor: ABC Company\n"
        "Customer: XYZ Corp\n\n"
        "Item | Description | Qty | Unit Price | Amount\n"
        "1 | Product A | 2 | $100.00 | $200.00\n"
        "2 | Product B | 1 | $150.00 | $150.00\n\n"
        "Subtotal: $350.00\n"
        "Tax (10%): $35.00\n"
        "Total: $385.00"
    ),
    "elements": [
        {"id": "elem_1", "type": "field", "label": "Invoice Number", "value": "INV-2024-001", "position": {"x": 0, "y": 0, "width": 100, "height": 20}, "confidence": 0.95, "children": []},
        {"id": "elem_2", "type": "field", "label": "Date", "value": "2024-01-15", "position": {"x": 0, "y": 20, "width": 100, "height": 20}, "confidence": 0.95, "children": []},
        {"id": "elem_3", "type": "field", "label": "Vendor", "value": "ABC Company", "position": {"x": 0, "y": 40, "width": 100, "height": 20}, "confidence": 0.90, "children": []},
        {"id": "elem_4", "type": "field", "label": "Customer", "value": "XYZ Corp", "position": {"x": 0, "y": 60, "width": 100, "height": 20}, "confidence": 0.90, "children": []},
        {"id": "elem_5", "type": "field", "label": "Subtotal", "value": "$350.00", "position": {"x": 0, "y": 80, "width": 100, "height": 20}, "confidence": 0.95, "children": []},
        {"id": "elem_6", "type": "field", "label": "Tax", "value": "$35.00", "position": {"x": 0, "y": 100, "width": 100, "height": 20}, "confidence": 0.95, "children": []},
        {"id": "elem_7", "type": "field", "label": "Total", "value": "$385.00", "position": {"x": 0, "y": 120, "width": 100, "height": 20}, "confidence": 0.95, "children": []},
    ],
    "tables": [
        {
            "id": "table_1",
            "headers": ["Item", "Description", "Qty", "Unit Price", "Amount"],
            "rows": [
                ["1", "Product A", "2", "$100.00", "$200.00"],
                ["2", "Product B", "1", "$150.00", "$150.00"],
            ],
            "position": {"x": 0, "y": 70, "width": 500, "height": 60},
        }
    ],
    "metadata": {"page_count": 1, "language": "en", "has_table": True, "has_stamp": False},
    "progress": 0.6,
}

INTENT_MOCK_DATA: Dict[str, Any] = {
    "intent": "recognize",
    "target_type": "all",
    "target_name": None,
    "parameters": {},
    "confidence": 0.9,
    "reasoning": "User wants to recognize document content",
    "progress": 0.2,
}

TREENODE_MOCK_DATA: Dict[str, Any] = {
    "document": {"type": "invoice", "metadata": {"title": "Invoice INV-2024-001", "date": "2024-01-15", "language": "en"}},
    "nodes": [
        {"id": "n1", "type": "section", "label": "Header", "key": "header", "value": None, "data_type": "object", "required": True, "editable": True, "position": {"x": 0, "y": 0, "width": 0, "height": 0}, "children": ["n2", "n3", "n4", "n5"], "validation": {}, "attributes": {}},
        {"id": "n2", "type": "field", "label": "Invoice Number", "key": "invoice_number", "value": "INV-2024-001", "data_type": "string", "required": True, "editable": True, "position": {"x": 0, "y": 0, "width": 100, "height": 20}, "children": [], "validation": {}, "attributes": {}},
        {"id": "n3", "type": "field", "label": "Date", "key": "date", "value": "2024-01-15", "data_type": "date", "required": True, "editable": True, "position": {"x": 0, "y": 20, "width": 100, "height": 20}, "children": [], "validation": {}, "attributes": {}},
        {"id": "n4", "type": "field", "label": "Vendor", "key": "vendor", "value": "ABC Company", "data_type": "string", "required": True, "editable": True, "position": {"x": 0, "y": 40, "width": 100, "height": 20}, "children": [], "validation": {}, "attributes": {}},
        {"id": "n5", "type": "field", "label": "Customer", "key": "customer", "value": "XYZ Corp", "data_type": "string", "required": True, "editable": True, "position": {"x": 0, "y": 60, "width": 100, "height": 20}, "children": [], "validation": {}, "attributes": {}},
        {"id": "n6", "type": "section", "label": "Line Items", "key": "line_items", "value": None, "data_type": "array", "required": True, "editable": True, "position": {"x": 0, "y": 70, "width": 500, "height": 60}, "children": ["n7", "n8"], "validation": {}, "attributes": {}},
        {"id": "n7", "type": "repeating_group", "label": "Item 1", "key": "item_1", "value": None, "data_type": "object", "required": False, "editable": True, "position": {"x": 0, "y": 0, "width": 0, "height": 0}, "children": ["n7a", "n7b", "n7c", "n7d"], "validation": {}, "attributes": {}},
        {"id": "n7a", "type": "field", "label": "Description", "key": "desc", "value": "Product A", "data_type": "string", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
        {"id": "n7b", "type": "field", "label": "Qty", "key": "qty", "value": "2", "data_type": "number", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
        {"id": "n7c", "type": "field", "label": "Unit Price", "key": "unit_price", "value": "$100.00", "data_type": "currency", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
        {"id": "n7d", "type": "field", "label": "Amount", "key": "amount", "value": "$200.00", "data_type": "currency", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
        {"id": "n8", "type": "repeating_group", "label": "Item 2", "key": "item_2", "value": None, "data_type": "object", "required": False, "editable": True, "position": {}, "children": ["n8a", "n8b", "n8c", "n8d"], "validation": {}, "attributes": {}},
        {"id": "n8a", "type": "field", "label": "Description", "key": "desc", "value": "Product B", "data_type": "string", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
        {"id": "n8b", "type": "field", "label": "Qty", "key": "qty", "value": "1", "data_type": "number", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
        {"id": "n8c", "type": "field", "label": "Unit Price", "key": "unit_price", "value": "$150.00", "data_type": "currency", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
        {"id": "n8d", "type": "field", "label": "Amount", "key": "amount", "value": "$150.00", "data_type": "currency", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
        {"id": "n9", "type": "section", "label": "Footer", "key": "footer", "value": None, "data_type": "object", "required": True, "editable": True, "position": {}, "children": ["n10", "n11", "n12"], "validation": {}, "attributes": {}},
        {"id": "n10", "type": "field", "label": "Subtotal", "key": "subtotal", "value": "$350.00", "data_type": "currency", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
        {"id": "n11", "type": "field", "label": "Tax", "key": "tax", "value": "$35.00", "data_type": "currency", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
        {"id": "n12", "type": "field", "label": "Total", "key": "total", "value": "$385.00", "data_type": "currency", "required": True, "editable": True, "position": {}, "children": [], "validation": {}, "attributes": {}},
    ],
    "relations": [
        {"parent": "n1", "child": "n2", "type": "contains"},
        {"parent": "n1", "child": "n3", "type": "contains"},
        {"parent": "n1", "child": "n4", "type": "contains"},
        {"parent": "n1", "child": "n5", "type": "contains"},
        {"parent": "n6", "child": "n7", "type": "contains"},
        {"parent": "n6", "child": "n8", "type": "contains"},
        {"parent": "n7", "child": "n7a", "type": "contains"},
        {"parent": "n7", "child": "n7b", "type": "contains"},
        {"parent": "n7", "child": "n7c", "type": "contains"},
        {"parent": "n7", "child": "n7d", "type": "contains"},
        {"parent": "n8", "child": "n8a", "type": "contains"},
        {"parent": "n8", "child": "n8b", "type": "contains"},
        {"parent": "n8", "child": "n8c", "type": "contains"},
        {"parent": "n8", "child": "n8d", "type": "contains"},
        {"parent": "n9", "child": "n10", "type": "contains"},
        {"parent": "n9", "child": "n11", "type": "contains"},
        {"parent": "n9", "child": "n12", "type": "contains"},
    ],
    "progress": 0.8,
}

GENERATE_MOCK_DATA: Dict[str, Any] = {
    "action": "generated",
    "changes": [],
    "summary": "DSL structure generated successfully",
    "progress": 1.0,
}

RECEIPT_MOCK_DATA: Dict[str, Any] = {
    "document_type": "receipt",
    "raw_text": (
        "RECEIPT\n"
        "Store: QuickMart\n"
        "Date: 2024-02-20\n"
        "Cashier: Mike\n\n"
        "Item | Qty | Price\n"
        "Milk | 2 | $4.50\n"
        "Bread | 1 | $3.00\n"
        "Eggs | 1 | $5.00\n\n"
        "Total: $12.50\n"
        "Payment: Cash\n"
        "Change: $2.50"
    ),
    "elements": [
        {"id": "r_elem_1", "type": "field", "label": "Store Name", "value": "QuickMart", "position": {"x": 0, "y": 0, "width": 100, "height": 20}, "confidence": 0.95, "children": []},
        {"id": "r_elem_2", "type": "field", "label": "Date", "value": "2024-02-20", "position": {"x": 0, "y": 20, "width": 100, "height": 20}, "confidence": 0.95, "children": []},
        {"id": "r_elem_3", "type": "field", "label": "Total", "value": "$12.50", "position": {"x": 0, "y": 80, "width": 100, "height": 20}, "confidence": 0.95, "children": []},
    ],
    "tables": [
        {
            "id": "r_table_1",
            "headers": ["Item", "Qty", "Price"],
            "rows": [
                ["Milk", "2", "$4.50"],
                ["Bread", "1", "$3.00"],
                ["Eggs", "1", "$5.00"],
            ],
        }
    ],
    "metadata": {"page_count": 1, "language": "en", "has_table": True, "has_stamp": False},
    "progress": 0.6,
}

CONTRACT_MOCK_DATA: Dict[str, Any] = {
    "document_type": "contract",
    "raw_text": (
        "SERVICE AGREEMENT\n\n"
        "This Agreement is entered into on 2024-03-01 between\n"
        "TechCorp Inc. (Provider) and ClientCo LLC (Client).\n\n"
        "1. Services: Provider shall deliver cloud infrastructure services.\n"
        "2. Term: 12 months from effective date.\n"
        "3. Payment: $50,000 per quarter, net 30.\n"
        "4. Termination: 30 days written notice.\n\n"
        "Signed:\n"
        "John Doe, CEO, TechCorp Inc.\n"
        "Jane Smith, CEO, ClientCo LLC"
    ),
    "elements": [
        {"id": "c_elem_1", "type": "field", "label": "Document Type", "value": "Service Agreement", "position": {"x": 0, "y": 0, "width": 200, "height": 20}, "confidence": 0.95, "children": []},
        {"id": "c_elem_2", "type": "field", "label": "Date", "value": "2024-03-01", "position": {"x": 0, "y": 20, "width": 100, "height": 20}, "confidence": 0.95, "children": []},
        {"id": "c_elem_3", "type": "field", "label": "Provider", "value": "TechCorp Inc.", "position": {"x": 0, "y": 40, "width": 150, "height": 20}, "confidence": 0.90, "children": []},
        {"id": "c_elem_4", "type": "field", "label": "Client", "value": "ClientCo LLC", "position": {"x": 0, "y": 60, "width": 150, "height": 20}, "confidence": 0.90, "children": []},
    ],
    "tables": [],
    "metadata": {"page_count": 3, "language": "en", "has_table": False, "has_stamp": True},
    "progress": 0.6,
}

MOCK_IMAGES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "test_data", "images")


def get_mock_image_path(image_name: str = "sample_invoice.png") -> Optional[str]:
    path = os.path.join(MOCK_IMAGES_DIR, image_name)
    if os.path.exists(path):
        return path
    return None


def get_mock_data_for_document_type(doc_type: str) -> Dict[str, Any]:
    mapping = {
        "invoice": INVOICE_MOCK_DATA,
        "receipt": RECEIPT_MOCK_DATA,
        "contract": CONTRACT_MOCK_DATA,
    }
    return mapping.get(doc_type.lower(), INVOICE_MOCK_DATA)


def get_mock_intent_response() -> str:
    return json.dumps(INTENT_MOCK_DATA, ensure_ascii=False)


def get_mock_image_response(document_type: str = "invoice") -> str:
    data = get_mock_data_for_document_type(document_type)
    return json.dumps(data, ensure_ascii=False)


def get_mock_treenode_response() -> str:
    return json.dumps(TREENODE_MOCK_DATA, ensure_ascii=False)


def get_mock_generate_response() -> str:
    return json.dumps(GENERATE_MOCK_DATA, ensure_ascii=False)
