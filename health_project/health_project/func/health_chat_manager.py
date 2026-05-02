"""
健康聊天管理模块
用于处理用户与AI健康助手的对话
"""
from .process_health_chat import health_chat_manager


async def stream_health_chat(user_message: str, chat_history: list):
    """
    处理健康聊天请求的核心函数
    
    参数:
        user_message: 用户的消息
        chat_history: 聊天历史记录
        
    返回:
        异步生成器，逐步返回AI的回复
    """
    # 构建聊天历史
    messages = []
    
    # 添加历史消息
    for msg in chat_history:
        messages.append(msg)
    
    # 添加新的用户消息
    messages.append({"role": "user", "content": user_message})
    
    # 使用真正的健康聊天管理器
    async for chunk in health_chat_manager.stream_health_chat(messages):
        yield chunk