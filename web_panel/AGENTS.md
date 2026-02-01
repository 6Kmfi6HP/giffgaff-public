# AGENTS.md - Web Panel Module

FastAPI-based web interface for managing and scheduling giffgaff automation tasks.

## OVERVIEW
Provides a real-time dashboard to control batch execution, monitor logs via WebSockets, and manage scheduled runs.

## STRUCTURE
```text
web_panel/
├── app.py              # FastAPI application & REST/WebSocket routes
├── task_manager.py     # Bridge between Web UI and BrowserLoopController
├── scheduler.py        # APScheduler integration for daily automation
└── static/             # Frontend assets (index.html)
```

## WHERE TO LOOK
| Task | Location |
| :--- | :--- |
| Modify API endpoints | `web_panel/app.py` |
| Adjust task logic | `web_panel/task_manager.py` |
| Change schedule logic | `web_panel/scheduler.py` |
| Update UI layout | `web_panel/static/index.html` |
| Persistence | `data/schedule_config.json` |

## CONVENTIONS
- **Async-First**: All routes and managers use `asyncio` to prevent blocking the event loop.
- **WebSocket Logs**: Real-time task logs are pushed to clients via WebSockets in `app.py`.
- **Bridge Pattern**: `TaskManager` wraps `BrowserLoopController` to adapt it for web state management.
- **Separate Deps**: Requires `requirements-web.txt` (FastAPI, Uvicorn, APScheduler).

## ANTI-PATTERNS
- **No Heavy Logic in app.py**: Keep routes thin; delegate to `TaskManager` or `ScheduleManager`.
- **Avoid Sync Blocking**: Never use `time.sleep()` or synchronous I/O in handlers.
- **State Management**: Do not store task state in global variables; use the `TaskManager` instance.
- **Direct Controller Access**: UI should interact with `TaskManager`, not `BrowserLoopController` directly.
