import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session

from ..models.database import get_db
from ..models.task import Task
from ..models.user import User
from ..core.enums import RequestType, TaskStatus, ExportFormat, ProjectType
from ..core.dtos import ChatRequest, ExportRequest
from ..core.exceptions import AuthenticationException, TaskNotFoundException
from ..services.auth_service import decode_token
from ..services.agent_controller import AgentController
from ..services.export_service import ExportService
from ..utils.file_utils import (
    is_supported_file,
    validate_file_size,
    save_upload_file,
    get_file_type,
)

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def get_user_from_token(authorization: str = "", db: Session = Depends(get_db)):
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing authorization")
    token = authorization.replace("Bearer ", "")
    try:
        payload = decode_token(token)
    except AuthenticationException:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user = db.query(User).filter(User.id == payload["user_id"]).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user, payload


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    user, payload = get_user_from_token(authorization, db)

    content = await file.read()
    if not validate_file_size(content):
        raise HTTPException(status_code=413, detail=f"File size exceeds {50}MB limit")
    if not is_supported_file(file.filename):
        raise HTTPException(status_code=400, detail="Unsupported file type")

    file_id, file_path = save_upload_file(content, file.filename)
    file_type = get_file_type(file.filename)
    request_type = RequestType.LOCAL_IMAGE if file_type == "image" else RequestType.LOCAL_TEXT

    task = Task(
        user_id=str(user.id),
        title=file.filename,
        request_type=request_type,
        status=TaskStatus.PENDING,
        original_file_path=file_path,
        original_file_name=file.filename,
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    return {
        "task_id": str(task.id),
        "file_id": file_id,
        "file_name": file.filename,
        "file_type": file_type,
        "original_file_path": file_path,
        "request_type": request_type.value,
        "status": task.status.value,
    }


@router.post("/recognize")
async def recognize_task(
    task_id: str = Form(...),
    content: str = Form(default="Please recognize and extract content from this document"),
    project_type: str = Form(default=ProjectType.DSL.value),
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    user, payload = get_user_from_token(authorization, db)

    task = db.query(Task).filter(Task.id == task_id, Task.user_id == str(user.id)).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    task.status = TaskStatus.PROCESSING
    db.commit()

    chat_request = ChatRequest(
        request_id=str(uuid.uuid4()),
        request_type=task.request_type,
        content=content,
        user_id=str(user.id),
        task_id=str(task.id),
        extra_params={
            "file_path": task.original_file_path,
            "project_type": project_type,
        },
    )

    controller = AgentController()
    result = controller.handle_agent_task(chat_request)

    task.status = result.status
    task.dsl_structure = result.dsl_structure
    task.extracted_text = result.data.get("extracted_text", "")
    task.thinking_log = result.thinking_log
    task.current_requery_id = result.requery_id
    task.requery_question = result.requery_question
    task.error_message = result.error_message
    task.progress = str(result.progress)
    db.commit()

    return {
        "task_id": str(task.id),
        "status": result.status.value,
        "dsl_structure": result.dsl_structure,
        "extracted_text": task.extracted_text,
        "requery_question": result.requery_question,
        "requery_id": result.requery_id,
        "error_message": result.error_message,
        "thinking_log": result.thinking_log,
        "progress": result.progress,
    }


@router.post("/chat")
async def chat_with_task(
    task_id: str = Form(...),
    content: str = Form(...),
    project_type: str = Form(default=ProjectType.DSL.value),
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    user, payload = get_user_from_token(authorization, db)

    task = db.query(Task).filter(Task.id == task_id, Task.user_id == str(user.id)).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    chat_request = ChatRequest(
        request_id=str(uuid.uuid4()),
        request_type=task.request_type,
        content=content,
        user_id=str(user.id),
        task_id=str(task.id),
        extra_params={
            "file_path": task.original_file_path,
            "project_type": project_type,
            "dsl_structure": task.dsl_structure,
        },
    )

    controller = AgentController()
    result = controller.handle_agent_task(chat_request)

    if result.dsl_structure:
        task.dsl_structure = result.dsl_structure
    task.thinking_log = result.thinking_log
    task.status = result.status
    task.current_requery_id = result.requery_id
    task.requery_question = result.requery_question
    task.error_message = result.error_message
    task.progress = str(result.progress)
    db.commit()

    return {
        "task_id": str(task.id),
        "status": result.status.value,
        "dsl_structure": result.dsl_structure,
        "requery_question": result.requery_question,
        "requery_id": result.requery_id,
        "error_message": result.error_message,
        "thinking_log": result.thinking_log,
        "progress": result.progress,
    }


@router.post("/{task_id}/reply")
async def reply_requery(
    task_id: str,
    answer: str = Form(...),
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    user, payload = get_user_from_token(authorization, db)

    task = db.query(Task).filter(Task.id == task_id, Task.user_id == str(user.id)).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    chat_request = ChatRequest(
        request_id=str(uuid.uuid4()),
        request_type=task.request_type,
        content=answer,
        user_id=str(user.id),
        task_id=str(task.id),
        requery_id=task.current_requery_id,
        requery_answer=answer,
        extra_params={
            "file_path": task.original_file_path,
            "dsl_structure": task.dsl_structure,
        },
    )

    controller = AgentController()
    result = controller.handle_agent_task(chat_request)

    if result.dsl_structure:
        task.dsl_structure = result.dsl_structure
    task.status = result.status
    task.current_requery_id = result.requery_id
    task.requery_question = result.requery_question
    task.error_message = result.error_message
    task.thinking_log = result.thinking_log
    task.progress = str(result.progress)
    db.commit()

    return {
        "task_id": str(task.id),
        "status": result.status.value,
        "dsl_structure": result.dsl_structure,
        "requery_question": result.requery_question,
        "error_message": result.error_message,
        "thinking_log": result.thinking_log,
        "progress": result.progress,
    }


@router.put("/{task_id}/structure")
async def update_structure(
    task_id: str,
    structure: dict,
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    user, payload = get_user_from_token(authorization, db)

    task = db.query(Task).filter(Task.id == task_id, Task.user_id == str(user.id)).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    task.dsl_structure = structure
    db.commit()

    return {"task_id": str(task.id), "status": "updated", "dsl_structure": task.dsl_structure}


@router.get("/{task_id}")
async def get_task(
    task_id: str,
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    user, payload = get_user_from_token(authorization, db)

    task = db.query(Task).filter(Task.id == task_id, Task.user_id == str(user.id)).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    return {
        "task_id": str(task.id),
        "title": task.title,
        "request_type": task.request_type.value,
        "status": task.status.value,
        "dsl_structure": task.dsl_structure,
        "extracted_text": task.extracted_text,
        "requery_question": task.requery_question,
        "thinking_log": task.thinking_log,
        "progress": float(task.progress or 0),
        "file_name": task.original_file_name,
        "file_type": "image" if task.request_type.value == "local_image" else "document",
        "original_file_path": task.original_file_path,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "updated_at": task.updated_at.isoformat() if task.updated_at else None,
    }


@router.get("/")
async def list_tasks(
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    user, payload = get_user_from_token(authorization, db)

    tasks = db.query(Task).filter(Task.user_id == str(user.id)).order_by(Task.created_at.desc()).all()

    return [
        {
            "task_id": str(t.id),
            "title": t.title,
            "status": t.status.value,
            "request_type": t.request_type.value,
            "progress": float(t.progress or 0),
            "file_name": t.original_file_name,
            "file_type": "image" if t.request_type.value == "local_image" else "document",
            "original_file_path": t.original_file_path,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        }
        for t in tasks
    ]


@router.delete("/{task_id}")
async def delete_task(
    task_id: str,
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    user, payload = get_user_from_token(authorization, db)
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == str(user.id)).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(task)
    db.commit()
    return {"task_id": task_id, "status": "deleted"}


@router.post("/{task_id}/export")
async def export_task(
    task_id: str,
    format: str = Form(...),
    authorization: str = Header(None),
    db: Session = Depends(get_db),
):
    user, payload = get_user_from_token(authorization, db)
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == str(user.id)).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if not task.dsl_structure:
        raise HTTPException(status_code=400, detail="No DSL structure to export")

    export_service = ExportService()
    export_request = ExportRequest(task_id=str(task.id), format=ExportFormat(format))

    result = export_service.export(export_request, task.dsl_structure)

    if not result.success:
        raise HTTPException(status_code=500, detail=result.error_message)

    return {
        "success": True,
        "format": result.format.value,
        "download_url": result.download_url,
    }
