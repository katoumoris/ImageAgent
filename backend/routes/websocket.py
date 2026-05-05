import json
import uuid
import asyncio
import logging
from typing import Dict, Set

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from ..core.enums import RequestType, TaskStatus, ProjectType
from ..core.dtos import ChatRequest
from ..models.database import SessionLocal
from ..models.user import User
from ..models.task import Task
from ..services.auth_service import decode_token
from ..services.agent_controller import AgentController
from ..core.exceptions import AuthenticationException

logger = logging.getLogger(__name__)

router = APIRouter()


class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.user_connections: Dict[str, str] = {}

    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        conn_id = str(uuid.uuid4())
        self.active_connections[conn_id] = websocket
        self.user_connections[conn_id] = user_id
        logger.info(f"WebSocket connected: user={user_id}, conn={conn_id}")
        return conn_id

    def disconnect(self, conn_id: str):
        self.active_connections.pop(conn_id, None)
        self.user_connections.pop(conn_id, None)
        logger.info(f"WebSocket disconnected: {conn_id}")

    async def send_message(self, conn_id: str, message: dict):
        ws = self.active_connections.get(conn_id)
        if ws:
            await ws.send_text(json.dumps(message, ensure_ascii=False))

    async def broadcast_to_user(self, user_id: str, message: dict):
        for conn_id, uid in self.user_connections.items():
            if uid == user_id:
                await self.send_message(conn_id, message)


manager = ConnectionManager()


@router.websocket("/ws/{token}")
async def websocket_endpoint(websocket: WebSocket, token: str):
    try:
        payload = decode_token(token)
    except AuthenticationException:
        await websocket.close(code=4001, reason="Invalid token")
        return

    user_id = payload["user_id"]
    conn_id = await manager.connect(websocket, user_id)

    try:
        while True:
            raw_data = await websocket.receive_text()
            try:
                data = json.loads(raw_data)
            except json.JSONDecodeError:
                await manager.send_message(conn_id, {
                    "type": "error",
                    "data": {"error": "Invalid JSON"},
                })
                continue

            msg_type = data.get("type", "")

            if msg_type == "recognize":
                await handle_recognize(conn_id, user_id, data)
            elif msg_type == "chat":
                await handle_chat(conn_id, user_id, data)
            elif msg_type == "reply":
                await handle_reply(conn_id, user_id, data)
            elif msg_type == "ping":
                await manager.send_message(conn_id, {"type": "pong"})
            else:
                await manager.send_message(conn_id, {
                    "type": "error",
                    "data": {"error": f"Unknown message type: {msg_type}"},
                })

    except WebSocketDisconnect:
        manager.disconnect(conn_id)
    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)
        manager.disconnect(conn_id)


async def report_handler(conn_id: str, message: dict):
    await manager.send_message(conn_id, message)


async def handle_recognize(conn_id: str, user_id: str, data: dict):
    db = SessionLocal()
    try:
        task_id = data.get("task_id")
        if not task_id:
            await manager.send_message(conn_id, {"type": "error", "data": {"error": "task_id required"}})
            return

        task = db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()
        if not task:
            await manager.send_message(conn_id, {"type": "error", "data": {"error": "Task not found"}})
            return

        task.status = TaskStatus.PROCESSING
        db.commit()

        await manager.send_message(conn_id, {
            "type": "status",
            "task_id": task_id,
            "data": {"status": "processing", "message": "Starting document recognition..."},
        })

        chat_request = ChatRequest(
            request_id=str(uuid.uuid4()),
            request_type=task.request_type,
            content=data.get("content", "Recognize and extract all content from this document"),
            user_id=user_id,
            task_id=task_id,
            extra_params={
                "file_path": task.original_file_path,
                "project_type": data.get("project_type", ProjectType.DSL.value),
            },
        )

        controller = AgentController(
            report_handler=lambda msg: asyncio.create_task(
                manager.send_message(conn_id, msg)
            )
        )

        await manager.send_message(conn_id, {
            "type": "thinking",
            "task_id": task_id,
            "data": {"message": "Analyzing document with ImageAgent..."},
        })

        result = controller.handle_agent_task(chat_request)

        for thought in result.thinking_log:
            await manager.send_message(conn_id, {
                "type": "thinking",
                "task_id": task_id,
                "data": {"message": thought},
            })

        task.status = result.status
        task.dsl_structure = result.dsl_structure
        task.extracted_text = result.data.get("extracted_text", "")
        task.thinking_log = result.thinking_log
        task.current_requery_id = result.requery_id
        task.requery_question = result.requery_question
        task.error_message = result.error_message
        task.progress = str(result.progress)
        db.commit()

        await manager.send_message(conn_id, {
            "type": "result",
            "task_id": task_id,
            "data": {
                "success": result.success,
                "status": result.status.value,
                "dsl_structure": result.dsl_structure,
                "extracted_text": task.extracted_text,
                "requery_question": result.requery_question,
                "requery_id": result.requery_id,
                "progress": result.progress,
            },
        })

    except Exception as e:
        logger.error(f"Recognize error: {e}", exc_info=True)
        await manager.send_message(conn_id, {"type": "error", "data": {"error": str(e)}})
    finally:
        db.close()


