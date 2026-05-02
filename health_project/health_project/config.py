"""
项目环境变量管理模块

核心功能：
- 加载 .env 文件中的环境变量
- 确保关键环境变量存在，缺失时提示用户输入
- 用 pydantic 安全处理敏感数据
"""

import os
from getpass import getpass
from pathlib import Path
from dotenv import load_dotenv, set_key
from pydantic import SecretStr

# ===== 全局配置 =====
# 定位.env 文件路径（当前脚本所在目录）
ENV_PATH = Path(__file__).parent / ".env"

# 加载.env 文件中的环境变量到 os.environ
load_dotenv(ENV_PATH)


# ===== 核心工具函数 =====
def ensure_env_var(env_name: str, prompt: str = "", default: str = "") -> str:
    """
    确保环境变量存在，如果不存在则提示用户输入并保存到.env 文件
    
    参数说明：
    - env_name: 要检查的环境变量名（如"OPENAI_API_KEY"）
    - prompt: 变量缺失时的提示语（默认用"请输入{env_name}: "）
    - default: 默认值（如果用户不输入则用这个）
    
    返回值：最终的环境变量值
    """
    # 第一步：尝试从环境变量中获取值，没有则用默认值
    value = os.getenv(env_name, default)
    
    # 第二步：如果获取到的值为空（说明变量不存在/为空）
    if not value:
        # 补全提示语
        prompt = prompt or f"请输入{env_name}: "
        # 用 getpass 安全输入（输入时不显示明文）
        value = getpass(prompt) or default
        
        # 第三步：如果用户输入了有效值
        if value:
            # 1. 设置到当前进程的环境变量中（临时生效）
            os.environ[env_name] = value
            # 2. 写入.env 文件（永久生效）
            set_key(ENV_PATH, env_name, value)
    
    # 返回最终的变量值
    return value


# ===== 业务级函数（封装不同场景的环境变量获取） =====

def get_llm_api_key() -> SecretStr:
    """
    获取大模型 API 密钥（敏感数据，用 SecretStr 包装）
    
    返回值：SecretStr 类型的 API 密钥
    """
    api_key = ensure_env_var("OPENAI_API_KEY", "请输入大模型 API 密钥：")
    return SecretStr(api_key)


def get_model_name() -> str:
    """
    获取模型名称（默认值 qwen-plus）
    
    返回值：模型名称字符串
    """
    return ensure_env_var("MODEL_NAME", default="qwen-plus")


def get_llm_base_url() -> str | None:
    """
    获取 LLM 基础 URL（可选，为空则返回 None）
    
    返回值：LLM 基础 URL 或 None
    """
    url = ensure_env_var(
        "LLM_BASE_URL",
        "请输入 LLM 服务基础 URL (可选): ",
        default=""
    )
    return url or None


def get_upload_folder() -> str:
    """
    获取上传文件夹路径（默认 upload）
    
    返回值：上传文件夹路径
    """
    return ensure_env_var("UPLOAD_FOLDER", default="upload")


# ===== 手动设置环境变量的函数 =====

def set_env_variable(env_name: str, value: str) -> None:
    """
    手动设置环境变量并保存到.env 文件（主动修改场景）
    
    参数：
    - env_name: 环境变量名
    - value: 环境变量值
    """
    # 1. 设置到当前进程环境变量（临时）
    os.environ[env_name] = value
    # 2. 写入.env 文件（永久）
    set_key(ENV_PATH, env_name, value)