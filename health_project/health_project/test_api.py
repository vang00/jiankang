# 创建一个测试脚本 test_api.py
import os
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv(Path(__file__).parent / ".env")

# 获取配置
api_key = os.getenv("OPENAI_API_KEY")
model_name = os.getenv("MODEL_NAME", "qwen-plus")
base_url = os.getenv("LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")

print(f"API Key: {'*' * (len(api_key)-5) + api_key[-5:] if api_key else 'Not found'}")
print(f"Model Name: {model_name}")
print(f"Base URL: {base_url}")

# 测试API连接
try:
    from openai import OpenAI
    
    client = OpenAI(
        api_key=api_key,
        base_url=base_url
    )
    
    # 发送一个简单的测试请求
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": "你好，请回复'测试成功'四个字"}],
        temperature=0.1
    )
    
    print(f"API连接测试结果: {response.choices[0].message.content}")
    print("✅ API密钥有效，连接成功!")
    
except Exception as e:
    print(f"❌ API连接失败: {str(e)}")
