#!/bin/bash
set -e

echo "=========================================="
echo "  giffgaff Web 控制面板"
echo "=========================================="
echo ""
echo "环境配置:"
echo "  - HEADLESS: ${HEADLESS:-true}"
echo "  - PROXY_ENABLED: ${PROXY_ENABLED:-false}"
echo "  - TZ: ${TZ:-UTC}"
echo ""

# 确保数据目录存在
mkdir -p /app/results /app/screenshots

# 如果定时配置文件不存在，创建默认配置
if [ ! -f /app/schedule_config.json ]; then
    echo '{"enabled": false, "time": "08:30"}' > /app/schedule_config.json
    echo "已创建默认定时配置文件"
fi

echo "启动服务..."
echo ""

# 执行命令
exec "$@"
