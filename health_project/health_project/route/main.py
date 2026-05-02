"""FastAPI 主路由"""
# ⭐ 关键：使用绝对导入（从 health_project 包导入）
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.responses import StreamingResponse, HTMLResponse
from pathlib import Path
from health_project.config import get_model_name, get_upload_folder
from health_project.func.analyze_physical_exam_report import analyze_physical_exam_report
# ⭐ 新增导入：健康计划生成功能
from health_project.func.generate_health_plan import generate_health_plan
from health_project.func.health_quiz import (
    generate_health_quiz,
    check_user_answers,
    UserAnswers,
    UserAnswer
)
# ⭐ 新增导入：健康助手对话功能
from health_project.func.process_health_chat import (
    health_chat_manager,
    chat_sessions
)

# 从当前包导入共享路由器
from . import router, templates

# 导入SSE相关模块
from .util import SSEManager, Task
import asyncio

@router.get("/", response_class=HTMLResponse, tags=["主页面"])
async def index(request: Request):
    """首页路由，返回HTML模板"""
    return templates.TemplateResponse("index.html", {"request": request})

@router.get("/health", tags=["主页面"])
async def health_check():
    """健康检查"""
    return {"status": "healthy"}

@router.get("/config", tags=["主页面"])
async def get_config():
    """获取当前配置信息"""
    return {
        "model_name": get_model_name(),
        "upload_folder": get_upload_folder(),
        "llm_base_url": "已配置"
    }

