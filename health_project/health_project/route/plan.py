"""
智能健康计划功能的路由模块
技术栈：FastAPI路由、Pydantic数据校验、SSE（基于SSEManager）、异步任务处理
"""
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any

from fastapi import Request, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, validator

from . import router, templates
from .util import SSEManager, Task

# 导入健康计划生成函数
from health_project.func.generate_health_plan import generate_health_plan

# 使用全局SSE管理器实例
from ..global_sse_manager import plan_sse_manager

# 如果需要专门的计划管理器，可以创建新的全局实例
# 但在开发环境中，共享实例有助于状态一致性


class HealthPlanRequest(BaseModel):
    """健康计划请求模型"""
    age: int = Field(..., ge=0, le=150, description="年龄（0-150岁）")
    gender: str = Field(..., description="性别")
    height: float = Field(..., ge=50, le=250, description="身高（50-250cm）")
    weight: float = Field(..., ge=10, le=500, description="体重（10-500kg）")
    activity_level: str = Field(..., description="活动水平")
    chronic_disease: Optional[str] = Field(None, description="慢性疾病")
    health_goal: str = Field(..., description="健康目标")
    allergies: Optional[str] = Field(None, description="过敏史")
    calories: Optional[int] = Field(None, ge=1000, le=5000, description="目标卡路里")
    exercise_location: Optional[str] = Field(None, description="运动地点偏好")
    exercise_frequency: Optional[str] = Field(None, description="每周运动频率")
    fitness_level: Optional[str] = Field(None, description="体能水平")
    plan_type: str = Field(..., description="计划类型")
    start_date: Optional[str] = Field(None, description="计划开始日期")

    @validator('gender')
    def validate_gender(cls, v):
        """验证性别"""
        if v not in ['男', '女', '其他']:
            raise ValueError('性别必须是 男、女 或 其他')
        return v


class PlanTask(Task):
    """健康计划任务类
    扩展Task基类，用于类型区分和存储计划相关信息
    """
    def __init__(self, task_id: str):
        super().__init__(task_id)
        self.user_data: Dict[str, Any] = {}
        """用户数据"""


@router.get(
    "/health_plan",
    response_class=HTMLResponse,
    tags=["健康计划"],
    description="健康计划页面",
)
async def health_plan_page(request: Request):
    """健康计划页面路由
    返回健康计划生成页面的HTML模板
    """
    return templates.TemplateResponse("health_plan.html", {"request": request})


@router.post(
    "/plan/submit",
    tags=["健康计划"],
    description="提交健康计划请求",
)
async def submit_plan_request(
    age: int = Form(..., description="年龄"),
    gender: str = Form(..., description="性别"),
    height: float = Form(..., description="身高"),
    weight: float = Form(..., description="体重"),
    activity_level: str = Form(..., description="活动水平"),
    chronic_disease: Optional[str] = Form(None, description="慢性疾病"),
    health_goal: str = Form(..., description="健康目标"),
    allergies: Optional[str] = Form(None, description="过敏史"),
    calories: Optional[str] = Form(None, description="目标卡路里"),
    exercise_location: Optional[str] = Form(None, description="运动地点偏好"),
    exercise_frequency: Optional[str] = Form(None, description="每周运动频率"),
    fitness_level: Optional[str] = Form(None, description="体能水平"),
    plan_type: str = Form(..., description="计划类型"),
    start_date: Optional[str] = Form(None, description="计划开始日期")
):
    """计划请求提交接口
    接收并校验用户数据，创建任务并启动后台异步生成计划
    """
    try:
        # 处理可选的整数字段，处理中文"无"值
        if calories and calories.strip() and calories != "无":
            try:
                calories_int = int(calories)
            except ValueError:
                calories_int = None
        else:
            calories_int = None
        
        # 处理其他可选字段，确保空字符串和中文"无"转换为None
        def process_field(field):
            if field and field.strip() and field != "无":
                return field
            return None
        
        chronic_disease = process_field(chronic_disease)
        allergies = process_field(allergies)
        exercise_location = process_field(exercise_location)
        exercise_frequency = process_field(exercise_frequency)
        fitness_level = process_field(fitness_level)
        start_date = process_field(start_date)
        activity_level = process_field(activity_level)
        
        # 验证数据
        request_data = HealthPlanRequest(
            age=age,
            gender=gender,
            height=height,
            weight=weight,
            activity_level=activity_level or "sedentary",  # 提供默认值
            chronic_disease=chronic_disease,
            health_goal=health_goal,
            allergies=allergies,
            calories=calories_int,
            exercise_location=exercise_location,
            exercise_frequency=exercise_frequency,
            fitness_level=fitness_level,
            plan_type=plan_type,
            start_date=start_date
        )

        # 创建任务
        task_id = plan_sse_manager.create_task(PlanTask)
        task = plan_sse_manager.get_task(task_id, PlanTask)
        
        if task:
            # 存储用户数据
            task.user_data = request_data.dict()

            # 启动后台任务生成健康计划
            asyncio.create_task(process_plan_generation(task_id))

            # 安排任务清理
            asyncio.create_task(plan_sse_manager.cleanup_task(task_id))

        return {
            "task_id": task_id,
            "message": "健康计划生成任务已创建，请通过SSE获取结果"
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"提交失败: {str(e)}")


