"""
FastAPI Web 应用
提供 REST API 和 WebSocket 实时通信
"""

import asyncio
import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from pydantic import BaseModel

from .task_manager import TaskManager
from .scheduler import ScheduleManager

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("web_panel.app")

# 创建 FastAPI 应用
app = FastAPI(
    title="giffgaff Web 控制面板",
    description="批量自动化脚本的 Web 控制界面",
    version="1.0.0",
)

# 全局实例
task_manager = TaskManager()
schedule_manager = ScheduleManager()

# WebSocket 连接管理
active_connections: list[WebSocket] = []


# ============= Pydantic 模型 =============

class ConfigUpdate(BaseModel):
    """配置更新请求"""
    loop_count: Optional[int] = None
    max_concurrent: Optional[int] = None
    task_timeout: Optional[float] = None
    cooldown_between_tasks: Optional[float] = None
    browser_restart_interval: Optional[int] = None
    stop_on_failure: Optional[bool] = None
    screenshot_on_success: Optional[bool] = None
    screenshot_on_failure: Optional[bool] = None
    retry_max_attempts: Optional[int] = None


class ScheduleUpdate(BaseModel):
    """定时设置更新请求"""
    time: str
    enabled: bool


# ============= WebSocket 管理 =============

async def broadcast_message(message: dict):
    """广播消息到所有 WebSocket 连接"""
    if not active_connections:
        return

    message_str = json.dumps(message, ensure_ascii=False)
    disconnected = []

    for connection in active_connections:
        try:
            await connection.send_text(message_str)
        except Exception:
            disconnected.append(connection)

    # 清理断开的连接
    for conn in disconnected:
        if conn in active_connections:
            active_connections.remove(conn)


def on_task_complete(result):
    """任务完成回调"""
    asyncio.create_task(broadcast_message({
        "type": "task_complete",
        "data": result.to_dict(),
        "stats": task_manager.get_stats(),
    }))


def on_loop_complete(results, stats):
    """循环完成回调"""
    asyncio.create_task(broadcast_message({
        "type": "loop_complete",
        "data": {
            "total_results": len(results),
            "stats": stats.to_dict(),
        },
    }))


def on_log(message: str):
    """日志回调"""
    asyncio.create_task(broadcast_message({
        "type": "log",
        "data": {
            "message": message,
            "timestamp": datetime.now().isoformat(),
        },
    }))


# 设置回调
task_manager.set_callbacks(
    on_task_complete=on_task_complete,
    on_loop_complete=on_loop_complete,
    on_log=on_log,
)
schedule_manager.set_log_callback(on_log)


# 设置定时任务回调
async def scheduled_task():
    """定时任务执行"""
    if task_manager.is_running():
        on_log("[定时] 任务正在运行中，跳过本次定时执行")
        return
    await task_manager.start()


schedule_manager.set_task_callback(scheduled_task)


# ============= 生命周期事件 =============

@app.on_event("startup")
async def startup_event():
    """应用启动时初始化"""
    logger.info("Web 控制面板启动中...")
    schedule_manager.start()
    logger.info("Web 控制面板已启动")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时清理"""
    logger.info("Web 控制面板关闭中...")
    schedule_manager.shutdown()
    if task_manager.is_running():
        await task_manager.stop()
    logger.info("Web 控制面板已关闭")


# ============= 静态文件 =============

# 获取静态文件目录
static_dir = Path(__file__).parent / "static"


@app.get("/", response_class=HTMLResponse)
async def get_index():
    """返回前端页面"""
    index_file = static_dir / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return HTMLResponse("<h1>giffgaff Web Panel</h1><p>Static files not found.</p>")


# 挂载静态文件目录
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


# ============= REST API =============

@app.get("/api/status")
async def get_status():
    """获取运行状态和统计"""
    return {
        "status": "running" if task_manager.is_running() else "idle",
        "stats": task_manager.get_stats(),
        "schedule": schedule_manager.get_schedule(),
    }


@app.get("/api/config")
async def get_config():
    """获取当前配置"""
    return task_manager.get_config()


@app.post("/api/config")
async def update_config(config: ConfigUpdate):
    """更新配置"""
    if task_manager.is_running():
        raise HTTPException(status_code=400, detail="任务运行中，无法更新配置")

    current_config = task_manager.get_config()

    # 合并更新
    update_dict = config.model_dump(exclude_none=True)
    current_config.update(update_dict)

    if task_manager.update_config(current_config):
        return {"success": True, "config": task_manager.get_config()}
    else:
        raise HTTPException(status_code=500, detail="配置更新失败")


@app.post("/api/start")
async def start_task():
    """启动任务"""
    if task_manager.is_running():
        raise HTTPException(status_code=400, detail="任务已在运行中")

    success = await task_manager.start()
    if success:
        return {"success": True, "message": "任务已启动"}
    else:
        raise HTTPException(status_code=500, detail="启动失败")


@app.post("/api/stop")
async def stop_task():
    """停止任务"""
    if not task_manager.is_running():
        raise HTTPException(status_code=400, detail="没有正在运行的任务")

    success = await task_manager.stop()
    if success:
        return {"success": True, "message": "任务已停止"}
    else:
        raise HTTPException(status_code=500, detail="停止失败")


@app.get("/api/results")
async def get_results():
    """获取结果列表"""
    return {
        "results": task_manager.get_results(),
        "count": len(task_manager.get_results()),
    }


@app.get("/api/schedule")
async def get_schedule():
    """获取定时设置"""
    return schedule_manager.get_schedule()


@app.post("/api/schedule")
async def update_schedule(schedule: ScheduleUpdate):
    """更新定时设置"""
    try:
        result = schedule_manager.set_schedule(schedule.time, schedule.enabled)
        return {"success": True, "schedule": result}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============= WebSocket =============

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket 连接端点"""
    await websocket.accept()
    active_connections.append(websocket)
    logger.info(f"WebSocket 连接已建立，当前连接数: {len(active_connections)}")

    # 发送初始状态
    await websocket.send_text(json.dumps({
        "type": "connected",
        "data": {
            "status": "running" if task_manager.is_running() else "idle",
            "stats": task_manager.get_stats(),
            "config": task_manager.get_config(),
            "schedule": schedule_manager.get_schedule(),
        },
    }, ensure_ascii=False))

    try:
        while True:
            # 接收客户端消息（心跳检测）
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        pass
    finally:
        if websocket in active_connections:
            active_connections.remove(websocket)
        logger.info(f"WebSocket 连接已断开，当前连接数: {len(active_connections)}")


# ============= 健康检查 =============

@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}
