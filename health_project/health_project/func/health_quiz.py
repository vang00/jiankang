"""
健康知识小问答功能模块
生成健康知识选择题并校验用户答案
"""

import json
from pprint import pprint
from typing import Annotated, List, Optional

from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from pydantic import BaseModel

from . import LLM


# ===== 数据模型定义 =====

# 单个选项模型
class QuestionOption(BaseModel):
    """选择题的单个选项"""
    label: Annotated[str, "选项标识，如'A'、'B'、'C'、'D'"]
    content: Annotated[str, "选项内容"]


# 单个选择题模型
class ChoiceQuestion(BaseModel):
    """一道完整的选择题"""
    question_id: Annotated[int, "题目 ID，明确标识是题目的 ID"]
    question_text: Annotated[str, "问题文本"]
    options: Annotated[List[QuestionOption], "选项列表"]
    correct_answer: Annotated[str, "正确答案，如'A'、'B'、'C'、'D'"]


# 小测验模型（包含 3 道题）
class Quiz(BaseModel):
    """健康知识小测验"""
    questions: Annotated[List[ChoiceQuestion], "题目列表，包含 3 道题"]


# 全局变量：存储最近一次生成的小测验
latest_quiz: Optional[Quiz] = None


# ===== 核心功能函数 =====

def generate_health_quiz(difficulty: str) -> dict:
    """
    生成健康知识选择题
    
    参数：
    - difficulty: 难度级别（简单/中等/困难）
    
    返回：
    - 解析后的字典（包含 3 道题目）
    """
    global latest_quiz  # 引用全局变量
    
    # 设置 JSON 解析器
    parser = JsonOutputParser(pydantic_object=Quiz)
    
    # 构建提示词模板
    prompt = PromptTemplate(
        template="你的唯一任务是生成 3 道{difficulty}难度的健康知识选择题，严格按照以下格式输出{format_instructions}",
        input_variables=["difficulty"],
        partial_variables={"format_instructions": parser.get_format_instructions()},
    )
    
    content = ""
    try:
        # 构建调用链：提示词 → 大模型 → JSON 解析器
        chain = prompt | LLM | parser
        content = chain.invoke({"difficulty": difficulty})
        
        if isinstance(content, dict):
            latest_quiz = Quiz(**content)
        else:
            latest_quiz = content
        
        return json.loads(latest_quiz.model_dump_json())
        
    except (json.JSONDecodeError, ValueError) as e:
        print(f"生成失败：{str(e)}，原始内容：{content}")
        return {"error": "生成题目失败，请重试"}
    except Exception as e:
        print(f"生成失败：{str(e)}")
        return {"error": f"生成失败：{e}"}


# ===== 用户答案相关模型 =====

class UserAnswer(BaseModel):
    """单个题目的用户答案"""
    question_id: Annotated[int, "题目 ID，对应要回答的问题"]
    user_answer: Annotated[str, "用户选择的答案，如'A'、'B'、'C'、'D'"]


class UserAnswers(BaseModel):
    """用户提交的所有答案"""
    answers: Annotated[List[UserAnswer], "用户提交的所有答案列表"]


def check_user_answers(user_answers: UserAnswers) -> List[dict]:
    """
    验证用户答案是否正确
    
    参数：
    - user_answers: 用户提交的答案对象
    
    返回：
    - 每道题的判分结果列表
    """
    global latest_quiz  # 引用全局变量
    
    # 检查是否已生成测验
    if not latest_quiz:
        raise ValueError("请先生成测验题目")
    
    # 创建题目 ID 到题目对象的映射
    question_map = {q.question_id: q for q in latest_quiz.questions}
    
    results = []
    # 循环校验每道题
    for user_answer in user_answers.answers:
        question = question_map.get(user_answer.question_id)
        if question:
            results.append({
                "id": user_answer.question_id,
                "is_correct": user_answer.user_answer == question.correct_answer,
                "correct_answer": question.correct_answer,
            })
    
    return results


# ===== 测试函数 =====

if __name__ == "__main__":
    # 运行命令：
    # python -m health_project.func.health_quiz
    
    print("=" * 50)
    print("单元测试 - 健康知识小问答")
    print("=" * 50)
    
    print("\n=== 测试生成题目 ===")
    content = generate_health_quiz("简单")
    pprint(content, indent=2)
    
    print("\n=== 测试答案校验 ===")
    # 示例用户答案
    user_answers = UserAnswers(
        answers=[
            UserAnswer(question_id=1, user_answer="A"),
            UserAnswer(question_id=2, user_answer="B"),
            UserAnswer(question_id=3, user_answer="C"),
        ]
    )
    
    # 检查答案
    try:
        results = check_user_answers(user_answers)
        pprint(results, indent=2)
    except ValueError as e:
        print(f"错误：{e}")