# d:\health_project\health_project\shared_state.py
"""共享状态管理器，用于在开发模式下确保任务状态一致性"""

import asyncio
from typing import Dict, Any
from threading import Lock
import time

class SharedTaskStorage:
    def __init__(self):
        self._tasks: Dict[str, Any] = {}
        self._lock = Lock()
        self._creation_times: Dict[str, float] = {}

    def add_task(self, task_id: str, task_obj: Any):
        with self._lock:
            self._tasks[task_id] = task_obj
            self._creation_times[task_id] = time.time()

    def get_task(self, task_id: str):
        with self._lock:
            return self._tasks.get(task_id)

    def remove_task(self, task_id: str):
        with self._lock:
            if task_id in self._tasks:
                del self._tasks[task_id]
                if task_id in self._creation_times:
                    del self._creation_times[task_id]

    def get_creation_time(self, task_id: str) -> float:
        with self._lock:
            return self._creation_times.get(task_id, 0)

# 创建全局实例
shared_task_storage = SharedTaskStorage()