# ⭐ 原有：体检报告分析接口（POST）
@router.post("/analyze/report", tags=["健康分析"])
async def analyze_report(
    user_input: str = Form(""),
    file: UploadFile = File(None)
):
    """
    分析体检报告（API 接口）
    
    参数：
    - user_input: 用户手动输入的健康数据（表单字段）
    - file: 上传的体检报告文件（PDF/图片，可选）
    
    返回：流式分析结果（text/plain）
    """
    report_path = None
    
    # 如果上传了文件，保存到 uploads 目录
    if file and file.filename:
        # 获取上传文件夹路径
        upload_dir = Path(get_upload_folder())
        upload_dir.mkdir(exist_ok=True)  # 确保目录存在
        
        # 生成安全的文件路径
        report_path = upload_dir / file.filename
        
        # 保存文件
        with open(report_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        print(f"📄 文件已保存：{report_path}")
    
    # 返回流式响应（StreamingResponse 支持异步生成器）
    return StreamingResponse(
        analyze_physical_exam_report(
            user_input=user_input,
            report_path=str(report_path) if report_path else ""
        ),
        media_type="text/plain"
    )

# ⭐ 新增：健康计划生成接口（POST）
@router.post("/generate/plan", tags=["健康计划"])
async def generate_plan(
    age: int = Form(...),
    gender: str = Form(...),
    height: float = Form(...),
    weight: float = Form(...),
    activity_level: str = Form(...),
    chronic_disease: str = Form(""),
    health_goal: str = Form(...),
    allergies: str = Form(""),
    calories: int = Form(None),
    exercise_location: str = Form(""),
    exercise_frequency: str = Form(""),
    fitness_level: str = Form(""),
    plan_type: str = Form(...),
    start_date: str = Form(None)
):
    """
    生成个性化健康计划（API 接口）
    
    参数：
    - age: 年龄（必填）
    - gender: 性别（必填）
    - height: 身高 cm（必填）
    - weight: 体重 kg（必填）
    - activity_level: 活动水平（必填）
    - chronic_disease: 慢性疾病（可选）
    - health_goal: 健康目标（必填）
    - allergies: 过敏食材（可选）
    - calories: 目标卡路里（可选）
    - exercise_location: 运动地点偏好（可选）
    - exercise_frequency: 每周运动频率（可选）
    - fitness_level: 体能水平（可选）
    - plan_type: 计划类型（必填）
    - start_date: 计划开始日期（可选）
    
    返回：流式健康计划（text/plain）
    """
    # 构建用户数据字典
    user_data = {
        "age": age,
        "gender": gender,
        "height": height,
        "weight": weight,
        "activity_level": activity_level,
        "chronic_disease": chronic_disease,
        "health_goal": health_goal,
        "allergies": allergies,
        "calories": calories,
        "exercise_location": exercise_location,
        "exercise_frequency": exercise_frequency,
        "fitness_level": fitness_level,
        "plan_type": plan_type,
        "start_date": start_date,
    }
    
    # 返回流式响应
    return StreamingResponse(
        generate_health_plan(user_data),
        media_type="text/plain"
    )

# ⭐ 新增：生成健康测验题目接口（POST）
@router.post("/quiz/generate", tags=["健康习题"])
async def generate_quiz(difficulty: str = Form("简单")):
    """
    生成健康知识测验题目
    
    参数：
    - difficulty: 难度级别（简单/中等/困难）
    
    返回：3 道选择题（JSON 格式）
    """
    quiz_data = generate_health_quiz(difficulty)
    
    if "error" in quiz_data:
        raise HTTPException(status_code=500, detail=quiz_data["error"])
    
    return quiz_data


# ⭐ 新增：校验用户答案接口（POST）
@router.post("/quiz/check", tags=["健康习题"])
async def check_answers(
    question_id_1: str = Form(...),
    user_answer_1: str = Form(...),
    question_id_2: str = Form(...),
    user_answer_2: str = Form(...),
    question_id_3: str = Form(...),
    user_answer_3: str = Form(...)
):
    """
    校验用户答案
    
    参数：
    - question_id_1/2/3: 题目 ID
    - user_answer_1/2/3: 用户选择的答案
    
    返回：每道题的判分结果
    """
    try:
        # 构建用户答案对象
        user_answers = UserAnswers(
            answers=[
                UserAnswer(question_id=int(question_id_1), user_answer=user_answer_1),
                UserAnswer(question_id=int(question_id_2), user_answer=user_answer_2),
                UserAnswer(question_id=int(question_id_3), user_answer=user_answer_3),
            ]
        )
        
        # 校验答案
        results = check_user_answers(user_answers)
        
        # 计算得分
        correct_count = sum(1 for r in results if r["is_correct"])
        total_count = len(results)
        
        return {
            "results": results,
            "score": f"{correct_count}/{total_count}",
            "percentage": f"{correct_count / total_count * 100:.0f}%"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"校验失败：{str(e)}")
    
# ⭐ 新增：健康助手对话接口（POST）
@router.post("/chat/health", tags=["健康助手"])
async def chat_health(
    session_id: str = Form(...),
    message: str = Form(...)
):
    """
    健康助手对话（API 接口）
    
    参数：
    - session_id: 会话 ID（用于区分不同用户的对话）
    - message: 用户消息
    
    返回：流式对话响应（text/plain）
    """
    # 获取或创建会话
    if session_id not in chat_sessions:
        chat_sessions[session_id] = []
    
    # 添加用户消息到会话历史
    chat_sessions[session_id].append({"role": "user", "content": message})
    
    # 返回流式响应
    return StreamingResponse(
        health_chat_manager.stream_health_chat(chat_sessions[session_id]),
        media_type="text/plain"
    )


# ⭐ 新增：获取会话历史接口（GET）
@router.get("/chat/history/{session_id}", tags=["健康助手"])
async def get_chat_history(session_id: str):
    """
    获取会话历史
    
    参数：
    - session_id: 会话 ID
    
    返回：对话历史列表
    """
    if session_id not in chat_sessions:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    return {"history": chat_sessions[session_id]}


# ⭐ 新增：清除会话接口（DELETE）
@router.delete("/chat/{session_id}", tags=["健康助手"])
async def clear_chat(session_id: str):
    """
    清除会话历史
    
    参数：
    - session_id: 会话 ID
    
    返回：操作结果
    """
    if session_id in chat_sessions:
        del chat_sessions[session_id]
        return {"message": "会话已清除"}
    
    raise HTTPException(status_code=404, detail="会话不存在")


# ==================== SSEManager 相关功能 ====================

# 使用全局SSE管理器实例
from ..global_sse_manager import health_sse_manager

# 定义业务任务类 - 健康助手对话任务
class HealthChatTask(Task):
    """健康助手对话任务"""
    def __init__(self, task_id: str, session_id: str):
        super().__init__(task_id)
        self.session_id = session_id
        self.conversation_history = []

# 定义业务任务类 - 体检报告分析任务
class ReportAnalysisTask(Task):
    """体检报告分析任务"""
    def __init__(self, task_id: str):
        super().__init__(task_id)  # 继承父类的task_id和queue
        self.report_path = ""      # 业务专属：存储报告路径
        self.progress = 0          # 业务专属：记录处理进度

# 定义业务任务类 - 健康计划生成任务
class HealthPlanTask(Task):
    """健康计划生成任务"""
    def __init__(self, task_id: str):
        super().__init__(task_id)  # 继承父类的task_id和queue
        self.user_info = {}        # 业务专属：存储用户信息
        self.progress = 0          # 业务专属：记录生成进度

# 健康助手流式对话接口
@router.post("/chat/stream", tags=["健康助手"])
async def stream_health_chat(request: Request, session_id: str = Form(...)):
    """
    健康助手流式对话接口
    使用SSE实时返回对话内容
    """
    # 创建新的对话任务
    task_id = health_sse_manager.create_task(
        HealthChatTask, 
        session_id=session_id
    )
    
    # 启动后台任务模拟AI回复
    async def simulate_ai_response():
        # 模拟AI生成回复的过程
        responses = [
            "您好，我是健康助手，很高兴为您服务。",
            "请告诉我您的健康状况或需要咨询的问题。",
            "我可以帮您分析体检报告、制定健康计划等。"
        ]
        
        for i, response in enumerate(responses):
            await asyncio.sleep(1)  # 模拟处理时间
            await health_sse_manager.send_event(
                task_id=task_id,
                event="message",
                data=response
            )
        
        # 发送完成信号
        await health_sse_manager.send_event(
            task_id=task_id,
            event="done",
            data="对话结束"
        )
    
    # 启动后台任务
    asyncio.create_task(simulate_ai_response())
    
    # 返回SSE流式响应
    return await health_sse_manager.create_stream_response(
        request=request,
        task_id=task_id,
        task_cls=HealthChatTask,
        done_event="done",
        error_event="error"
    )

# 创建体检报告分析任务的API端点
@router.post("/analyze/stream", tags=["健康分析"])
async def analyze_report_stream(
    request: Request,
    user_input: str = Form(""),
    report_path: str = Form("")
):
    """
    体检报告分析流式API端点
    使用SSE实时返回分析进度和结果
    """
    # 1. 创建ReportAnalysisTask实例（自动生成唯一task_id）
    task_id = health_sse_manager.create_task(ReportAnalysisTask)
    
    # 2. 获取任务实例并赋值业务数据
    task = health_sse_manager.get_task(task_id, ReportAnalysisTask)
    if task:
        task.report_path = report_path
        task.progress = 0
    
    # 3. 启动后台任务模拟报告分析过程
    async def simulate_report_analysis():
        try:
            # 模拟分析步骤
            steps = [
                {"progress": 10, "msg": "正在解析体检报告文件..."},
                {"progress": 30, "msg": "正在提取关键指标..."},
                {"progress": 50, "msg": "正在进行健康评估..."},
                {"progress": 70, "msg": "正在生成健康建议..."},
                {"progress": 90, "msg": "正在整理分析结果..."},
                {"progress": 100, "msg": "分析完成!"}
            ]
            
            for step_data in steps:
                await asyncio.sleep(1)  # 模拟处理时间
                # 4. 推送进度事件
                await health_sse_manager.send_event(
                    task_id,
                    event="progress",
                    data=step_data
                )
            
            # 推送完成事件
            final_result = {
                "result": "体检报告分析完成",
                "summary": "您的报告显示各项指标基本正常，建议继续保持良好生活习惯...",
                "recommendations": ["定期锻炼", "均衡饮食", "充足睡眠"]
            }
            await health_sse_manager.send_event(
                task_id,
                event="done",
                data=final_result
            )
            
        except Exception as e:
            # 推送错误事件
            await health_sse_manager.send_event(
                task_id,
                event="error",
                data={"error": str(e)}
            )
    
    # 启动后台任务
    asyncio.create_task(simulate_report_analysis())
    
    # 5. 建立SSE连接，返回流式响应
    return await health_sse_manager.create_stream_response(
        request=request,
        task_id=task_id,
        task_cls=ReportAnalysisTask,
        done_event="done",
        error_event="error"
    )

# 创建健康计划生成的流式API端点
@router.post("/plan/stream", tags=["健康计划"])
async def generate_health_plan_stream(
    request: Request,
    age: int = Form(...),
    gender: str = Form(...),
    height: float = Form(...),
    weight: float = Form(...)
):
    """
    健康计划生成流式API端点
    使用SSE实时返回计划生成进度和结果
    """
    # 1. 创建HealthPlanTask实例
    task_id = health_sse_manager.create_task(HealthPlanTask)
    
    # 2. 获取任务实例并赋值业务数据
    task = health_sse_manager.get_task(task_id, HealthPlanTask)
    if task:
        task.user_info = {
            "age": age,
            "gender": gender,
            "height": height,
            "weight": weight
        }
        task.progress = 0
    
    # 3. 启动后台任务模拟计划生成过程
    async def simulate_plan_generation():
        try:
            # 模拟生成步骤
            steps = [
                {"progress": 20, "msg": "正在分析您的身体指标..."},
                {"progress": 40, "msg": "正在评估您的健康状况..."},
                {"progress": 60, "msg": "正在制定个性化计划..."},
                {"progress": 80, "msg": "正在优化计划细节..."},
                {"progress": 100, "msg": "健康计划生成完成!"}
            ]
            
            for step_data in steps:
                await asyncio.sleep(1)  # 模拟处理时间
                # 4. 推送进度事件
                await health_sse_manager.send_event(
                    task_id,
                    event="progress",
                    data=step_data
                )
            
            # 推送完成事件
            plan_result = {
                "result": "健康计划生成完成",
                "plan": {
                    "diet": "均衡饮食，每日摄入适量蛋白质、碳水化合物和脂肪",
                    "exercise": "每周至少3次有氧运动，每次30分钟",
                    "rest": "保证每晚7-8小时睡眠"
                },
                "tips": ["多喝水", "减少糖分摄入", "定期体检"]
            }
            await health_sse_manager.send_event(
                task_id,
                event="done",
                data=plan_result
            )
            
        except Exception as e:
            # 推送错误事件
            await health_sse_manager.send_event(
                task_id,
                event="error",
                data={"error": str(e)}
            )
    
    # 启动后台任务
    asyncio.create_task(simulate_plan_generation())
    
    # 5. 建立SSE连接，返回流式响应
    return await health_sse_manager.create_stream_response(
        request=request,
        task_id=task_id,
        task_cls=HealthPlanTask,
        done_event="done",
        error_event="error"
    )

# SSE流式连接端点（供前端直接连接）
@router.get("/stream/{task_id}", tags=["主页面"])
async def stream_sse(request: Request, task_id: str):
    """
    通用SSE流式连接端点
    用于建立与特定任务的SSE连接
    """
    # 这里可以根据需要动态判断任务类型
    # 为了演示，我们尝试三种可能的任务类型
    task = health_sse_manager.get_task(task_id, ReportAnalysisTask)
    if task:
        task_cls = ReportAnalysisTask
    else:
        task = health_sse_manager.get_task(task_id, HealthPlanTask)
        if task:
            task_cls = HealthPlanTask
        else:
            task = health_sse_manager.get_task(task_id, HealthChatTask)
            if task:
                task_cls = HealthChatTask
            else:
                # 如果找不到任务，返回错误
                from fastapi import HTTPException
                raise HTTPException(status_code=404, detail="Task not found")
    
    # 生成SSE响应流，指定任务类型进行校验
    return await health_sse_manager.create_stream_response(
        request=request,
        task_id=task_id,
        task_cls=task_cls
    )