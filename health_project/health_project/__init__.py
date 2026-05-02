from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware

# 创建FastAPI实例
app = FastAPI(
    title="AI健康项目",
    description="""
    AI健康项目提供以下功能：
    1. 健康分析 - 分析体检报告并提供解读
    2. 健康计划 - 根据个人情况生成定制化健康计划
    3. 健康助手 - 提供智能健康咨询服务
    4. 健康习题 - 通过健康知识问答提升健康意识
    """,
    version="1.0.0"
)

# 配置CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "*"  # 在生产环境中应该限制具体的域名
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件目录
static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# 从route模块导入router并注册到app
from health_project.route import router
app.include_router(router)
"""Health Project - FastAPI + LLM 集成项目"""
__version__ = "0.1.0"