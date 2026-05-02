from fastapi import Request
from fastapi.responses import HTMLResponse
from . import router, templates  # 从当前包导入router和templates


# 主页路由：访问路径为"/home"，响应类型为HTMLResponse
@router.get("/home", response_class=HTMLResponse, tags=["主页面"], 
         description="项目主界面,涵盖主要功能的跳转.")
def index(request: Request):
    """
    项目主界面,涵盖主要功能的跳转
    """
    # 通过Jinja2模板返回"index.html"页面，模板上下文包含request对象
    return templates.TemplateResponse(
        "index.html",
        {"request": request}
    )