"""
健康助手对话功能模块
支持多轮健康咨询对话，维持上下文连贯性
"""

import asyncio
from typing import Dict, List
from langchain.memory import ConversationBufferMemory
from langchain.prompts import PromptTemplate
from langchain.schema import HumanMessage
from . import LLM

# 存储所有会话的聊天记录，使用会话ID作为键
# 格式: { session_id: [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]}
chat_sessions: Dict[str, List[Dict[str, str]]] = {}

# 健康对话系统提示词
HEALTH_CHAT_PROMPT = """
你是一位专业的健康管理助手，需要为用户提供科学、安全的健康建议。请遵循以下准则：
1. 回答基于医学常识，避免提供未经证实的信息
2. 对于需要专业诊断的问题（如具体病症判断、用药建议），必须引导用户咨询医生
3. 可提供饮食、运动、作息等生活方式的健康指导
4. 保持友好、耐心的语气，用词通俗易懂
5. 结合对话历史，理解用户的上下文需求

对话历史：
{history}

用户当前问题：{input}

请以健康助手身份回复，确保专业且安全。
"""


class HealthChatManager:
    """健康聊天管理器，处理对话逻辑和记忆管理"""
    
    def __init__(self):
        # 对话记忆存储
        self.memory = ConversationBufferMemory(
            return_messages=True,  # 加载记忆时返回LangChain的Message对象
            memory_key="history"   # 记忆的键名，与提示词模板中的{history}对应
        )
        # 对话模板
        self.prompt_template = PromptTemplate(
            input_variables=["history", "input"],
            template=HEALTH_CHAT_PROMPT
        )
    
    def sync_message_history(self, messages: List[Dict[str, str]]):
        """
        同步外部消息历史到记忆系统
        
        Args:
            messages (List[Dict[str, str]]): 对话历史列表
                格式要求:
                    [
                        {"role": "user", "content": "用户提问内容"},
                        {"role": "assistant", "content": "助手回复内容"},
                        ...
                    ]
        """
        # 先清除现有记忆，避免重复
        self.memory.clear()
        # 添加消息到记忆
        for msg in messages:
            if msg["role"] == "user":
                self.memory.chat_memory.add_user_message(msg["content"])
            elif msg["role"] == "assistant":
                self.memory.chat_memory.add_ai_message(msg["content"])
    
    async def stream_health_chat(self, messages: List[Dict[str, str]]):
        """
        处理健康对话并流式输出响应
        
        Args:
            messages (List[Dict[str, str]]): 对话历史列表
                格式要求:
                    [
                        {"role": "user", "content": "用户提问内容"},
                        {"role": "assistant", "content": "助手回复内容"},
                        ...
                    ]
        
        Returns:
            AsyncGenerator[str, None]: 异步生成器，用于流式输出响应内容片段
        """
        try:
            # 同步对话历史
            self.sync_message_history(messages)
            
            # 获取最新用户问题
            latest_question = next(
                msg["content"] for msg in reversed(messages) if msg["role"] == "user"
            )
            
            # 获取对话历史字符串
            history_messages = self.memory.load_memory_variables({})["history"]
            history_str = "\n".join(
                [
                    f"{'用户' if isinstance(msg, HumanMessage) else '助手'}: {msg.content}"
                    for msg in history_messages
                ]
            )
            
            # 构建完整提示词
            prompt = self.prompt_template.format(
                history=history_str,
                input=latest_question
            )
            
            # 流式获取响应并yield
            full_response = ""
            async for chunk in LLM.astream([HumanMessage(content=prompt)]):
                if chunk.content:
                    full_response += chunk.content  # type: ignore
                    yield chunk.content
            
            # 将完整响应添加到记忆中
            self.memory.chat_memory.add_ai_message(full_response)
            
        except StopIteration:
            yield "未找到用户问题，请检查输入"
        except Exception as e:
            error_msg = str(e)
            if "Invalid Authentication" in error_msg:
                yield "认证失败：请检查API密钥是否正确"
            else:
                yield f"对话处理出错：{error_msg}，请稍后再试"


# 创建全局实例
health_chat_manager = HealthChatManager()


# 测试函数
async def process_health_chat():
    """用于测试的函数"""
    print("健康助手聊天系统（输入 'quit' 结束对话）")
    print("=" * 50)
    print("请输入你的健康问题：\n")
    
    # 初始化对话历史列表
    conversation_history = []
    
    # 持续聊天
    while True:
        # 1. 获取用户输入
        user_input = input("用户: ")
        
        # 2. 检查是否退出
        if user_input.lower() == "quit":
            print("对话结束，再见！")
            break
        
        # 3. 添加用户输入到对话历史
        conversation_history.append({"role": "user", "content": user_input})
        
        # 4. 获取流式响应并打印
        print("助手: ", end="", flush=True)
        full_response = ""
        
        # 5. 流式接收并输出回复
        async for chunk in health_chat_manager.stream_health_chat(conversation_history):
            print(chunk, end="", flush=True)
            full_response += chunk  # type: ignore
        
        # 6. 添加助手回复到对话历史
        conversation_history.append({"role": "assistant", "content": full_response})
        print("\n")  # 换行分隔对话


if __name__ == "__main__":
    # 运行命令:
    # python -m health_project.func.process_health_chat
    print("单元测试-健康对话")
    asyncio.run(process_health_chat())