async def handle_chat(conn_id: str, user_id: str, data: dict):
    db = SessionLocal()
    try:
        task_id = data.get("task_id")
        content = data.get("content", "")
        if not task_id or not content:
            await manager.send_message(conn_id, {"type": "error", "data": {"error": "task_id and content required"}})
            return

        task = db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()
        if not task:
            await manager.send_message(conn_id, {"type": "error", "data": {"error": "Task not found"}})
            return

        await manager.send_message(conn_id, {
            "type": "status",
            "task_id": task_id,
            "data": {"status": "processing", "message": "Processing your request..."},
        })

        chat_request = ChatRequest(
            request_id=str(uuid.uuid4()),
            request_type=task.request_type,
            content=content,
            user_id=user_id,
            task_id=task_id,
            extra_params={
                "file_path": task.original_file_path,
                "project_type": data.get("project_type", ProjectType.DSL.value),
                "dsl_structure": task.dsl_structure,
            },
        )

        controller = AgentController(
            report_handler=lambda msg: asyncio.create_task(
                manager.send_message(conn_id, msg)
            )
        )

        result = controller.handle_agent_task(chat_request)

        for thought in result.thinking_log:
            await manager.send_message(conn_id, {
                "type": "thinking",
                "task_id": task_id,
                "data": {"message": thought},
            })

        if result.dsl_structure:
            task.dsl_structure = result.dsl_structure
        task.thinking_log = result.thinking_log
        task.status = result.status
        task.current_requery_id = result.requery_id
        task.requery_question = result.requery_question
        task.error_message = result.error_message
        task.progress = str(result.progress)
        db.commit()

        await manager.send_message(conn_id, {
            "type": "result",
            "task_id": task_id,
            "data": {
                "success": result.success,
                "status": result.status.value,
                "dsl_structure": result.dsl_structure,
                "requery_question": result.requery_question,
                "requery_id": result.requery_id,
                "progress": result.progress,
            },
        })

    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        await manager.send_message(conn_id, {"type": "error", "data": {"error": str(e)}})
    finally:
        db.close()


async def handle_reply(conn_id: str, user_id: str, data: dict):
    db = SessionLocal()
    try:
        task_id = data.get("task_id")
        answer = data.get("answer", "")
        if not task_id:
            await manager.send_message(conn_id, {"type": "error", "data": {"error": "task_id required"}})
            return

        task = db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()
        if not task:
            await manager.send_message(conn_id, {"type": "error", "data": {"error": "Task not found"}})
            return

        chat_request = ChatRequest(
            request_id=str(uuid.uuid4()),
            request_type=task.request_type,
            content=answer,
            user_id=user_id,
            task_id=task_id,
            requery_id=task.current_requery_id,
            requery_answer=answer,
            extra_params={
                "file_path": task.original_file_path,
                "dsl_structure": task.dsl_structure,
            },
        )

        controller = AgentController(
            report_handler=lambda msg: asyncio.create_task(
                manager.send_message(conn_id, msg)
            )
        )

        result = controller.handle_agent_task(chat_request)

        for thought in result.thinking_log:
            await manager.send_message(conn_id, {
                "type": "thinking",
                "task_id": task_id,
                "data": {"message": thought},
            })

        if result.dsl_structure:
            task.dsl_structure = result.dsl_structure
        task.status = result.status
        task.current_requery_id = result.requery_id
        task.requery_question = result.requery_question
        task.error_message = result.error_message
        task.thinking_log = result.thinking_log
        task.progress = str(result.progress)
        db.commit()

        await manager.send_message(conn_id, {
            "type": "result",
            "task_id": task_id,
            "data": {
                "success": result.success,
                "status": result.status.value,
                "dsl_structure": result.dsl_structure,
                "requery_question": result.requery_question,
                "progress": result.progress,
            },
        })

    except Exception as e:
        logger.error(f"Reply error: {e}", exc_info=True)
        await manager.send_message(conn_id, {"type": "error", "data": {"error": str(e)}})
    finally:
        db.close()
