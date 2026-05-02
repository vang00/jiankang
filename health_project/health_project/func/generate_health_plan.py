"""
健康计划生成功能模块
根据用户提供的详细信息生成个性化健康计划
"""

import asyncio
from enum import Enum
from langchain.schema import HumanMessage
from . import LLM


# 定义枚举类型，限制可选值
class Gender(str, Enum):
    """性别枚举"""
    MALE = "男"
    FEMALE = "女"


class ActivityLevel(str, Enum):
    """活动水平枚举"""
    SEDENTARY = "久坐不动（几乎不运动）"
    LIGHT = "轻度活跃（每周运动1-3天）"
    MODERATE = "中度活跃（每周运动3-5天）"
    ACTIVE = "高度活跃（每周运动6-7天）"
    VERY_ACTIVE = "极度活跃（每天运动多次）"


class FitnessLevel(str, Enum):
    """体能水平枚举"""
    BEGINNER = "初级（很少运动）"
    INTERMEDIATE = "中等（能连续跑步20分钟）"
    ADVANCED = "高级（能连续跑步1小时以上）"


class PlanType(str, Enum):
    """计划类型枚举"""
    WEEKLY = "周计划"
    MONTHLY = "月计划"
    QUARTERLY = "季度计划"


# 健康计划生成核心函数
async def generate_health_plan(user_data: dict):
    """
    根据用户数据生成健康计划的核心函数

    参数:
        user_data: 包含用户信息的字典

    返回:
        异步生成器，逐步返回健康计划内容
    """
    # 1. 构建提示词
    prompt = f"""
请根据用户提供的信息，为用户生成个性化的健康计划。计划应包含以下部分：
1. 饮食计划：根据用户的目标、身体状况和偏好，提供一周的饮食建议（包括每日三餐和加餐）。
2. 运动计划：根据用户的体能水平、运动偏好和目标，设计一周的运动安排（包括运动类型、频率、时长和强度）。
3. 生活习惯建议：包括睡眠、压力管理、戒烟限酒等方面的建议。
4. 进度跟踪：提供如何记录和评估计划执行情况的建议。
5. 本次对话为一次性对话，不需要引导用户继续交流。


用户信息如下：
- 年龄: {user_data.get("age")}
- 性别: {user_data.get("gender")}
- 身高: {user_data.get("height")} 厘米
- 体重: {user_data.get("weight")} 公斤
- 活动水平: {user_data.get("activity_level")}
- 慢性疾病: {user_data.get("chronic_disease")}
- 健康目标: {user_data.get("health_goal")}
- 过敏食材: {user_data.get("allergies")}
- 目标卡路里: {user_data.get("calories") or "未指定"} 卡/天
- 运动地点偏好: {user_data.get("exercise_location")}
- 每周运动频率: {user_data.get("exercise_frequency")}
- 体能水平: {user_data.get("fitness_level")}
- 计划类型: {user_data.get("plan_type")}
- 计划开始日期: {user_data.get("start_date") or "未指定"}

请用清晰、有条理的方式输出健康计划，避免使用过于专业的术语，确保用户容易理解和执行。
    """

    # 2. 调用模型生成计划
    try:
        async for chunk in LLM.astream([HumanMessage(content=prompt)]):
            if chunk.content:
                yield chunk.content
    except Exception as e:
        if "Invalid Authentication" in str(e):
            yield "认证失败：请检查 API_KEY 是否正确"
        yield f"生成健康计划失败：{str(e)}"


async def main():
    """用于测试健康计划生成函数的示例"""
    # 测试用的用户数据
    test_data = {
        "age": 35,
        "gender": "男",
        "height": 178,
        "weight": 82,
        "activity_level": "中度活跃（每周运动3-5天）",
        "chronic_disease": "轻度高血压",
        "health_goal": "减重10公斤，改善血压状况",
        "allergies": "海鲜、芒果",
        "calories": 2000,
        "exercise_location": "健身房为主，偶尔居家",
        "exercise_frequency": "每周5次",
        "fitness_level": "中等（能连续跑步20分钟）",
        "plan_type": "月计划",
        "start_date": "2023-11-01",
    }
    
    # 消费异步生成器，实时打印每个片段
    async for chunk in generate_health_plan(test_data):
        print(chunk, end="", flush=True)
    
    print()


if __name__ == "__main__":
    # 运行命令:
    # python -m health_project.func.generate_health_plan
    print("单元测试-生成健康计划")
    asyncio.run(main())