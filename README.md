# giffgaff SIM 卡自动订单脚本

使用 Camoufox 反检测浏览器自动填写 giffgaff SIM 卡订单表单的 Python 自动化工具。支持 CLI 批量执行和 Web 可视化控制面板。

## 功能特点

- **反检测浏览器**: 基于 Camoufox（修改版 Firefox）绕过机器人检测，自动生成真实指纹。
- **Web 控制面板**: 提供基于 FastAPI 的可视化界面，支持实时监控、配置修改和定时任务。
- **批量执行**: 支持异步并发处理多个订单，内置指数退避重试机制。
- **定时调度**: 内置 APScheduler 定时器，支持每日固定时间自动运行任务。
- **随机用户生成**: 集成 Faker 库，每次订单自动生成随机姓名和邮箱。
- **多国地址支持**: 智能识别 UK 地址（邮编查找模式）和国际地址模式。
- **后台运行优化**: 支持无头模式（Headless），在后台静默执行。
- **实时日志推送**: 通过 WebSocket 实时将执行日志和任务进度推送到 Web 界面。

## 项目结构

```text
.
├── giffgaff_automation.py   # 核心自动化脚本：处理单次订单流程
├── config.py                # 配置文件：用户信息、浏览器设置、延迟参数
├── name_generator.py        # 随机用户生成器：生成随机姓名和邮箱
├── run_loop.py              # 批量执行入口 (CLI)：支持并发和循环控制
├── run_web.py               # Web 控制面板启动脚本
├── browser_loop/            # 批量执行核心模块
│   ├── __init__.py          # 模块入口
│   ├── config.py            # 循环控制配置
│   ├── controller.py        # 并发控制器：管理任务队列和工作池
│   ├── worker.py            # 任务执行器：调用自动化脚本执行任务
│   ├── browser_pool.py      # 浏览器实例池管理
│   ├── retry.py             # 重试策略：基于 tenacity 的重试逻辑
│   ├── models.py            # 数据模型：定义任务结果和统计信息
│   └── exceptions.py        # 异常定义
├── web_panel/               # Web 控制面板模块
│   ├── __init__.py          # 模块入口
│   ├── app.py               # FastAPI 应用：定义 REST API 和 WebSocket 路由
│   ├── task_manager.py      # 任务管理桥接器：连接 Web UI 与执行控制器
│   ├── scheduler.py         # 定时任务调度器：管理每日定时任务
│   └── static/              # 前端静态资源
│       └── index.html       # 前端主页面
├── data/                    # 数据存储目录
│   └── schedule_config.json # 定时任务持久化配置文件
├── docker/                  # 容器化相关配置
│   ├── Dockerfile           # Docker 镜像构建定义
│   └── entrypoint.sh        # 容器启动入口脚本
├── install.py               # 自动安装脚本
├── test_config.py           # 配置验证工具
├── simple_camoufox_test.py  # 浏览器基础功能测试脚本
├── requirements.txt         # 核心依赖（自动化执行必需）
└── requirements-web.txt     # Web 面板额外依赖
```

## 安装指南

### 1. 环境要求

- Python 3.8 或更高版本
- Windows 10/11 (推荐) 或 Linux
- 至少 2GB 可用内存

### 2. 安装 Python 依赖

建议使用虚拟环境进行安装：

```bash
# 安装核心自动化依赖
pip install -r requirements.txt

# (可选) 安装 Web 控制面板相关依赖
pip install -r requirements-web.txt
```

**核心依赖说明**:
- `camoufox[geoip]`: 强大的反检测浏览器内核。
- `faker`: 用于生成随机的订购人信息。
- `tenacity`: 提供健壮的任务重试机制。

**Web 依赖说明**:
- `fastapi` & `uvicorn`: 高性能 Web 框架及服务器。
- `apscheduler`: 处理定时任务调度。
- `websockets`: 实现日志实时推送。

### 3. 下载浏览器内核

Camoufox 需要手动下载对应的浏览器二进制文件：

```bash
python -m camoufox fetch
```

### 4. 基础配置

编辑根目录下的 `config.py` 文件，设置您的收货地址信息：

