from pathlib import Path
from fastapi import APIRouter
from fastapi.templating import Jinja2Templates

# 创建路由实例
router = APIRouter()

# 初始化模板引擎
templates = Jinja2Templates(directory=Path(__file__).parent.parent / "templates")

# 导入功能模块，确保所有路由被注册
from . import main, index, analyse, plan, chat, quiz  # noqa: E402

# 定义公共接口
__all__ = ["router", "templates", "index"]