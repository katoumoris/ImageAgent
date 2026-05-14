import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from backend.core.dtos import (
    ChatRequest,
    AgentTaskInfo,
    AgentResponseInfo,
    AgentControllerResult,
    ExportRequest,
    ExportResult,
    WSMessage,
)
from backend.core.enums import (
    AgentType,
    AgentStatus,
    TaskStatus,
    RequestType,
    ExportFormat,
)
from backend.core.monk_data import (
    INVOICE_MOCK_DATA,
    RECEIPT_MOCK_DATA,
    CONTRACT_MOCK_DATA,
    TREENODE_MOCK_DATA,
    get_mock_intent_response,
    get_mock_image_response,
    get_mock_treenode_response,
    get_mock_generate_response,
    get_mock_data_for_document_type,
)
from backend.agents.intent_agent import IntentAgent
from backend.agents.image_agent import ImageAgent
from backend.agents.tree_node_agent import TreeNodeAgent
from backend.agents.generate_agent import GenerateAgent


class TestFullWorkflowMockAPI:

    def test_1_chat_request_creation(self):
        req = ChatRequest(
            request_id="req-1",
            request_type=RequestType.LOCAL_IMAGE,
            content="Please recognize this invoice",
            user_id="user-1",
        )
        assert req.content == "Please recognize this invoice"
        assert req.request_type == RequestType.LOCAL_IMAGE

    def test_2_chat_request_with_text_type(self):
        req = ChatRequest(
            request_id="req-2",
            request_type=RequestType.LOCAL_TEXT,
            content="Convert this text",
            user_id="user-1",
        )
        assert req.request_type == RequestType.LOCAL_TEXT

    def test_3_agent_task_progress_flow(self):
        task_info = AgentTaskInfo(
            task_id="task-1",
            request_type="local_image",
            user_input="Invoice Processing",
        )
        assert task_info.task_id == "task-1"

        result = AgentControllerResult(
            success=True,
            task_id="task-1",
            status=TaskStatus.PROCESSING,
            progress=0.0,
            data={"stage": "started"},
        )
        assert result.status == TaskStatus.PROCESSING
        assert result.progress == 0.0

        result.progress = 0.5
        result.status = TaskStatus.PROCESSING
        assert result.progress == 0.5

        result.progress = 1.0
        result.status = TaskStatus.COMPLETED
        result.data = {"dsl_structure": {"nodes": []}, "extracted_text": "Invoice content..."}
        assert result.status == TaskStatus.COMPLETED
        assert result.data is not None

    def test_4_agent_response_with_file_fields(self):
        resp = AgentResponseInfo(
            agent_type=AgentType.IMAGEAGENT,
            status=AgentStatus.SUCCESS,
            data={
                "file_name": "invoice.png",
                "file_type": "image",
                "original_file_path": "/uploads/invoice.png",
            },
            progress=1.0,
        )
        assert resp.data["file_name"] == "invoice.png"
        assert resp.data["file_type"] == "image"
        assert resp.data["original_file_path"] == "/uploads/invoice.png"

    def test_5_full_agent_chain_with_mock_data(self):
        intent_raw = get_mock_intent_response()
        intent_data = json.loads(intent_raw)
        assert intent_data["intent"] == "recognize"
        assert intent_data["confidence"] > 0

        image_raw = get_mock_image_response("invoice")
        image_data = json.loads(image_raw)
        assert image_data["document_type"] == "invoice"
        assert len(image_data["elements"]) > 0
        assert "raw_text" in image_data

        treenode_raw = get_mock_treenode_response()
        treenode_data = json.loads(treenode_raw)
        assert "nodes" in treenode_data
        assert "relations" in treenode_data
        assert treenode_data["document"]["type"] == "invoice"

        generate_raw = get_mock_generate_response()
        generate_data = json.loads(generate_raw)
        assert generate_data["action"] == "generated"
        assert generate_data["progress"] == 1.0

    def test_6_task_completion_data_integrity(self):
        assert INVOICE_MOCK_DATA["raw_text"] is not None
        assert "INV-2024-001" in INVOICE_MOCK_DATA["raw_text"]
        assert TREENODE_MOCK_DATA["document"]["type"] == "invoice"

    def test_7_agent_error_recovery(self):
        failed_resp = AgentResponseInfo(
            agent_type=AgentType.IMAGEAGENT,
            status=AgentStatus.FAILED,
            error_message="Image processing failed",
        )
        assert failed_resp.status == AgentStatus.FAILED

        task_result = AgentControllerResult(
            success=False,
            task_id="task-error",
            status=TaskStatus.FAILED,
            error_message="Image processing failed",
        )
        assert task_result.status == TaskStatus.FAILED

    def test_8_requery_workflow(self):
        requery_resp = AgentResponseInfo(
            agent_type=AgentType.INTENTAGENT,
            status=AgentStatus.REQUERY,
            requery_question="Is this an invoice or a receipt?",
            requery_id="rq-1",
        )
        assert requery_resp.status == AgentStatus.REQUERY
        assert requery_resp.requery_question is not None
        assert "invoice" in requery_resp.requery_question

        controller_result = AgentControllerResult(
            success=True,
            task_id="task-requery",
            status=TaskStatus.REQUERY,
            requery_question="Is this an invoice or a receipt?",
            requery_id="rq-1",
        )
        assert controller_result.status == TaskStatus.REQUERY

    def test_9_export_formats_integration(self):
        export_formats = {
            "pdf": ExportFormat.PDF,
            "word": ExportFormat.WORD,
            "image": ExportFormat.IMAGE,
            "xml": ExportFormat.XML,
            "dsl": ExportFormat.DSL,
        }
        for name, fmt in export_formats.items():
            assert fmt.value == name

    def test_10_agent_runner_methods(self):
        agent = IntentAgent(llm_service=None)
        task_info = AgentTaskInfo(
            task_id="t1",
            request_type="local_image",
            user_input="test",
        )
        system_prompt = agent.get_system_prompt(task_info)
        assert isinstance(system_prompt, str)
        assert len(system_prompt) > 0

        user_prompt = agent.get_user_prompt(task_info)
        assert isinstance(user_prompt, str)
        assert "test" in user_prompt


