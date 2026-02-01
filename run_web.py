#!/usr/bin/env python3
"""
Web 控制面板启动入口
"""

import os
import sys

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uvicorn


def main():
    """启动 Web 控制面板"""
    host = os.environ.get("WEB_HOST", "0.0.0.0")
    port = int(os.environ.get("WEB_PORT", "8000"))

    print(f"启动 giffgaff Web 控制面板...")
    print(f"访问地址: http://{host if host != '0.0.0.0' else 'localhost'}:{port}")

    uvicorn.run(
        "web_panel.app:app",
        host=host,
        port=port,
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()
