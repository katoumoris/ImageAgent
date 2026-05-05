import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Text, JSON, Enum as SAEnum, ForeignKey
from .database import Base
from ..core.enums import TaskStatus, RequestType


class Task(Base):
    __tablename__ = "tasks"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    project_id = Column(String, ForeignKey("projects.id"), nullable=True, index=True)
    title = Column(String, default="Untitled Task")
    request_type = Column(SAEnum(RequestType), nullable=False)
    status = Column(SAEnum(TaskStatus), default=TaskStatus.PENDING)
    original_file_path = Column(String, nullable=True)
    original_file_name = Column(String, nullable=True)
    dsl_structure = Column(JSON, nullable=True)
    extracted_text = Column(Text, nullable=True)
    thinking_log = Column(JSON, default=list)
    current_requery_id = Column(String, nullable=True)
    requery_question = Column(String, nullable=True)
    error_message = Column(Text, nullable=True)
    progress = Column(String, default="0.0")
    task_metadata = Column("metadata", JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
