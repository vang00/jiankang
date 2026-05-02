"""
智能健康知识小问答功能的路由模块
技术栈：FastAPI路由、Pydantic数据校验、Python枚举（Enum）、异常处理
"""
from pathlib import Path
from typing import List, Optional
from enum import Enum

from fastapi import Request, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from . import router, templates

# 导入健康习题生成和答案检查函数
from health_project.func.health_quiz_generator import generate_health_quiz, check_user_answers


class DifficultyLevel(str, Enum):
    """难度等级枚举"""
    EASY = "简单"
    MEDIUM = "中等"
    HARD = "困难"


class Question(BaseModel):
    """题目模型"""
    id: int = Field(..., description="题目ID")
    question: str = Field(..., description="题目内容")
    options: List[str] = Field(..., description="选项列表")
    correct_answer: int = Field(..., description="正确答案索引")


class GenerateQuizRequest(BaseModel):
    """生成题目请求模型"""
    difficulty: DifficultyLevel = Field(DifficultyLevel.MEDIUM, description="题目难度")


class QuizResponse(BaseModel):
    """题目响应模型"""
    questions: List[Question] = Field(..., description="题目列表")
    difficulty: DifficultyLevel = Field(..., description="题目难度")
    total_questions: int = Field(..., description="题目总数")


class UserAnswer(BaseModel):
    """用户答案模型"""
    question_id: int = Field(..., description="题目ID")
    selected_answer: int = Field(..., description="用户选择的答案索引")


class CheckAnswersRequest(BaseModel):
    """检查答案请求模型"""
    answers: List[UserAnswer] = Field(..., description="用户答案列表")


class CheckAnswersResponse(BaseModel):
    """检查答案响应模型"""
    score: int = Field(..., description="得分")
    total_questions: int = Field(..., description="题目总数")
    correct_count: int = Field(..., description="正确题数")
    wrong_count: int = Field(..., description="错误题数")
    detailed_results: List[dict] = Field(..., description="详细结果")


@router.get(
    "/health_quiz",
    response_class=HTMLResponse,
    tags=["健康习题"],
    description="健康习题页面",
)
async def health_quiz_page(request: Request):
    """健康习题页面路由
    返回健康习题页面的HTML模板
    """
    return templates.TemplateResponse("health_quiz.html", {"request": request})


@router.post(
    "/generate_quiz",
    response_model=QuizResponse,
    tags=["健康习题"],
    description="生成健康知识题目",
)
async def generate_quiz(
    difficulty: DifficultyLevel = Form(DifficultyLevel.MEDIUM, description="题目难度")
):
    """生成健康知识题目接口
    基于指定难度生成3道健康知识选择题
    """
    try:
        # 调用生成题目函数
        questions = generate_health_quiz(difficulty=difficulty.value, num_questions=3)
        
        # 构建响应
        quiz_response = QuizResponse(
            questions=questions,
            difficulty=difficulty,
            total_questions=len(questions)
        )
        
        return quiz_response
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成题目失败: {str(e)}")


@router.post(
    "/check_answers",
    response_model=CheckAnswersResponse,
    tags=["健康习题"],
    description="检查用户答案",
)
async def check_answers(
    answers: str = Form(..., description="用户答案列表（JSON字符串）")
):
    """检查用户答案接口
    接收用户答案，返回判分结果及解析
    """
    try:
        import json
        # 解析JSON字符串
        answers_data = json.loads(answers)
        
        # 验证答案格式
        if not answers_data or not isinstance(answers_data, list):
            raise ValueError("答案格式错误")
        
        # 调用检查答案函数
        result = check_user_answers(answers_data)
        
        # 构建响应
        check_response = CheckAnswersResponse(
            score=result["score"],
            total_questions=result["total_questions"],
            correct_count=result["correct_count"],
            wrong_count=result["wrong_count"],
            detailed_results=result["detailed_results"]
        )
        
        return check_response
    
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="答案格式错误，不是有效的JSON")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"检查答案失败: {str(e)}")