"""
tests/end_to_end/test_e2e_server_cli.py
Type: END-TO-END

End-to-end tests start a real uvicorn server subprocess and run the real CLI
against it. This is the most thorough (and slowest) category of test.

What these tests catch that integration tests cannot:
  - Process startup failures (import errors, missing files)
  - Port binding problems
  - Environment variable handling
  - Subprocess communication (the CLI printing to stdout correctly)
  - The full HTTP stack including connection setup

These tests use a temporary database so they never touch wiki.db.

The tests are marked with @pytest.mark.e2e so you can skip them during rapid
development:
    pytest -m "not e2e"   # skip e2e tests
    pytest -m e2e         # run only e2e tests
"""

import pathlib
import shutil
import sqlite3
import subprocess
import sys
import time

import httpx
import pytest

ROOT = pathlib.Path(__file__).parent.parent.parent
MIGRATIONS_DIR = ROOT / "migrations"


def _create_temp_db(tmp_path: pathlib.Path) -> pathlib.Path:
    """Create a minimal test database in tmp_path."""
    db_path = tmp_path / "test.db"
    conn = sqlite3.connect(db_path)
    for sql_file in sorted(MIGRATIONS_DIR.glob("*.sql")):
        conn.executescript(sql_file.read_text(encoding="utf-8"))
    conn.execute("INSERT INTO concepts VALUES ('python', 'A language', '# Python')")
    conn.execute("INSERT INTO concepts VALUES ('language', 'Communication system', '')")
    conn.execute("INSERT INTO relationships (from_id, to_id, type) VALUES ('python', 'language', 'instance')")
    conn.commit()
    conn.close()
    return db_path


def _wait_for_server(url: str, timeout: float = 30.0) -> bool:
    """Poll the health endpoint until the server responds or timeout expires."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            resp = httpx.get(f"{url}/health", timeout=2.0)
            if resp.status_code == 200:
                return True
        except (httpx.ConnectError, httpx.ConnectTimeout):
            pass
        time.sleep(0.5)
    return False


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    """
    Start a real uvicorn server using a temporary test database.
    Yields the base URL, then kills the server when tests are done.
    """
    tmp_path = tmp_path_factory.mktemp("e2e")
    db_path = _create_temp_db(tmp_path)

    port = 18321
    proc = subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn",
            "server.main:app",
            "--host", "127.0.0.1",
            "--port", str(port),
            "--log-level", "info",
        ],
        env={
            **__import__("os").environ,
            "WIKI_DB": str(db_path),
        },
        cwd=str(ROOT),
        stderr=subprocess.PIPE,
        stdout=subprocess.PIPE,
    )

    base_url = f"http://127.0.0.1:{port}"
    if not _wait_for_server(base_url):
        stderr = proc.stderr.read().decode(errors="replace") if proc.stderr else ""
        proc.kill()
        pytest.fail(f"Server did not start in time.\nstderr:\n{stderr}")

    yield base_url

    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


def _run_cli(*args, base_url: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "cli", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(ROOT),
        env={
            **__import__("os").environ,
            "WIKI_SERVER_URL": base_url,
            "PYTHONIOENCODING": "utf-8",
        },
    )


@pytest.mark.e2e
class TestE2EServerAndCLI:
    def test_health_endpoint(self, server):
        resp = httpx.get(f"{server}/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}

    def test_cli_list_shows_seeded_concepts(self, server):
        result = _run_cli("list", base_url=server)
        assert result.returncode == 0
        assert "python" in result.stdout
        assert "language" in result.stdout

    def test_cli_get_concept(self, server):
        result = _run_cli("get", "python", base_url=server)
        assert result.returncode == 0
        assert "python" in result.stdout

    def test_cli_add_and_delete_concept(self, server):
        result = _run_cli("add", "algorithm", "Step-by-step procedure", base_url=server)
        assert result.returncode == 0

        result = _run_cli("list", base_url=server)
        assert "algorithm" in result.stdout

        result = _run_cli("delete", "algorithm", "--yes", base_url=server)
        assert result.returncode == 0

        result = _run_cli("list", base_url=server)
        assert "algorithm" not in result.stdout
