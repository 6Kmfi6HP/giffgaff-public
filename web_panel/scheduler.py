"""
定时调度器模块
使用 APScheduler 实现定时任务功能
"""

import asyncio
import json
import logging
import os
from datetime import datetime
from typing import Optional, Callable, Any

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

logger = logging.getLogger("web_panel.scheduler")

# 定时配置文件路径
SCHEDULE_CONFIG_FILE = os.environ.get("SCHEDULE_CONFIG_FILE", "schedule_config.json")


class ScheduleManager:
    """
    定时任务调度管理器

    功能:
    - 设置每日执行时间
    - 启用/禁用定时任务
    - 配置持久化
    - 自动恢复定时设置
    """

    def __init__(self, config_file: str = SCHEDULE_CONFIG_FILE):
        self.config_file = config_file
        self.scheduler = AsyncIOScheduler()
        self._enabled = False
        self._time = "08:30"  # 默认执行时间
        self._job_id = "daily_task"
        self._task_callback: Optional[Callable[[], Any]] = None
        self._on_log: Optional[Callable[[str], None]] = None

        # 加载保存的配置
        self._load_config()

    def _log(self, message: str):
        """记录日志"""
        logger.info(message)
        if self._on_log:
            try:
                self._on_log(message)
            except Exception:
                pass

    def _load_config(self):
        """从文件加载配置"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    config = json.load(f)
                    self._enabled = config.get("enabled", False)
                    self._time = config.get("time", "08:30")
                    logger.info(f"已加载定时配置: {self._time}, 启用={self._enabled}")
            except Exception as e:
                logger.warning(f"加载定时配置失败: {e}")

    def _save_config(self):
        """保存配置到文件"""
        config = {
            "enabled": self._enabled,
            "time": self._time,
            "last_updated": datetime.now().isoformat(),
        }
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            logger.info(f"定时配置已保存: {config}")
        except Exception as e:
            logger.error(f"保存定时配置失败: {e}")

    def set_task_callback(self, callback: Callable[[], Any]):
        """设置任务执行回调"""
        self._task_callback = callback

    def set_log_callback(self, callback: Callable[[str], None]):
        """设置日志回调"""
        self._on_log = callback

    async def _execute_task(self):
        """执行定时任务"""
        self._log(f"[定时] 开始执行定时任务 ({self._time})")

        if self._task_callback:
            try:
                result = self._task_callback()
                if asyncio.iscoroutine(result):
                    await result
                self._log("[定时] 定时任务执行完成")
            except Exception as e:
                self._log(f"[定时] 定时任务执行失败: {e}")
                logger.exception("定时任务执行异常")
        else:
            self._log("[定时] 未设置任务回调，跳过执行")

    def _update_job(self):
        """更新调度任务"""
        # 移除现有任务
        try:
            self.scheduler.remove_job(self._job_id)
        except Exception:
            pass

        if self._enabled and self._time:
            # 解析时间
            try:
                hour, minute = map(int, self._time.split(":"))
                trigger = CronTrigger(hour=hour, minute=minute)
                self.scheduler.add_job(
                    self._execute_task,
                    trigger=trigger,
                    id=self._job_id,
                    name="每日定时任务",
                    replace_existing=True,
                )
                logger.info(f"定时任务已设置: 每天 {self._time}")
            except Exception as e:
                logger.error(f"设置定时任务失败: {e}")

    def start(self):
        """启动调度器"""
        if not self.scheduler.running:
            self.scheduler.start()
            self._update_job()
            logger.info("定时调度器已启动")

    def shutdown(self):
        """关闭调度器"""
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            logger.info("定时调度器已关闭")

    def set_schedule(self, time: str, enabled: bool) -> dict:
        """
        设置定时任务

        Args:
            time: 执行时间，格式 "HH:MM"
            enabled: 是否启用

        Returns:
            dict: 更新后的配置
        """
        # 验证时间格式
        try:
            hour, minute = map(int, time.split(":"))
            if not (0 <= hour <= 23 and 0 <= minute <= 59):
                raise ValueError("时间范围无效")
        except Exception as e:
            raise ValueError(f"无效的时间格式: {time}") from e

        self._time = time
        self._enabled = enabled
        self._save_config()
        self._update_job()

        self._log(f"[定时] 定时设置已更新: {time}, 启用={enabled}")
        return self.get_schedule()

    def get_schedule(self) -> dict:
        """获取当前定时设置"""
        next_run = None
        job = self.scheduler.get_job(self._job_id)
        if job and job.next_run_time:
            next_run = job.next_run_time.isoformat()

        return {
            "time": self._time,
            "enabled": self._enabled,
            "next_run": next_run,
            "scheduler_running": self.scheduler.running,
        }

    def enable(self) -> dict:
        """启用定时任务"""
        return self.set_schedule(self._time, True)

    def disable(self) -> dict:
        """禁用定时任务"""
        return self.set_schedule(self._time, False)
