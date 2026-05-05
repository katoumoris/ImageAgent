import uuid
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from ..config import REQUERY_TTL_SECONDS

logger = logging.getLogger(__name__)


class RequeryManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._requery_store: Dict[str, Dict[str, Any]] = {}
        self._ttl_seconds = REQUERY_TTL_SECONDS
        logger.info(f"RequeryManager initialized with TTL={self._ttl_seconds}s")

    def create_requery(
        self,
        task_id: str,
        question: str,
        context: Dict[str, Any],
        remaining_chain: list,
        current_index: int,
    ) -> str:
        self._cleanup_expired()
        requery_id = str(uuid.uuid4())
        self._requery_store[requery_id] = {
            "task_id": task_id,
            "question": question,
            "context": context,
            "remaining_chain": remaining_chain,
            "current_index": current_index,
            "created_at": datetime.utcnow(),
            "answered": False,
        }
        logger.info(f"Created requery {requery_id} for task {task_id}: {question}")
        return requery_id

    def get_requery(self, requery_id: str) -> Optional[Dict[str, Any]]:
        self._cleanup_expired()
        data = self._requery_store.get(requery_id)
        if data is None:
            logger.warning(f"Requery {requery_id} not found or expired")
        return data

    def answer_requery(self, requery_id: str, answer: str) -> Optional[Dict[str, Any]]:
        self._cleanup_expired()
        data = self._requery_store.get(requery_id)
        if data is None:
            return None
        data["answer"] = answer
        data["answered"] = True
        data["answered_at"] = datetime.utcnow()
        logger.info(f"Requery {requery_id} answered: {answer}")
        return data

    def remove_requery(self, requery_id: str):
        self._requery_store.pop(requery_id, None)

    def get_task_requeries(self, task_id: str) -> list:
        self._cleanup_expired()
        return [
            {"requery_id": rid, "question": data["question"], "answered": data["answered"]}
            for rid, data in self._requery_store.items()
            if data["task_id"] == task_id
        ]

    def _cleanup_expired(self):
        cutoff = datetime.utcnow() - timedelta(seconds=self._ttl_seconds)
        expired = [
            rid for rid, data in self._requery_store.items()
            if data["created_at"] < cutoff
        ]
        for rid in expired:
            self._requery_store.pop(rid, None)
        if expired:
            logger.info(f"Cleaned up {len(expired)} expired requeries")
