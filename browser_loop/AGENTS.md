# AGENTS.md - browser_loop

## OVERVIEW
Custom asyncio-based concurrency module for batch execution of Camoufox browser automation tasks.

## STRUCTURE
This is a custom implementation of the Worker/Controller pattern, designed for high-performance browser automation without the overhead of Celery or RQ.

## WHERE TO LOOK
- `controller.py`: Orchestrates the overall lifecycle, manages concurrency, and aggregates results.
- `worker.py`: Executes individual automation tasks, handles random user generation, and manages task-level errors.
- `browser_pool.py`: Manages a pool of Camoufox browser instances to optimize resource usage and startup times.
- `retry.py`: Implements sophisticated retry strategies using the `tenacity` library with exponential backoff.
- `models.py`: Defines data structures for tasks and results.
- `config.py`: Module-specific configuration for concurrency limits, timeouts, and cooldowns.
- `exceptions.py`: Custom exception hierarchy for fine-grained error handling.

## CONVENTIONS
- **Async First**: All I/O bound operations must be `async`. Use `asyncio` primitives for concurrency control.
- **Resource Safety**: Always use context managers (`async with`) for browser instances and pool acquisitions.
- **Retry Logic**: Leverage `tenacity` via `retry.py` for all transient failure handling.
- **Result Persistence**: Results are serialized to JSON; ensure all model fields remain serializable.

## ANTI-PATTERNS
- **Blocking Calls**: Never use `time.sleep()`; use `asyncio.sleep()` to avoid blocking the event loop.
- **Global State**: Avoid global task tracking; use the `BrowserLoopController` instance to manage state.
- **Manual Retries**: Do not implement custom retry loops; use the centralized `RetryHandler`.
- **Heavy Workers**: Keep `BrowserWorker` focused on execution; move orchestration to the controller.
