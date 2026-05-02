"""SSE管理器 - 用于管理服务器发送事件（SSE）连接"""
import asyncio
from typing import Dict, Type, Any, Optional
from fastapi import Request
from fastapi.responses import StreamingResponse
import json


class Task:
    """基础任务类"""
    def __init__(self, task_id: str):
        self.task_id = task_id
        self.queue = asyncio.Queue()


class SSEManager:
    """SSE管理器类"""
    def __init__(self, default_cleanup_delay: int = 1800):
        # active_tasks存储任务实例
        self.active_tasks: Dict[str, Task] = {}
        self.default_cleanup_delay = default_cleanup_delay

    def create_task(self, task_cls: Type[Task], **kwargs) -> str:
        """创建新任务"""
        import uuid
        task_id = str(uuid.uuid4())
        task = task_cls(task_id, **kwargs)
        self.active_tasks[task_id] = task
        return task_id

    def get_task(self, task_id: str, task_cls: Type[Task]) -> Optional[Task]:
        """获取任务实例"""
        task = self.active_tasks.get(task_id)
        if isinstance(task, task_cls):
            return task
        return None

    async def send_event(self, task_id: str, event: str, data: Any):
        """发送事件到指定任务"""
        task = self.active_tasks.get(task_id)
        if task:
            event_data = {
                "event": event,
                "data": data
            }
            await task.queue.put(event_data)

    async def cleanup_task(self, task_id: str):
        """清理任务"""
        if task_id in self.active_tasks:
            del self.active_tasks[task_id]

    async def create_stream_response(
        self,
        request: Request,
        task_id: str,
        task_cls: Type[Task],
        done_event: str = "done",
        error_event: str = "error"
    ) -> StreamingResponse:
        """创建SSE流式响应"""
        # 等待任务最多5秒，确保任务可用
        timeout = 5.0
        start_time = asyncio.get_event_loop().time()
        task = None
        
        while asyncio.get_event_loop().time() - start_time < timeout:
            task = self.get_task(task_id, task_cls)
            if task:
                break
            await asyncio.sleep(0.1)  # 短暂等待
        
        if not task:
            yield_data = f"data: {json.dumps({'error': 'Task not found or not ready', 'task_id': task_id})}\n\n"
            return StreamingResponse(
                iter([yield_data]),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "Access-Control-Allow-Origin": "*",
                }
            )
        
        async def event_generator():
            try:
                while True:
                    # 检查客户端是否断开连接
                    if await request.is_disconnected():
                        break

                    try:
                        # 等待队列中的事件，超时时间为30秒
                        item = await asyncio.wait_for(task.queue.get(), timeout=30.0)
                        event_str = f"event: {item['event']}\n"
                        data_str = f"data: {json.dumps(item)}\n\n"
                        yield event_str + data_str
                        
                        # 如果收到完成或错误事件，则退出循环
                        if item['event'] == done_event or item['event'] == error_event:
                            break
                    except asyncio.TimeoutError:
                        # 发送心跳消息，防止连接断开
                        yield ": heartbeat\n\n"
                        continue
            except Exception as e:
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
            finally:
                # 可选：延迟清理任务，以便客户端能接收到所有消息
                pass

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
            }
        )


# 导出类
__all__ = ["Task", "SSEManager"]