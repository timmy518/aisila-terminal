"""ASGI entry point for the terminal."""
from terminal_app.factory import create_app
from version import __version__
from worker_lifecycle import WorkerGroup

__all__ = ["app", "workers", "__version__"]

workers = WorkerGroup()
app = create_app(workers)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)