@router.get(
    "/plan/stream/{task_id}",
    tags=["健康计划"],
    description="通过SSE获取实时健康计划生成结果",
)
async def stream_plan_results(request: Request, task_id: str):
    """SSE流式响应接口
    实时返回健康计划生成进度和结果
    """
    # 验证任务是否存在
    task = plan_sse_manager.get_task(task_id, PlanTask)
    if not task:
        raise HTTPException(
            status_code=404,
            detail="任务不存在或已过期"
        )

    # 创建SSE流式响应
    return await plan_sse_manager.create_stream_response(
        request=request,
        task_id=task_id,
        task_cls=PlanTask,
        done_event="done",
        error_event="error",
        timeout=60.0
    )


async def process_plan_generation(task_id: str):
    """后台计划生成逻辑
    调用generate_health_plan函数，通过SSE推送结果
    """
    try:
        # 获取任务
        task = plan_sse_manager.get_task(task_id, PlanTask)
        if not task:
            raise ValueError(f"任务 {task_id} 不存在")

        # 发送开始生成的消息
        await plan_sse_manager.send_event(
            task_id,
            "status",
            {"status": "processing", "message": "开始生成健康计划..."}
        )

        # 调用健康计划生成函数
        try:
            # 直接使用async for调用异步生成器
            async for chunk in generate_health_plan(task.user_data):
                # 发送计划内容的每个部分
                await plan_sse_manager.send_event(
                    task_id,
                    "plan_message",
                    {"chunk": chunk}
                )
        except Exception as e:
            # 发送错误消息
            await plan_sse_manager.send_event(
                task_id,
                "error",
                {"status": "error", "message": f"生成健康计划时出错: {str(e)}"}
            )
            return

        # 发送完成消息
        await plan_sse_manager.send_event(
            task_id,
            "done",
            {"status": "completed", "message": "健康计划生成完成"}
        )

    except Exception as e:
        # 发送错误消息
        await plan_sse_manager.send_event(
            task_id,
            "error",
            {"status": "error", "message": str(e)}
        )
        # 添加直接生成健康计划的端点
@router.post(
    "/plan/generate",
    tags=["健康计划"],
    description="直接生成健康计划（流式返回）",
)
async def direct_generate_plan(
    age: int = Form(..., description="年龄"),
    gender: str = Form(..., description="性别"),
    height: float = Form(..., description="身高"),
    weight: float = Form(..., description="体重"),
    activity_level: str = Form(..., description="活动水平"),
    chronic_disease: Optional[str] = Form(None, description="慢性疾病"),
    health_goal: str = Form(..., description="健康目标"),
    allergies: Optional[str] = Form(None, description="过敏史"),
    calories: Optional[str] = Form(None, description="目标卡路里"),
    exercise_location: Optional[str] = Form(None, description="运动地点偏好"),
    exercise_frequency: Optional[str] = Form(None, description="每周运动频率"),
    fitness_level: Optional[str] = Form(None, description="体能水平"),
    plan_type: str = Form(..., description="计划类型"),
    start_date: Optional[str] = Form(None, description="计划开始日期")
):
    """直接生成健康计划
    接收用户数据并直接流式返回健康计划结果
    """
    try:
        # 处理可选的整数字段，处理中文"无"值
        if calories and calories.strip() and calories != "无":
            try:
                calories_int = int(calories)
            except ValueError:
                calories_int = None
        else:
            calories_int = None
        
        # 处理其他可选字段，确保空字符串和中文"无"转换为None
        def process_field(field):
            if field and field.strip() and field != "无":
                return field
            return None
        
        chronic_disease = process_field(chronic_disease)
        allergies = process_field(allergies)
        exercise_location = process_field(exercise_location)
        exercise_frequency = process_field(exercise_frequency)
        fitness_level = process_field(fitness_level)
        start_date = process_field(start_date)
        activity_level = process_field(activity_level)
        
        # 验证数据
        request_data = HealthPlanRequest(
            age=age,
            gender=gender,
            height=height,
            weight=weight,
            activity_level=activity_level or "sedentary",  # 提供默认值
            chronic_disease=chronic_disease,
            health_goal=health_goal,
            allergies=allergies,
            calories=calories_int,
            exercise_location=exercise_location,
            exercise_frequency=exercise_frequency,
            fitness_level=fitness_level,
            plan_type=plan_type,
            start_date=start_date
        )
        
        # 返回流式响应
        from fastapi.responses import StreamingResponse
        from health_project.func.generate_health_plan import generate_health_plan
        return StreamingResponse(
            generate_health_plan(request_data.dict()),
            media_type="text/plain"
        )
    except Exception as e:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=str(e))