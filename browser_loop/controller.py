"""
主控制器模块
负责协调整个浏览器循环的执行
"""

import asyncio
import json
import logging
import signal
import sys
from datetime import datetime
from typing import Optional, Callable

from .config import LoopConfig, DEFAULT_CONFIG
from .models import TaskResult, LoopStats
from .worker import WorkerPool
from .exceptions import LoopStoppedError

logger = logging.getLogger("browser_loop.controller")


class BrowserLoopController:
    """
    浏览器循环控制器
    
    负责:
    - 管理整体生命周期
    - 协调并发任务执行
    - 收集和汇总结果
    - 处理优雅关闭
    
    用法:
        controller = BrowserLoopController(config)
        results = await controller.run()
    """
    
    def __init__(
        self,
        config: Optional[LoopConfig] = None,
        on_task_complete: Optional[Callable[[TaskResult], None]] = None,
    ):
        """
        初始化控制器
        
        Args:
            config: 循环配置 (默认使用 DEFAULT_CONFIG)
            on_task_complete: 任务完成时的回调函数
        """
        self.config = config or DEFAULT_CONFIG
        self.on_task_complete = on_task_complete
        
        # 状态
        self.results: list[TaskResult] = []
        self.stats = LoopStats()
        self._stop_requested = False
        self._running = False
        
        # 并发控制
        self._semaphore: Optional[asyncio.Semaphore] = None
        self._worker_pool: Optional[WorkerPool] = None
        
        # 设置信号处理
        self._setup_signal_handlers()
    
    def _setup_signal_handlers(self):
        """设置信号处理器（优雅关闭）"""
        # Windows 兼容处理
        if sys.platform == "win32":
            # Windows 下使用 signal.signal
            try:
                signal.signal(signal.SIGINT, self._signal_handler)
                signal.signal(signal.SIGTERM, self._signal_handler)
            except Exception:
                pass  # 某些环境可能不支持
        else:
            # Unix 系统
            try:
                loop = asyncio.get_running_loop()
                for sig in (signal.SIGINT, signal.SIGTERM):
                    loop.add_signal_handler(
                        sig,
                        lambda s=sig: asyncio.create_task(self._async_signal_handler(s))
                    )
            except RuntimeError:
                # 如果没有运行的事件循环，使用同步处理
                signal.signal(signal.SIGINT, self._signal_handler)
                signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """同步信号处理器"""
        print(f"\n⚠️ 收到停止信号 (信号 {signum})，正在优雅关闭...")
        self._stop_requested = True
    
    async def _async_signal_handler(self, sig):
        """异步信号处理器"""
        print(f"\n⚠️ 收到停止信号 ({sig.name})，正在优雅关闭...")
        self._stop_requested = True
    
    async def run(self) -> list[TaskResult]:
        """
        执行循环任务
        
        Returns:
            list[TaskResult]: 所有任务的执行结果
        """
        if self._running:
            raise RuntimeError("控制器已在运行中")
        
        self._running = True
        self._stop_requested = False
        self.results = []
        self.stats = LoopStats()
        self.stats.start_time = datetime.now()
        
        # 确定任务总数
        loop_count = self.config.loop_count
        self.stats.total_tasks = loop_count if loop_count else 0  # 无限循环时为 0
        
        # 初始化并发控制
        self._semaphore = asyncio.Semaphore(self.config.max_concurrent)
        self._worker_pool = WorkerPool(self.config)
        
        logger.info(
            f"开始执行: 循环 {loop_count or '无限'} 次, "
            f"并发 {self.config.max_concurrent}"
        )
        
        try:
            if loop_count is None:
                # 无限循环模式
                await self._run_infinite()
            else:
                # 固定次数模式
                await self._run_fixed(loop_count)
                
        except LoopStoppedError:
            logger.info("循环被用户停止")
            print("\n[!] Loop stopped")

        except Exception as e:
            logger.error(f"循环执行出错: {e}")
            raise

        finally:
            self._running = False
            self.stats.end_time = datetime.now()

            # 关闭浏览器池
            if self._worker_pool:
                try:
                    await self._worker_pool.close()
                    # 打印浏览器池统计
                    pool_stats = self._worker_pool.get_browser_pool_stats()
                    if pool_stats:
                        logger.info(
                            f"浏览器池统计: 总上下文={pool_stats.get('total_contexts', 0)}, "
                            f"重启次数={pool_stats.get('restart_count', 0)}"
                        )
                except Exception as e:
                    logger.warning(f"关闭浏览器池时出错: {e}")
        
        return self.results
    
    async def _run_fixed(self, count: int):
        """
        执行固定次数的任务
        
        使用 TaskGroup 实现结构化并发
        """
        try:
            async with asyncio.TaskGroup() as tg:
                for i in range(1, count + 1):
                    if self._stop_requested:
                        # 取消所有待执行的任务
                        raise LoopStoppedError("用户请求停止")
                    
                    # 创建任务（由信号量控制并发）
                    tg.create_task(self._execute_with_semaphore(i))
                    
        except* LoopStoppedError:
            # TaskGroup 会收集所有异常，我们只处理停止请求
            pass
    
    async def _run_infinite(self):
        """
        无限循环模式
        
        持续执行直到用户请求停止
        """
        task_id = 0
        pending_tasks: set[asyncio.Task] = set()
        
        try:
            while not self._stop_requested:
                task_id += 1
                
                # 创建新任务
                task = asyncio.create_task(self._execute_with_semaphore(task_id))
                pending_tasks.add(task)
                task.add_done_callback(pending_tasks.discard)
                
                # 让出控制权，允许其他任务执行
                await asyncio.sleep(0)
                
        finally:
            # 等待所有未完成的任务
            if pending_tasks:
                print(f"\n等待 {len(pending_tasks)} 个任务完成...")
                await asyncio.gather(*pending_tasks, return_exceptions=True)
    
    async def _execute_with_semaphore(self, task_id: int):
        """
        使用信号量控制并发执行任务
        
        Args:
            task_id: 任务编号
        """
        if self._stop_requested:
            return
        
        # 确保信号量和工作池已初始化
        assert self._semaphore is not None, "Semaphore not initialized"
        assert self._worker_pool is not None, "Worker pool not initialized"
        
        async with self._semaphore:
            if self._stop_requested:
                return
            
            # 执行任务
            result = await self._worker_pool.execute_task(task_id)
            
            # 保存结果
            self.results.append(result)
            self.stats.update(result)
            
            # 调用回调
            if self.on_task_complete:
                try:
                    self.on_task_complete(result)
                except Exception as e:
                    logger.warning(f"任务完成回调出错: {e}")
            
            # 任务间冷却
            if self.config.cooldown_between_tasks > 0:
                await asyncio.sleep(self.config.cooldown_between_tasks)
    
    def stop(self):
        """
        请求停止循环
        
        当前正在执行的任务会完成，新任务不会启动
        """
        logger.info("收到停止请求")
        self._stop_requested = True
    
    def is_running(self) -> bool:
        """检查是否正在运行"""
        return self._running
    
    def get_stats(self) -> LoopStats:
        """获取当前统计信息"""
        return self.stats
    
    def save_results(self, filename: Optional[str] = None):
        """
        保存结果到 JSON 文件
        
        Args:
            filename: 文件名 (默认使用配置中的文件名)
        """
        filename = filename or self.config.results_file
        
        data = {
            "timestamp": datetime.now().isoformat(),
            "config": {
                "loop_count": self.config.loop_count,
                "max_concurrent": self.config.max_concurrent,
                "task_timeout": self.config.task_timeout,
            },
            "stats": self.stats.to_dict(),
            "results": [r.to_dict() for r in self.results],
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"结果已保存到: {filename}")
        return filename
