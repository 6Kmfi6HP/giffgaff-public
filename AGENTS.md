# AGENTS.md - giffgaff Automation Tool

Python automation tool using Camoufox anti-detect browser for giffgaff SIM card ordering.

## STRUCTURE
```text
.
├── browser_loop/           # Custom concurrency module (replaces Celery/RQ)
├── web_panel/              # Flask/FastAPI web interface
├── data/                   # JSON storage (schedule_config.json)
├── docker/                 # Containerization (Dockerfile, entrypoint.sh)
├── giffgaff_automation.py  # Core logic: single order execution
├── run_loop.py             # Entry: batch execution controller
├── run_web.py              # Entry: web interface starter
├── config.py               # Central configuration (selectors, delays)
└── name_generator.py       # Random user data generation
```

## WHERE TO LOOK
| Task | Location |
| :--- | :--- |
| Modify form selectors | `config.py` (SELECTORS) |
| Adjust automation flow | `giffgaff_automation.py` |
| Change batch concurrency | `run_loop.py` or `browser_loop/controller.py` |
| Update web UI | `web_panel/static/index.html` |
| Fix data generation | `name_generator.py` |

## CODE MAP
- `giffgaff_automation.py`: `GiffgaffAutomation` class. Handles browser setup, cookie consent, and form filling.
- `run_loop.py`: CLI entry point using `argparse`. Orchestrates `BrowserLoopController`.
- `browser_loop/`:
    - `controller.py`: Manages task queue and worker pool.
    - `worker.py`: Executes `GiffgaffAutomation` instances.
    - `retry.py`: Tenacity-based retry logic.
- `config.py`: `USER_INFO`, `BROWSER_CONFIG`, `SCRIPT_CONFIG`, `SELECTORS`, `DELAYS`.

## CONVENTIONS
- **Flat Root**: Core scripts reside in root (non-standard `src/` layout).
- **Custom Concurrency**: Uses `browser_loop/` instead of standard task queues.
- **Windows-First**: `.bat` files (`run.bat`, `run_loop.bat`) provided for entry points.
- **Manual Fetch**: Requires `python -m camoufox fetch` before first run.
- **Asyncio**: Heavy use of `asyncio` for browser interaction and concurrency.

## ANTI-PATTERNS
- **No Standard Tests**: No `tests/` directory; use `test_config.py` or `simple_camoufox_test.py`.
- **Sys.path Hack**: `run_web.py` may manipulate `sys.path` to load modules.
- **Heavy Docker**: Camoufox requires specific dependencies often managed via Docker.
- **No CI/CD**: Manual deployment and testing only.

## COMMANDS
- **Fetch Browser**: `python -m camoufox fetch`
- **Single Order**: `python giffgaff_automation.py`
- **Batch Run**: `python run_loop.py -n 10 -c 5`
- **Web Interface**: `python run_web.py`
- **Verify Config**: `python test_config.py`

## NOTES
- **Memory Usage**: Each Camoufox instance uses ~150MB RAM. Adjust concurrency accordingly.
- **Headless Mode**: Toggle in `config.py` (`SCRIPT_CONFIG['headless']`).
- **Proxy Support**: Configurable in `config.py`. Supports GeoIP.
- **Anti-Detection**: Camoufox handles fingerprints; avoid manual header overrides.
