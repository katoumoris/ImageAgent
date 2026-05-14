import sys
import os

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
from backend.core.enums import AgentType, AgentStatus, RequestType, TaskStatus, ExportFormat


class TestChatRequest:

    def test_valid_chat_request(self):
        req = ChatRequest(
            request_id="req-1",
            request_type=RequestType.LOCAL_IMAGE,
            content="test content",
            user_id="user-1",
        )
        assert req.request_id == "req-1"
        assert req.request_type == RequestType.LOCAL_IMAGE
        assert req.content == "test content"
        assert req.user_id == "user-1"
        assert req.task_id is None
        assert req.requery_id is None
        assert req.extra_params == {}

    def test_chat_request_with_optional_fields(self):
        req = ChatRequest(
            request_id="req-2",
            request_type=RequestType.LOCAL_IMAGE,
            content="test",
            user_id="user-1",
            task_id="task-1",
            requery_id="rq-1",
            requery_answer="yes",
            extra_params={"key": "value"},
        )
        assert req.task_id == "task-1"
        assert req.requery_id == "rq-1"
        assert req.requery_answer == "yes"
        assert req.extra_params["key"] == "value"

    def test_chat_request_with_different_type(self):
        req = ChatRequest(
            request_id="req-3",
            request_type=RequestType.LOCAL_TEXT,
            content="test",
            user_id="user-1",
        )
        assert req.request_type == RequestType.LOCAL_TEXT


class TestAgentTaskInfo:

    def test_valid_agent_task_info(self):
        info = AgentTaskInfo(
            task_id="task-1",
            request_type="local_image",
            user_input="Recognize invoice",
        )
        assert info.task_id == "task-1"
        assert info.user_input == "Recognize invoice"
        assert info.intermediate_results == {}
        assert info.file_path is None

    def test_agent_task_info_with_all_fields(self):
        info = AgentTaskInfo(
            task_id="task-1",
            request_type="local_image",
            user_input="test",
            project_type="dsl",
            intermediate_results={"agent1": {"data": {}}},
            agent_outputs={"agent1": {"data": {}}},
            file_path="/path/to/file.pdf",
            extracted_text="some text",
            dsl_structure={"nodes": []},
            metadata={"page_count": 1},
        )
        assert info.project_type == "dsl"
        assert info.file_path == "/path/to/file.pdf"
        assert info.extracted_text == "some text"
        assert info.dsl_structure["nodes"] == []


class TestAgentResponseInfo:

    def test_success_response(self):
        resp = AgentResponseInfo(
            agent_type=AgentType.INTENTAGENT,
            status=AgentStatus.SUCCESS,
            data={"intent": "recognize"},
            thinking_process=["step1"],
            progress=0.5,
        )
        assert resp.agent_type == AgentType.INTENTAGENT
        assert resp.status == AgentStatus.SUCCESS
        assert resp.data["intent"] == "recognize"
        assert resp.progress == 0.5

    def test_failed_response(self):
        resp = AgentResponseInfo(
            agent_type=AgentType.IMAGEAGENT,
            status=AgentStatus.FAILED,
            error_message="Something went wrong",
        )
        assert resp.status == AgentStatus.FAILED
        assert resp.error_message == "Something went wrong"

    def test_requery_response(self):
        resp = AgentResponseInfo(
            agent_type=AgentType.TREENODEAGENT,
            status=AgentStatus.REQUERY,
            requery_question="Which field?",
            requery_id="rq-1",
        )
        assert resp.status == AgentStatus.REQUERY
        assert resp.requery_question == "Which field?"
        assert resp.requery_id == "rq-1"


class TestAgentControllerResult:

    def test_success_result(self):
        result = AgentControllerResult(
            success=True,
            task_id="task-1",
            status=TaskStatus.COMPLETED,
            data={"result": "ok"},
            progress=1.0,
        )
        assert result.success is True
        assert result.status == TaskStatus.COMPLETED
        assert result.progress == 1.0

    def test_failed_result(self):
        result = AgentControllerResult(
            success=False,
            error_message="error",
        )
        assert result.success is False
        assert result.error_message == "error"

    def test_requery_result(self):
        result = AgentControllerResult(
            success=True,
            task_id="task-1",
            status=TaskStatus.REQUERY,
            requery_question="Which format?",
            requery_id="rq-1",
        )
        assert result.status == TaskStatus.REQUERY
        assert result.requery_question == "Which format?"


class TestExportRequest:

    def test_export_request_pdf(self):
        req = ExportRequest(task_id="task-1", format=ExportFormat.PDF)
        assert req.task_id == "task-1"
        assert req.format == ExportFormat.PDF

    def test_export_request_word(self):
        req = ExportRequest(task_id="task-2", format=ExportFormat.WORD)
        assert req.format == ExportFormat.WORD

    def test_export_request_image(self):
        req = ExportRequest(task_id="task-3", format=ExportFormat.IMAGE)
        assert req.format == ExportFormat.IMAGE

    def test_export_request_xml(self):
        req = ExportRequest(task_id="task-4", format=ExportFormat.XML)
        assert req.format == ExportFormat.XML

    def test_export_request_dsl(self):
        req = ExportRequest(task_id="task-5", format=ExportFormat.DSL)
        assert req.format == ExportFormat.DSL


class TestExportResult:

    def test_success_export(self):
        result = ExportResult(
            success=True,
            format=ExportFormat.PDF,
            file_path="/exports/output.pdf",
            download_url="/download/output.pdf",
        )
        assert result.success is True
        assert result.file_path == "/exports/output.pdf"

    def test_failed_export(self):
        result = ExportResult(
            success=False,
            format=ExportFormat.WORD,
            error_message="Export failed",
        )
        assert result.success is False
        assert result.error_message == "Export failed"


class TestWSMessage:

    def test_ws_message_progress(self):
        msg = WSMessage(
            type="progress",
            task_id="task-1",
            data={"progress": 0.5},
        )
        assert msg.type == "progress"
        assert msg.task_id == "task-1"
        assert msg.data["progress"] == 0.5
        assert msg.timestamp is not None

    def test_ws_message_complete(self):
        msg = WSMessage(
            type="complete",
            task_id="task-1",
            data={"status": "completed"},
        )
        assert msg.type == "complete"

    def test_ws_message_error(self):
        msg = WSMessage(
            type="error",
            task_id="task-1",
            data={"message": "error"},
        )
        assert msg.type == "error"
