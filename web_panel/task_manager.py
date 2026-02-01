"""
任务管理器模块
封装 BrowserLoopController，提供 Web 接口使用的异步任务管理
"""

import asyncio
import logging
import os
from datetime import datetime
from typing import Optional, Callable, Any
from dataclasses import dataclass, field

from browser_loop.controller import BrowserLoopController
from browser_loop.config import LoopConfig, RetryConfig
from browser_loop.models import TaskResult, LoopStats

logger = logging.getLogger("web_panel.task_manager")


@dataclass
class TaskManagerConfig:
    """任务管理器配置"""
    loop_count: int = 5
    max_concurrent: int = 3
    task_timeout: float = 120.0
    cooldown_between_tasks: float = 2.0
    browser_restart_interval: int = 15
    stop_on_failure: bool = False
    screenshot_on_success: bool = False
    screenshot_on_failure: bool = False
    retry_max_attempts: int = 3
    retry_initial_delay: float = 2.0
    retry_max_delay: float = 30.0

    def to_loop_config(self) -> LoopConfig:
        """转换为 LoopConfig"""
        return LoopConfig(
            loop_count=self.loop_count,
            max_concurrent=self.max_concurrent,
            task_timeout=self.task_timeout,
            cooldown_between_tasks=self.cooldown_between_tasks,
            browser_restart_interval=self.browser_restart_interval,
            stop_on_failure=self.stop_on_failure,
            screenshot_on_success=self.screenshot_on_success,
            screenshot_on_failure=self.screenshot_on_failure,
            retry=RetryConfig(
                max_attempts=self.retry_max_attempts,
                initial_delay=self.retry_initial_delay,
                max_delay=self.retry_max_delay,
            ),
        )

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "loop_count": self.loop_count,
            "max_concurrent": self.max_concurrent,
            "task_timeout": self.task_timeout,
            "cooldown_between_tasks": self.cooldown_between_tasks,
            "browser_restart_interval": self.browser_restart_interval,
            "stop_on_failure": self.stop_on_failure,
            "screenshot_on_success": self.screenshot_on_success,
            "screenshot_on_failure": self.screenshot_on_failure,
            "retry_max_attempts": self.retry_max_attempts,
            "retry_initial_delay": self.retry_initial_delay,
            "retry_max_delay": self.retry_max_delay,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "TaskManagerConfig":
        """从字典创建配置"""
        return cls(
            loop_count=data.get("loop_count", 5),
            max_concurrent=data.get("max_concurrent", 3),
            task_timeout=data.get("task_timeout", 120.0),
            cooldown_between_tasks=data.get("cooldown_between_tasks", 2.0),
            browser_restart_interval=data.get("browser_restart_interval", 15),
            stop_on_failure=data.get("stop_on_failure", False),
            screenshot_on_success=data.get("screenshot_on_success", False),
            screenshot_on_failure=data.get("screenshot_on_failure", False),
            retry_max_attempts=data.get("retry_max_attempts", 3),
            retry_initial_delay=data.get("retry_initial_delay", 2.0),
            retry_max_delay=data.get("retry_max_delay", 30.0),
        )


