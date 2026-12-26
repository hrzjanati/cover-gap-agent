import threading

import pytest
import uvicorn
from fastapi.testclient import TestClient

from covergap.app import create_app
from covergap.cases.infrastructure.store import Store


@pytest.fixture
def app(tmp_path):
    return create_app(Store(str(tmp_path / "t.db")))


@pytest.fixture
def client(app):
    return TestClient(app)


@pytest.fixture
def server(app):
    """The app on a free port, for tests that need a real browser."""
    running = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0, log_level="error"))
    thread = threading.Thread(target=running.run)
    thread.start()
    while not running.started and thread.is_alive():
        threading.Event().wait(0.02)
    yield f"http://127.0.0.1:{running.servers[0].sockets[0].getsockname()[1]}"
    running.should_exit = True
    thread.join()
