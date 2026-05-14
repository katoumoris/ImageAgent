import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from backend.core.monk_data import (
    INVOICE_MOCK_DATA,
    RECEIPT_MOCK_DATA,
    CONTRACT_MOCK_DATA,
    INTENT_MOCK_DATA,
    TREENODE_MOCK_DATA,
    GENERATE_MOCK_DATA,
    get_mock_intent_response,
    get_mock_image_response,
    get_mock_treenode_response,
    get_mock_generate_response,
    get_mock_data_for_document_type,
)


class TestMonkDataConstants:

    def test_invoice_mock_has_required_fields(self):
        assert "document_type" in INVOICE_MOCK_DATA
        assert INVOICE_MOCK_DATA["document_type"] == "invoice"
        assert "raw_text" in INVOICE_MOCK_DATA
        assert "elements" in INVOICE_MOCK_DATA
        assert "tables" in INVOICE_MOCK_DATA
        assert "metadata" in INVOICE_MOCK_DATA
        assert len(INVOICE_MOCK_DATA["elements"]) > 0
        assert len(INVOICE_MOCK_DATA["tables"]) > 0

    def test_receipt_mock_has_required_fields(self):
        assert "document_type" in RECEIPT_MOCK_DATA
        assert RECEIPT_MOCK_DATA["document_type"] == "receipt"
        assert "raw_text" in RECEIPT_MOCK_DATA
        assert len(RECEIPT_MOCK_DATA["elements"]) > 0

    def test_contract_mock_has_required_fields(self):
        assert "document_type" in CONTRACT_MOCK_DATA
        assert CONTRACT_MOCK_DATA["document_type"] == "contract"
        assert "raw_text" in CONTRACT_MOCK_DATA
        assert CONTRACT_MOCK_DATA["metadata"]["page_count"] == 3

    def test_intent_mock_has_required_fields(self):
        assert INTENT_MOCK_DATA["intent"] == "recognize"
        assert INTENT_MOCK_DATA["confidence"] >= 0
        assert "reasoning" in INTENT_MOCK_DATA

    def test_treenode_mock_has_nodes(self):
        assert "nodes" in TREENODE_MOCK_DATA
        assert len(TREENODE_MOCK_DATA["nodes"]) > 0
        assert "relations" in TREENODE_MOCK_DATA
        assert "document" in TREENODE_MOCK_DATA

    def test_treenode_nodes_have_required_keys(self):
        for node in TREENODE_MOCK_DATA["nodes"]:
            assert "id" in node, f"Node missing 'id': {node}"
            assert "type" in node, f"Node {node['id']} missing 'type'"
            assert "label" in node, f"Node {node['id']} missing 'label'"
            assert "key" in node, f"Node {node['id']} missing 'key'"
            assert "children" in node, f"Node {node['id']} missing 'children'"
            assert "editable" in node, f"Node {node['id']} missing 'editable'"

    def test_generate_mock_has_required_fields(self):
        assert GENERATE_MOCK_DATA["action"] == "generated"
        assert GENERATE_MOCK_DATA["progress"] == 1.0


class TestMonkDataFunctions:

    def test_get_mock_intent_response_is_valid_json(self):
        response = get_mock_intent_response()
        data = json.loads(response)
        assert data["intent"] == "recognize"
        assert "confidence" in data

    def test_get_mock_image_response_invoice(self):
        response = get_mock_image_response("invoice")
        data = json.loads(response)
        assert data["document_type"] == "invoice"
        assert len(data["elements"]) == 7
        assert len(data["tables"]) == 1

    def test_get_mock_image_response_receipt(self):
        response = get_mock_image_response("receipt")
        data = json.loads(response)
        assert data["document_type"] == "receipt"
        assert len(data["elements"]) == 3

    def test_get_mock_image_response_contract(self):
        response = get_mock_image_response("contract")
        data = json.loads(response)
        assert data["document_type"] == "contract"
        assert data["metadata"]["has_stamp"] is True

    def test_get_mock_image_response_fallback_to_invoice(self):
        response = get_mock_image_response("unknown_type")
        data = json.loads(response)
        assert data["document_type"] == "invoice"

    def test_get_mock_treenode_response_is_valid(self):
        response = get_mock_treenode_response()
        data = json.loads(response)
        assert len(data["nodes"]) == 20
        assert len(data["relations"]) == 17

    def test_get_mock_generate_response_is_valid(self):
        response = get_mock_generate_response()
        data = json.loads(response)
        assert data["action"] == "generated"
        assert data["progress"] == 1.0

    def test_get_mock_data_for_document_type_invoice(self):
        data = get_mock_data_for_document_type("invoice")
        assert data["document_type"] == "invoice"

    def test_get_mock_data_for_document_type_receipt(self):
        data = get_mock_data_for_document_type("receipt")
        assert data["document_type"] == "receipt"

    def test_get_mock_data_for_document_type_contract(self):
        data = get_mock_data_for_document_type("contract")
        assert data["document_type"] == "contract"

    def test_get_mock_data_for_document_type_case_insensitive(self):
        data = get_mock_data_for_document_type("INVOICE")
        assert data["document_type"] == "invoice"

    def test_get_mock_data_for_document_type_fallback(self):
        data = get_mock_data_for_document_type("unknown")
        assert data["document_type"] == "invoice"


class TestMonkDataIntegrity:

    def test_invoice_elements_have_positions(self):
        for elem in INVOICE_MOCK_DATA["elements"]:
            assert "position" in elem
            assert "x" in elem["position"]
            assert "y" in elem["position"]

    def test_tables_have_headers_and_rows(self):
        for table in INVOICE_MOCK_DATA["tables"]:
            assert "headers" in table
            assert "rows" in table
            assert len(table["headers"]) > 0
            assert len(table["rows"]) > 0

    def test_treenode_relations_reference_valid_nodes(self):
        node_ids = {n["id"] for n in TREENODE_MOCK_DATA["nodes"]}
        for rel in TREENODE_MOCK_DATA["relations"]:
            assert rel["parent"] in node_ids, f"Relation parent {rel['parent']} not found in nodes"
            assert rel["child"] in node_ids, f"Relation child {rel['child']} not found in nodes"