class TaskManager:
    """
    任务管理器

    封装 BrowserLoopController，提供:
    - 线程安全的状态查询
    - 配置更新
    - 启动/停止控制
    - 任务完成回调
    """

    def __init__(self):
        self.config = TaskManagerConfig()
        self._controller: Optional[BrowserLoopController] = None
        self._task: Optional[asyncio.Task] = None
        self._results: list[TaskResult] = []
        self._stats = LoopStats()
        self._running = False
        self._lock = asyncio.Lock()

        # 回调函数
        self._on_task_complete: Optional[Callable[[TaskResult], None]] = None
        self._on_loop_complete: Optional[Callable[[list[TaskResult], LoopStats], None]] = None
        self._on_log: Optional[Callable[[str], None]] = None

    def set_callbacks(
        self,
        on_task_complete: Optional[Callable[[TaskResult], None]] = None,
        on_loop_complete: Optional[Callable[[list[TaskResult], LoopStats], None]] = None,
        on_log: Optional[Callable[[str], None]] = None,
    ):
        """设置回调函数"""
        self._on_task_complete = on_task_complete
        self._on_loop_complete = on_loop_complete
        self._on_log = on_log

    def _log(self, message: str):
        """记录日志并调用回调"""
        logger.info(message)
        if self._on_log:
            try:
                self._on_log(message)
            except Exception as e:
                logger.warning(f"日志回调出错: {e}")

    def _handle_task_complete(self, result: TaskResult):
        """处理任务完成"""
        self._results.append(result)
        self._stats.update(result)

        status = "成功" if result.success else "失败"
        self._log(
            f"任务 #{result.task_id} {status} | "
            f"{result.user_info.get('first_name', '')} {result.user_info.get('last_name', '')} | "
            f"{result.duration:.1f}s"
        )

        if self._on_task_complete:
            try:
                self._on_task_complete(result)
            except Exception as e:
                logger.warning(f"任务完成回调出错: {e}")

    async def start(self) -> bool:
        """
        启动任务循环

        Returns:
            bool: 是否成功启动
        """
        async with self._lock:
            if self._running:
                self._log("任务已在运行中")
                return False

            self._running = True
            self._results = []
            self._stats = LoopStats()
            self._stats.start_time = datetime.now()
            self._stats.total_tasks = self.config.loop_count

        self._log(f"启动任务: 循环 {self.config.loop_count} 次, 并发 {self.config.max_concurrent}")

        # 创建控制器
        loop_config = self.config.to_loop_config()
        self._controller = BrowserLoopController(
            config=loop_config,
            on_task_complete=self._handle_task_complete,
        )

        # 在后台运行
        self._task = asyncio.create_task(self._run_loop())
        return True

    async def _run_loop(self):
        """运行任务循环"""
        try:
            await self._controller.run()
        except Exception as e:
            self._log(f"任务执行出错: {e}")
            logger.exception("任务执行异常")
        finally:
            async with self._lock:
                self._running = False
                self._stats.end_time = datetime.now()

            self._log(
                f"任务完成: 成功 {self._stats.success_count}/{self._stats.completed_tasks}, "
                f"成功率 {self._stats.success_rate:.1f}%"
            )

            # 保存结果
            if self._controller and self.config.loop_count:
                try:
                    filename = self._controller.save_results()
                    self._log(f"结果已保存: {filename}")
                except Exception as e:
                    logger.warning(f"保存结果失败: {e}")

            # 调用完成回调
            if self._on_loop_complete:
                try:
                    self._on_loop_complete(self._results, self._stats)
                except Exception as e:
                    logger.warning(f"循环完成回调出错: {e}")

    async def stop(self) -> bool:
        """
        停止任务循环

        Returns:
            bool: 是否成功停止
        """
        if not self._running:
            return False

        self._log("正在停止任务...")

        if self._controller:
            self._controller.stop()

        # 等待任务结束
        if self._task:
            try:
                await asyncio.wait_for(self._task, timeout=30.0)
            except asyncio.TimeoutError:
                self._log("等待任务停止超时，强制取消")
                self._task.cancel()

        return True

    def is_running(self) -> bool:
        """检查是否正在运行"""
        return self._running

    def get_stats(self) -> dict:
        """获取当前统计信息"""
        stats_dict = self._stats.to_dict()
        stats_dict["is_running"] = self._running
        if self._stats.start_time:
            stats_dict["start_time"] = self._stats.start_time.isoformat()
        if self._stats.end_time:
            stats_dict["end_time"] = self._stats.end_time.isoformat()
        return stats_dict

    def get_results(self) -> list[dict]:
        """获取所有结果"""
        return [r.to_dict() for r in self._results]

    def get_config(self) -> dict:
        """获取当前配置"""
        return self.config.to_dict()

    def update_config(self, new_config: dict) -> bool:
        """
        更新配置

        Args:
            new_config: 新配置字典

        Returns:
            bool: 是否成功更新
        """
        if self._running:
            logger.warning("任务运行中，无法更新配置")
            return False

        self.config = TaskManagerConfig.from_dict(new_config)
        self._log(f"配置已更新: {new_config}")
        return True