```python
# 启用随机姓名生成（推荐用于批量执行）
USE_RANDOM_NAME = True

# 地址信息（请务必根据实际收货地址修改）
USER_INFO = {
    'country': 'United Kingdom',  # 国家
    'postcode': 'SW1A 1AA',       # 邮编
    'address_line_1': '...',      # 地址行1
    'address_line_2': '...',      # 地址行2（可选）
    'town': 'London',             # 城镇
    'state': ''                   # 州/省（国际地址模式需要）
}
```

## 使用方法

### Web 可视化控制面板 (推荐)

Web 面板提供了最友好的操作界面，适合日常监控和定时任务管理。

1. **启动 Web 服务**:
   ```bash
   python run_web.py
   ```
2. **访问控制台**:
   在浏览器中打开 `http://localhost:8000`

**核心功能**:
- **实时看板**: 通过 WebSocket 实时查看每个并发任务的执行状态和浏览器日志。
- **任务控制**: 一键启动或停止批量订单任务，支持动态调整并发数。
- **定时任务**: 设置每日固定时间（如凌晨 3:00）自动触发批量订单任务。
- **可视化配置**: 在界面上直接修改循环次数、并发数、超时时间等参数。
- **历史记录**: 查看历史任务的成功率、耗时等统计数据。

**API 接口参考**:
- `GET /api/status`: 获取当前系统运行状态及统计信息。
- `POST /api/start`: 立即启动批量订单任务。
- `POST /api/stop`: 强制停止当前正在运行的任务。
- `POST /api/config`: 更新任务运行参数（并发、超时等）。
- `POST /api/schedule`: 设置或修改每日定时执行时间。
- `WS /ws`: WebSocket 日志及状态实时推送端点。

---

### CLI 批量执行模式

适用于服务器环境或习惯命令行操作的用户。

```bash
# 使用默认配置执行（5次循环，3个并发）
python run_loop.py

# 自定义执行参数
python run_loop.py --count 20 --concurrent 5 --timeout 150
```

**常用参数**:
- `-n, --count`: 总循环次数（设置为 0 则无限循环）。
- `-c, --concurrent`: 最大并发浏览器实例数。
- `-t, --timeout`: 单个任务的最大超时时间（秒）。
- `--cooldown`: 任务启动间的冷却时间（秒）。

---

### CLI 单次调试模式

用于测试配置是否正确或观察单次执行流程。

```bash
python giffgaff_automation.py
```

## 进阶配置

### 脚本行为设置 (config.py)

```python
SCRIPT_CONFIG = {
    'headless': False,              # 是否开启无头模式（建议调试时关闭，生产环境开启）
    'wait_for_confirmation': True,  # 提交订单前是否需要人工确认
    'screenshot_enabled': False,    # 任务完成后是否保存页面截图
    'page_load_timeout': 30000,     # 页面加载最大等待时间（毫秒）
}
```

### 延迟与节奏 (config.py)

为了更好地模拟人工操作，可以在 `DELAYS` 中调整各项操作的间隔时间。

## 地址填写模式说明

### UK (英国) 模式
当国家选择为 "United Kingdom" 时，脚本会自动执行邮编搜索流程，并点击 "I cannot find my address" 切换到手动输入模式，以确保地址填写的准确性。

### International (国际) 模式
对于非英国地址，脚本会直接填写国家、城市、州/省及详细地址字段。

## 故障排除

1. **浏览器无法启动**: 尝试运行 `python -m camoufox remove` 后重新执行 `fetch` 命令。
2. **验证码问题**: Camoufox 能绕过大部分检测，但如果频繁操作触发了高级验证，建议增加任务间的 `cooldown` 时间或使用代理。
3. **配置无效**: 运行 `python test_config.py` 检查配置文件语法及关键字段是否缺失。

## 技术原理

- **反检测**: Camoufox 通过修改浏览器底层指纹（Canvas, WebGL, RTC 等）使其看起来像真实的个人用户。
- **并发模型**: 基于 Python `asyncio` 异步协程，配合自定义的 `BrowserLoopController` 实现高效的任务调度。
- **定时任务**: 使用 `APScheduler` 的 `AsyncIOScheduler` 在 Web 服务后台持续运行，确保定时触发的准确性。

## 许可证

本项目仅供学习和研究使用，请遵守相关法律法规和网站服务条款。

## 免责声明

本脚本仅供学习和研究目的使用。使用者需自行承担使用风险，并遵守相关法律法规和网站服务条款。作者不对使用本脚本造成的任何后果负责。
