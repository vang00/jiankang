"""
智能健康助手功能的路由模块
技术栈：FastAPI路由、Pydantic数据校验、SSE（基于SSEManager）、异步任务处理
"""
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any, List

from fastapi import Request, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from . import router, templates
from .util import SSEManager, Task

# 导入健康聊天管理函数
from health_project.func.health_chat_manager import stream_health_chat

# 使用全局SSE管理器实例
from ..global_sse_manager import health_sse_manager
chat_sse_manager = health_sse_manager  # 重用健康SSE管理器


class ChatRequest(BaseModel):
    """聊天请求模型"""
    session_id: Optional[str] = Field(None, description="会话标识")
    user_message: str = Field(..., description="用户消息")


class ChatTask(Task):
    """聊天任务类
    扩展Task基类，用于存储聊天历史记录
    """
    def __init__(self, task_id: str):
        super().__init__(task_id)
        self.history: List[Dict[str, str]] = []
        """聊天历史记录，格式为[{"role": "user/assistant", "content": "..."}]"""


@router.get(
    "/chat",
    response_class=HTMLResponse,
    tags=["健康助手"],
    description="健康助手聊天页面",
)
async def chat_page(request: Request):
    """健康助手聊天页面路由
    返回健康助手聊天页面的HTML模板
    """
    return templates.TemplateResponse("health_chat.html", {"request": request})


@router.post(
    "/chat/submit",
    tags=["健康助手"],
    description="提交聊天请求",
)
async def submit_chat_request(
    session_id: Optional[str] = Form(None, description="会话标识"),
    user_message: str = Form(..., description="用户消息")
):
    """聊天请求提交接口
    接收用户消息，创建新会话或复用已有会话，启动后台异步处理
    """
    try:
        # 验证用户消息
        if not user_message or not user_message.strip():
            raise HTTPException(status_code=400, detail="用户消息不能为空")

        # 处理会话ID
        if session_id:
            # 尝试获取现有会话
            task = chat_sse_manager.get_task(session_id, ChatTask)
            if not task:
                # 如果会话不存在，创建新会话
                task_id = chat_sse_manager.create_task(ChatTask)
                task = chat_sse_manager.get_task(task_id, ChatTask)
            else:
                task_id = session_id
        else:
            # 创建新会话
            task_id = chat_sse_manager.create_task(ChatTask)
            task = chat_sse_manager.get_task(task_id, ChatTask)

        if task:
            # 添加用户消息到历史记录
            task.history.append({"role": "user", "content": user_message})

            # 启动后台任务处理聊天
            asyncio.create_task(process_chat(task_id, user_message))

            # 安排任务清理
            asyncio.create_task(chat_sse_manager.cleanup_task(task_id))

        return {
            "session_id": task_id,
            "message": "聊天请求已提交，请通过SSE获取回复"
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"提交失败: {str(e)}")


@router.get(
    "/chat/stream/{session_id}",
    tags=["健康助手"],
    description="通过SSE获取实时聊天回复",
)
async def stream_chat_response(request: Request, session_id: str):
    """SSE流式响应接口
    实时返回AI聊天回复
    """
    # 验证会话是否存在
    task = chat_sse_manager.get_task(session_id, ChatTask)
    if not task:
        raise HTTPException(
            status_code=404,
            detail="会话不存在或已过期"
        )

    # 创建SSE流式响应
    return await chat_sse_manager.create_stream_response(
        request=request,
        task_id=session_id,
        task_cls=ChatTask,
        done_event="done",
        error_event="error",
        timeout=60.0
    )


async def process_chat(task_id: str, user_message: str):
    """后台聊天处理逻辑
    调用stream_health_chat函数，通过SSE推送回复
    """
    try:
        # 获取任务
        task = chat_sse_manager.get_task(task_id, ChatTask)
        if not task:
            raise ValueError(f"任务 {task_id} 不存在")

        # 发送开始处理的消息
        await chat_sse_manager.send_event(
            task_id,
            "status",
            {"status": "processing", "message": "正在处理您的请求..."}
        )

        # 调用健康聊天处理函数
        try:
            # 准备聊天历史
            chat_history = task.history
            
            # 调用stream_health_chat函数处理对话
            async for chunk in stream_health_chat(user_message, chat_history):
                # 发送聊天回复的每个部分
                await chat_sse_manager.send_event(
                    task_id,
                    "chat_message",
                    {"chunk": chunk}
                )
        except Exception as e:
            # 发送错误消息
            await chat_sse_manager.send_event(
                task_id,
                "error",
                {"status": "error", "message": f"处理聊天时出错: {str(e)}"}
            )
            return

        # 发送完成消息
        await chat_sse_manager.send_event(
            task_id,
            "done",
            {"status": "completed", "message": "聊天处理完成"}
        )

    except Exception as e:
        # 发送错误消息
        await chat_sse_manager.send_event(
            task_id,
            "error",
            {"status": "error", "message": str(e)}
        )


# 添加直接聊天消息的端点
@router.post(
    "/chat/message",
    tags=["健康助手"],
    description="直接发送聊天消息（流式返回）",
)
async def direct_chat_message(
    session_id: Optional[str] = Form(None, description="会话标识"),
    user_message: str = Form(..., description="用户消息")
):
    """直接发送聊天消息
    接收用户消息并直接流式返回AI回复
    """
    try:
        # 验证用户消息
        if not user_message or not user_message.strip():
            raise HTTPException(status_code=400, detail="用户消息不能为空")
        
        # 直接调用聊天函数
        from fastapi.responses import StreamingResponse
        
        # 准备空的历史记录（简化版本）
        chat_history = []
        
        return StreamingResponse(
            stream_health_chat(user_message, chat_history),
            media_type="text/plain"
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))