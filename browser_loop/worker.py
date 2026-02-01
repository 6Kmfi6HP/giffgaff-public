"""
浏览器工作器模块
负责执行单个自动化任务
"""

import asyncio
import logging
from datetime import datetime
from typing import Optional, Any

from .config import LoopConfig
from .models import TaskResult
from .retry import RetryHandler
from .exceptions import (
    BrowserCrashedError,
    TaskTimeoutError,
    is_retryable,
)
from .browser_pool import BrowserPool, BrowserPoolConfig

logger = logging.getLogger("browser_loop.worker")


class BrowserWorker:
    """
    浏览器工作器
    
    负责执行单个自动化任务，包括:
    - 生成随机用户信息
    - 启动浏览器执行任务
    - 处理错误和重试
    - 记录执行结果
    """
    
    def __init__(
        self,
        task_id: int,
        config: LoopConfig,
        user_info: Optional[dict] = None,
        browser_pool: Optional[BrowserPool] = None,
    ):
        """
        初始化工作器

        Args:
            task_id: 任务编号
            config: 循环配置
            user_info: 用户信息 (如果为 None，将自动生成)
            browser_pool: 浏览器池 (如果提供，将使用池模式)
        """
        self.task_id = task_id
        self.config = config
        self.user_info = user_info or self._generate_user_info()
        self.attempt_count = 0
        self.retry_handler = RetryHandler(config.retry)
        self.browser_pool = browser_pool

        # 池模式下的实例、上下文和页面
        self._instance: Any = None
        self._context: Any = None
        self._page: Any = None
    
    def _generate_user_info(self) -> dict:
        """
        生成新的随机用户信息
        
        合并基础配置中的地址信息和随机生成的用户信息
        每次生成都会产生新的地址变体，确保唯一性
        """
        # 导入配置和生成器
        from config import USER_INFO as BASE_USER_INFO, EMAIL_DOMAINS, _BASE_ADDRESS_1, _BASE_ADDRESS_2
        from name_generator import NameGenerator, randomize_address_visible
        
        # 生成随机用户
        generator = NameGenerator(email_domains=EMAIL_DOMAINS)
        random_user = generator.generate_user_info()
        
        # 合并: 保留基础配置的地址信息，替换用户信息
        # 每次都重新生成地址变体
        user_info = BASE_USER_INFO.copy()
        user_info.update({
            'first_name': random_user['first_name'],
            'last_name': random_user['last_name'],
            'email': random_user['email'],
            'address_line_1': randomize_address_visible(_BASE_ADDRESS_1),
            'address_line_2': randomize_address_visible(_BASE_ADDRESS_2),
        })
        
        return user_info
    
    async def execute(self) -> TaskResult:
        """
        执行任务
        
        Returns:
            TaskResult: 任务执行结果
        """
        start_time = datetime.now()
        error_msg: Optional[str] = None
        success = False
        screenshot_path: Optional[str] = None
        
        # 打印任务开始信息
        user_name = f"{self.user_info['first_name']} {self.user_info['last_name']}"
        logger.info(f"[Task #{self.task_id}] Starting | User: {user_name}")
        print(f"  [>] Task #{self.task_id} started | {user_name} | {self.user_info['email']}")
        
        try:
            # 使用超时控制执行任务
            async with asyncio.timeout(self.config.task_timeout):
                success, self.attempt_count = await self.retry_handler.execute_with_retry(
                    self._execute_automation,
                    on_retry=self._on_retry,
                )
                
                # 成功截图
                if success and self.config.screenshot_on_success:
                    screenshot_path = f"success_{self.task_id}_{self.user_info['first_name']}.png"
                    
        except asyncio.TimeoutError:
            error_msg = f"Task timeout ({self.config.task_timeout}s)"
            logger.error(f"[Task #{self.task_id}] {error_msg}")
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"[Task #{self.task_id}] Failed: {error_msg}")
            
            # 失败截图路径
            if self.config.screenshot_on_failure:
                screenshot_path = f"error_{self.task_id}_{self.user_info['first_name']}.png"
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        # 打印任务结果
        status = "[OK]" if success else "[FAIL]"
        print(f"  {status} Task #{self.task_id} | Time: {duration:.1f}s | Attempts: {self.attempt_count}")
        
        return TaskResult(
            task_id=self.task_id,
            success=success,
            user_info=self.user_info,
            start_time=start_time,
            end_time=end_time,
            duration=duration,
            attempt_count=max(1, self.attempt_count),
            error=error_msg,
            screenshot_path=screenshot_path,
        )
    
    async def _execute_automation(self) -> bool:
        """
        实际执行自动化逻辑

        这个方法会被 RetryHandler 包装，失败时自动重试

        Returns:
            bool: 是否成功
        """
        self.attempt_count += 1

        # 导入自动化类
        from giffgaff_automation import GiffgaffAutomation

        # 根据是否有浏览器池决定模式
        if self.browser_pool:
            # 池模式：从池中获取独立的浏览器实例
            self._instance, self._context, self._page = await self.browser_pool.acquire()
            automation = GiffgaffAutomation(
                context=self._context,
                page=self._page
            )
        else:
            # 传统模式：自行管理浏览器
            automation = GiffgaffAutomation()

        try:
            # 执行自动化流程
            success = await automation.run_with_user(self.user_info)
            return success

        except Exception as e:
            # 检查是否是浏览器崩溃
            error_msg = str(e).lower()
            if any(keyword in error_msg for keyword in [
                "browser closed", "target closed", "crashed"
            ]):
                raise BrowserCrashedError(str(e)) from e
            raise

        finally:
            # 确保清理资源
            try:
                await automation.cleanup()
            except Exception as cleanup_error:
                logger.warning(f"Cleanup error: {cleanup_error}")

            # 池模式下释放实例
            if self.browser_pool and self._instance:
                try:
                    await self.browser_pool.release(self._instance, self._context, self._page)
                except Exception as release_error:
                    logger.warning(f"Release error: {release_error}")
                finally:
                    self._instance = None
                    self._context = None
                    self._page = None
    
    def _on_retry(self, attempt: int, error: Exception):
        """
        重试回调
        
        Args:
            attempt: 当前尝试次数
            error: 导致重试的错误
        """
        print(f"  [!] Task #{self.task_id} attempt {attempt} failed, retrying...")
        logger.warning(
            f"[Task #{self.task_id}] Retry (attempt {attempt}/{self.config.retry.max_attempts}): {error}"
        )


