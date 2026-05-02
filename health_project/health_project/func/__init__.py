"""
功能模块初始化文件
统一配置大模型实例，供各功能模块调用
"""

from langchain_openai import ChatOpenAI
from ..config import get_llm_api_key, get_llm_base_url, get_model_name

# 定义一个懒加载的LLM类
class LazyLLM:
    def __init__(self):
        self._instance = None
    
    def _get_instance(self):
        if self._instance is None:
            self._instance = ChatOpenAI(
                api_key=get_llm_api_key().get_secret_value(),  # 使用get_secret_value()获取真实值
                base_url=get_llm_base_url(),
                model=get_model_name(),
                temperature=0.5,  # 平衡创造性与稳定性
            )
        return self._instance
    
    def __getattr__(self, name):
        # 延迟获取实例并代理所有属性访问
        instance = self._get_instance()
        return getattr(instance, name)

# 模块级大模型实例（单例模式）- 使用懒加载
LLM = LazyLLM()

__all__ = ["LLM"]