# d:\health_project\health_project\global_sse_manager.py
"""全局SSE管理器实例，用于确保跨模块和跨请求的一致性"""

import threading
from .route.util import SSEManager

# 全局SSE管理器实例
analyse_sse_manager = SSEManager(default_cleanup_delay=1800)
health_sse_manager = SSEManager(default_cleanup_delay=1800)
plan_sse_manager = SSEManager(default_cleanup_delay=1800)  # 为健康计划功能添加

# 确保在开发模式下使用相同的实例
# 使用模块级变量确保一致性
if 'analyse_sse_manager' not in globals():
    globals()['analyse_sse_manager'] = SSEManager(default_cleanup_delay=1800)
if 'health_sse_manager' not in globals():
    globals()['health_sse_manager'] = SSEManager(default_cleanup_delay=1800)