class WorkerPool:
    """
    工作器池

    管理多个 BrowserWorker 的并发执行
    每个并发槽位使用独立的浏览器实例，避免共享导致的问题
    """

    def __init__(self, config: LoopConfig):
        self.config = config
        self.active_workers: list[BrowserWorker] = []

        # 创建浏览器池，每个并发槽位一个独立浏览器
        pool_config = BrowserPoolConfig(
            max_contexts_per_browser=config.browser_restart_interval,
            health_check_enabled=True,
        )
        self.browser_pool = BrowserPool(
            max_concurrent=config.max_concurrent,
            config=pool_config,
        )
        self._initialized = False

    async def initialize(self) -> None:
        """初始化工作器池和浏览器池"""
        if not self._initialized:
            await self.browser_pool.initialize()
            self._initialized = True
            logger.info("WorkerPool initialized")

    async def create_worker(self, task_id: int) -> BrowserWorker:
        """创建新的工作器"""
        # 确保浏览器池已初始化
        if not self._initialized:
            await self.initialize()

        worker = BrowserWorker(
            task_id=task_id,
            config=self.config,
            browser_pool=self.browser_pool,
        )
        self.active_workers.append(worker)
        return worker

    async def execute_task(self, task_id: int) -> TaskResult:
        """
        执行单个任务

        Args:
            task_id: 任务编号

        Returns:
            TaskResult: 任务结果
        """
        worker = await self.create_worker(task_id)

        try:
            return await worker.execute()
        finally:
            # 从活跃列表移除
            if worker in self.active_workers:
                self.active_workers.remove(worker)

    def get_active_count(self) -> int:
        """获取当前活跃工作器数量"""
        return len(self.active_workers)

    async def close(self) -> None:
        """关闭工作器池和浏览器池"""
        if self.browser_pool:
            await self.browser_pool.close()
            self._initialized = False
            logger.info("WorkerPool closed")

    def get_browser_pool_stats(self) -> dict:
        """获取浏览器池统计信息"""
        if self.browser_pool:
            return self.browser_pool.get_stats()
        return {}