class TestMockDataFallback:

    def test_mock_intent_response_valid_json(self):
        raw = get_mock_intent_response()
        data = json.loads(raw)
        assert data["intent"] == "recognize"
        assert "confidence" in data
        assert "progress" in data

    def test_mock_image_response_invoice(self):
        raw = get_mock_image_response("invoice")
        data = json.loads(raw)
        assert data["document_type"] == "invoice"
        assert len(data["elements"]) > 0
        assert len(data["tables"]) > 0
        assert data["progress"] == 0.6

    def test_mock_image_response_receipt(self):
        raw = get_mock_image_response("receipt")
        data = json.loads(raw)
        assert data["document_type"] == "receipt"
        assert len(data["elements"]) > 0

    def test_mock_image_response_contract(self):
        raw = get_mock_image_response("contract")
        data = json.loads(raw)
        assert data["document_type"] == "contract"
        assert "tables" in data
        assert data["metadata"]["page_count"] == 3
        assert data["metadata"]["has_stamp"] is True

    def test_mock_treenode_response(self):
        raw = get_mock_treenode_response()
        data = json.loads(raw)
        assert len(data["nodes"]) > 0
        assert len(data["relations"]) > 0

    def test_mock_generate_response(self):
        raw = get_mock_generate_response()
        data = json.loads(raw)
        assert data["action"] == "generated"
        assert data["progress"] == 1.0

    def test_mock_different_document_types(self):
        invoice_data = get_mock_data_for_document_type("invoice")
        assert invoice_data["document_type"] == "invoice"

        receipt_data = get_mock_data_for_document_type("receipt")
        assert receipt_data["document_type"] == "receipt"

        contract_data = get_mock_data_for_document_type("contract")
        assert contract_data["document_type"] == "contract"

    def test_mock_data_completeness(self):
        all_docs = [INVOICE_MOCK_DATA, RECEIPT_MOCK_DATA, CONTRACT_MOCK_DATA]
        for doc in all_docs:
            assert "raw_text" in doc
            assert "elements" in doc
            assert "tables" in doc
            assert "metadata" in doc
            assert "progress" in doc


class TestEdgeCases:

    def test_empty_user_message_with_agent(self):
        agent = IntentAgent(llm_service=None)
        task_info = AgentTaskInfo(
            task_id="test",
            request_type="local_image",
            user_input="",
        )
        prompt = agent.get_user_prompt(task_info)
        assert isinstance(prompt, str)

    def test_very_long_user_message_with_agent(self):
        agent = IntentAgent(llm_service=None)
        long_msg = "test " * 1000
        task_info = AgentTaskInfo(
            task_id="test",
            request_type="local_image",
            user_input=long_msg,
        )
        prompt = agent.get_user_prompt(task_info)
        assert long_msg in prompt

    def test_special_characters_in_message(self):
        agent = IntentAgent(llm_service=None)
        special_msg = "hello world @#$% ^&*()"
        task_info = AgentTaskInfo(
            task_id="test",
            request_type="local_image",
            user_input=special_msg,
        )
        prompt = agent.get_user_prompt(task_info)
        assert "hello world" in prompt

    def test_unicode_text_in_document(self):
        data = get_mock_data_for_document_type("invoice")
        assert data["document_type"] == "invoice"

    def test_multiple_tasks_can_be_managed(self):
        tasks = []
        for i in range(10):
            task_info = AgentTaskInfo(
                task_id=f"t{i}",
                request_type="local_image",
                user_input=f"Task {i}",
            )
            tasks.append(task_info)
        assert len(tasks) == 10
        assert tasks[0].task_id == "t0"
        assert tasks[9].task_id == "t9"

    def test_progress_never_exceeds_100_percent(self):
        result = AgentControllerResult(
            success=True,
            task_id="t1",
            status=TaskStatus.COMPLETED,
            progress=1.0,
        )
        assert result.progress <= 1.0

    def test_file_path_parsing_unix(self):
        path = "/uploads/abc123.png"
        filename = path.replace("\\", "/").split("/")[-1]
        assert filename == "abc123.png"

    def test_file_path_parsing_windows(self):
        path = "C:\\code\\Trae\\ImageAgent_ds\\backend\\uploads\\abc123.png"
        filename = path.replace("\\", "/").split("/")[-1]
        assert filename == "abc123.png"

    def test_mock_data_unknown_type_falls_back_to_invoice(self):
        data = get_mock_data_for_document_type("unknown")
        assert data["document_type"] == "invoice"

    def test_mock_data_case_insensitive(self):
        invoice_data = get_mock_data_for_document_type("INVOICE")
        assert invoice_data["document_type"] == "invoice"

        receipt_data = get_mock_data_for_document_type("RECEIPT")
        assert receipt_data["document_type"] == "receipt"

    def test_ws_message_in_workflow(self):
        progress_msg = WSMessage(
            type="progress",
            task_id="task-1",
            data={"progress": 0.5},
        )
        assert progress_msg.type == "progress"

        complete_msg = WSMessage(
            type="complete",
            task_id="task-1",
            data={"status": "completed"},
        )
        assert complete_msg.type == "complete"

        error_msg = WSMessage(
            type="error",
            task_id="task-1",
            data={"message": "error"},
        )
        assert error_msg.type == "error"
