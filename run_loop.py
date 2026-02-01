#!/usr/bin/env python3
"""
giffgaff 批量自动化脚本 - 循环执行入口

支持:
- 循环执行多次订单
- 并行处理多个浏览器
- 自动重试失败任务
- 每次使用随机用户信息
- 优雅关闭 (Ctrl+C)

用法:
    # 默认执行 5 次，3 个并发
    python run_loop.py
    
    # 执行 10 次，5 个并发
    python run_loop.py -n 10 -c 5
    
    # 无限循环，2 个并发
    python run_loop.py -n 0 -c 2
    
    # 查看帮助
    python run_loop.py --help
"""

import asyncio
import argparse
import sys
import logging
from datetime import datetime

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('browser_loop.log', encoding='utf-8'),
        # logging.StreamHandler(),  # 取消注释以在控制台显示日志
    ]
)

from browser_loop import BrowserLoopController, LoopConfig


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="giffgaff batch automation script",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_loop.py              # Default: 5 loops, 3 concurrent
  python run_loop.py -n 10        # 10 loops
  python run_loop.py -n 0         # Infinite loop (Ctrl+C to stop)
  python run_loop.py -c 5         # 5 concurrent
  python run_loop.py -n 20 -c 4   # 20 loops, 4 concurrent
        """
    )
    
    parser.add_argument(
        "-n", "--count",
        type=int,
        default=5,
        help="Loop count (default: 5, set 0 for infinite loop)"
    )
    
    parser.add_argument(
        "-c", "--concurrent",
        type=int,
        default=3,
        help="Max concurrent browsers (default: 3, recommended: 2-5)"
    )
    
    parser.add_argument(
        "-t", "--timeout",
        type=float,
        default=120.0,
        help="Task timeout in seconds (default: 120)"
    )
    
    parser.add_argument(
        "--cooldown",
        type=float,
        default=2.0,
        help="Cooldown between tasks in seconds (default: 2.0)"
    )
    
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Do not save results to file"
    )
    
    parser.add_argument(
        "-o", "--output",
        type=str,
        default="loop_results.json",
        help="Results file name (default: loop_results.json)"
    )
    
    return parser.parse_args()


def print_banner(config: LoopConfig):
    """打印启动横幅"""
    print()
    print("[*] giffgaff Batch Automation Script")
    print("=" * 55)
    print(f"  [i] Loop count:     {config.loop_count or 'Infinite (Ctrl+C to stop)'}")
    print(f"  [i] Max concurrent: {config.max_concurrent}")
    print(f"  [i] Task timeout:   {config.task_timeout}s")
    print(f"  [i] Cooldown:       {config.cooldown_between_tasks}s")
    print(f"  [i] Save results:   {'Yes' if config.save_results else 'No'}")
    if config.save_results:
        print(f"  [i] Results file:   {config.results_file}")
    print("=" * 55)
    print()
    print("  [!] Tip: Press Ctrl+C to stop gracefully")
    print()


async def main():
    """主函数"""
    args = parse_args()
    
    # 构建配置
    config = LoopConfig(
        loop_count=args.count if args.count > 0 else None,
        max_concurrent=args.concurrent,
        task_timeout=args.timeout,
        cooldown_between_tasks=args.cooldown,
        save_results=not args.no_save,
        results_file=args.output,
    )
    
    # 打印启动信息
    print_banner(config)
    
    # 创建控制器
    controller = BrowserLoopController(config)
    
    start_time = datetime.now()
    
    try:
        # 执行循环
        print("[+] Starting execution...")
        print()
        
        results = await controller.run()
        
        # 打印统计
        controller.stats.print_summary()
        
        # 保存结果
        if config.save_results and results:
            filename = controller.save_results()
            print(f"\n[+] Results saved to: {filename}")
        
        # 计算总耗时
        total_time = (datetime.now() - start_time).total_seconds()
        print(f"\n[i] Total time: {total_time:.1f}s")
        
        # 返回码: 有失败则返回 1
        if controller.stats.failure_count > 0:
            print(f"\n[!] Warning: {controller.stats.failure_count} task(s) failed")
            return 1
        
        print("\n[+] All tasks completed successfully!")
        return 0
        
    except KeyboardInterrupt:
        print("\n\n[!] User interrupted execution")
        
        # 仍然保存已完成的结果
        if config.save_results and controller.results:
            filename = controller.save_results()
            print(f"[+] Completed results saved to: {filename}")
        
        return 130  # 标准的 SIGINT 返回码
        
    except Exception as e:
        print(f"\n[-] Error: {e}")
        logging.exception("Execution error")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
