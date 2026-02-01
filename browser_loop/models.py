"""
数据模型模块
定义 TaskResult 等数据结构
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Any


@dataclass
class TaskResult:
    """
    单个任务的执行结果
    
    记录任务执行的所有相关信息，用于统计和日志
    """
    
    task_id: int
    """任务编号"""
    
    success: bool
    """是否成功"""
    
    user_info: dict
    """使用的用户信息"""
    
    start_time: datetime
    """开始时间"""
    
    end_time: datetime
    """结束时间"""
    
    duration: float
    """执行时长(秒)"""
    
    attempt_count: int = 1
    """尝试次数 (包括重试)"""
    
    error: Optional[str] = None
    """错误信息 (如果失败)"""
    
    screenshot_path: Optional[str] = None
    """截图文件路径"""
    
    def to_dict(self) -> dict:
        """转换为字典格式，用于 JSON 序列化"""
        return {
            "task_id": self.task_id,
            "success": self.success,
            "user": f"{self.user_info.get('first_name', '')} {self.user_info.get('last_name', '')}",
            "email": self.user_info.get('email', ''),
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat(),
            "duration": f"{self.duration:.2f}s",
            "attempts": self.attempt_count,
            "error": self.error,
            "screenshot": self.screenshot_path,
        }
    
    def __str__(self) -> str:
        status = "[OK]" if self.success else "[FAIL]"
        return (
            f"Task #{self.task_id} {status} | "
            f"{self.user_info.get('first_name', '')} {self.user_info.get('last_name', '')} | "
            f"{self.duration:.1f}s | "
            f"Attempts: {self.attempt_count}"
        )


@dataclass 
class LoopStats:
    """
    循环执行统计信息
    """
    
    total_tasks: int = 0
    """总任务数"""
    
    completed_tasks: int = 0
    """已完成任务数"""
    
    success_count: int = 0
    """成功数"""
    
    failure_count: int = 0
    """失败数"""
    
    total_duration: float = 0.0
    """总耗时(秒)"""
    
    total_attempts: int = 0
    """总尝试次数 (包括重试)"""
    
    start_time: Optional[datetime] = None
    """开始时间"""
    
    end_time: Optional[datetime] = None
    """结束时间"""
    
    @property
    def success_rate(self) -> float:
        """成功率"""
        if self.completed_tasks == 0:
            return 0.0
        return self.success_count / self.completed_tasks * 100
    
    @property
    def average_duration(self) -> float:
        """平均任务耗时"""
        if self.completed_tasks == 0:
            return 0.0
        return self.total_duration / self.completed_tasks
    
    @property
    def average_attempts(self) -> float:
        """平均尝试次数"""
        if self.completed_tasks == 0:
            return 0.0
        return self.total_attempts / self.completed_tasks
    
    def update(self, result: TaskResult):
        """根据任务结果更新统计"""
        self.completed_tasks += 1
        self.total_duration += result.duration
        self.total_attempts += result.attempt_count
        
        if result.success:
            self.success_count += 1
        else:
            self.failure_count += 1
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "total_tasks": self.total_tasks,
            "completed_tasks": self.completed_tasks,
            "success_count": self.success_count,
            "failure_count": self.failure_count,
            "success_rate": f"{self.success_rate:.1f}%",
            "total_duration": f"{self.total_duration:.1f}s",
            "average_duration": f"{self.average_duration:.1f}s",
            "average_attempts": f"{self.average_attempts:.2f}",
        }
    
    def print_summary(self):
        """打印统计摘要"""
        print()
        print("=" * 50)
        print("[*] Execution Statistics")
        print("=" * 50)
        print(f"  Total tasks:    {self.total_tasks}")
        print(f"  Completed:      {self.completed_tasks}")
        print(f"  Success:        {self.success_count} [OK]")
        print(f"  Failed:         {self.failure_count} [FAIL]")
        print(f"  Success rate:   {self.success_rate:.1f}%")
        print(f"  Total time:     {self.total_duration:.1f}s")
        print(f"  Avg time/task:  {self.average_duration:.1f}s")
        print("=" * 50)
