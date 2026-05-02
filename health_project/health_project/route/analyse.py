"""健康分析路由"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Request
from fastapi.responses import StreamingResponse, HTMLResponse
from pathlib import Path
import asyncio
from ..config import get_model_name, get_upload_folder
from ..func.analyze_physical_exam_report import analyze_physical_exam_report
from .util import SSEManager, Task

# 导入模板引擎和路由器
from . import router, templates

# 使用全局SSE管理器实例
from ..global_sse_manager import analyse_sse_manager

# 为了确保在开发模式下任务状态能跨请求共享，使用全局变量
import threading
global_task_storage = {}
global_lock = threading.Lock()

# 业务任务类 - 体检报告分析任务
class ReportAnalysisTask(Task):
    """体检报告分析任务"""
    def __init__(self, task_id: str):
        super().__init__(task_id)  # 继承父类的task_id和queue
        self.report_path = ""      # 业务专属：存储报告路径
        self.progress = 0          # 业务专属：记录处理进度

# 健康分析页面路由
@router.get("/health_analyse", response_class=HTMLResponse, tags=["健康分析"])
async def health_analyse_page(request: Request):
    """健康分析页面"""
    return templates.TemplateResponse("health_analysis.html", {"request": request})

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
    task_id = analyse_sse_manager.create_task(ReportAnalysisTask)
    
    # 2. 获取任务实例并赋值业务数据
    task = analyse_sse_manager.get_task(task_id, ReportAnalysisTask)
    if task:
        task.report_path = report_path
        task.progress = 0
    
    # 3. 启动后台任务执行报告分析
    async def run_report_analysis():
        try:
            # 如果上传了文件，保存到 uploads 目录
            saved_file_path = None
            if 'multipart/form-data' in request.headers.get('content-type', ''):
                # 实际处理上传的文件
                form = await request.form()
                file = form.get('file')
                if file and file.filename:
                    upload_dir = Path(get_upload_folder())
                    upload_dir.mkdir(exist_ok=True)  # 确保目录存在
                    
                    # 生成安全的文件路径
                    saved_file_path = upload_dir / file.filename
                    
                    # 保存文件
                    with open(saved_file_path, "wb") as f:
                        content = await file.read()
                        f.write(content)
                    
                    print(f"📄 文件已保存：{saved_file_path}")

            # 发送初始进度
            await analyse_sse_manager.send_event(
                task_id,
                event="progress",
                data={"progress": 5, "msg": "开始分析您的健康数据..."}
            )
            
            # 调用实际分析函数
            async for chunk in analyze_physical_exam_report(
                user_input=user_input,
                report_path=str(saved_file_path) if saved_file_path else ""
            ):
                await analyse_sse_manager.send_event(
                    task_id,
                    event="message",
                    data=chunk
                )
            
            # 推送完成事件
            final_result = {
                "result": "体检报告分析完成",
                "summary": "分析已成功完成",
                "recommendations": ["定期锻炼", "均衡饮食", "充足睡眠"]
            }
            await analyse_sse_manager.send_event(
                task_id,
                event="done",
                data=final_result
            )
            
        except Exception as e:
            # 推送错误事件
            print(f"分析过程中发生错误: {str(e)}")
            await analyse_sse_manager.send_event(
                task_id,
                event="error",
                data={"error": str(e)}
            )
        finally:
            # 确保清理任务资源
            await asyncio.sleep(30)  # 等待一段时间后再清理，以便客户端接收完所有消息
            if task_id in analyse_sse_manager.active_tasks:
                del analyse_sse_manager.active_tasks[task_id]

    # 启动后台任务
    asyncio.create_task(run_report_analysis())
    
    # 5. 建立SSE连接，返回流式响应
    return await analyse_sse_manager.create_stream_response(
        request=request,
        task_id=task_id,
        task_cls=ReportAnalysisTask,
        done_event="done",
        error_event="error"
    )

# 传统方式的分析接口（兼容旧版）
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

# SSE流式连接端点（供前端直接连接）
@router.get("/stream/{task_id}", tags=["健康分析"])
async def stream_sse(request: Request, task_id: str):
    """
    通用SSE流式连接端点
    用于建立与特定任务的SSE连接
    """
    # 直接调用create_stream_response，它内部会处理任务等待逻辑
    return await analyse_sse_manager.create_stream_response(
        request=request,
        task_id=task_id,
        task_cls=ReportAnalysisTask
    )

# 添加一个简单的提交分析路由，用于处理旧版表单提交
@router.post("/analyze/submit", tags=["健康分析"])
async def submit_analysis(
    request: Request,
    user_input: str = Form(""),
    file: UploadFile = File(None)
):
    """
    提交分析请求（用于处理旧版表单提交）
    """
    try:
        # 如果上传了文件，保存到 uploads 目录
        report_path = None
        if file and file.filename:
            upload_dir = Path(get_upload_folder())
            upload_dir.mkdir(exist_ok=True)  # 确保目录存在
            
            # 生成安全的文件路径
            report_path = upload_dir / file.filename
            
            # 保存文件
            with open(report_path, "wb") as f:
                content = await file.read()
                f.write(content)
            
            print(f"📄 文件已保存：{report_path}")
        
        # 创建分析任务
        task_id = analyse_sse_manager.create_task(ReportAnalysisTask)
        
        # 获取任务实例并赋值业务数据
        task = analyse_sse_manager.get_task(task_id, ReportAnalysisTask)
        if task:
            task.report_path = str(report_path) if report_path else ""
            task.progress = 0
        
        # 启动后台分析任务
        async def run_analysis():
            try:
                # 发送开始分析的状态
                await analyse_sse_manager.send_event(
                    task_id,
                    event="analyse_message",
                    data="🔍 正在开始分析您的健康数据..."
                )
                
                # 执行分析
                async for chunk in analyze_physical_exam_report(
                    user_input=user_input,
                    report_path=str(report_path) if report_path else ""
                ):
                    await analyse_sse_manager.send_event(
                        task_id,
                        event="analysis_chunk",
                        data=chunk
                    )
                
                # 发送完成事件
                final_result = {
                    "status": "success", 
                    "message": "分析完成"
                }
                await analyse_sse_manager.send_event(
                    task_id,
                    event="completed",
                    data=final_result
                )
            except Exception as e:
                print(f"Error in run_analysis: {str(e)}")
                await analyse_sse_manager.send_event(
                    task_id,
                    event="error",
                    data={"error": str(e)}
                )
            finally:
                # 稍后清理任务
                await asyncio.sleep(30)  # 等待客户端接收消息
                if task_id in analyse_sse_manager.active_tasks:
                    del analyse_sse_manager.active_tasks[task_id]
        
        # 先启动后台任务
        asyncio.create_task(run_analysis())
        
        # 短暂等待确保任务已开始
        await asyncio.sleep(0.1)
        
        # 返回任务ID，前端可以用它来监听SSE
        return {"task_id": task_id, "status": "started"}
    except Exception as e:
        print(f"Error in submit_analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# 将路由器导出
__all__ = ["router"]