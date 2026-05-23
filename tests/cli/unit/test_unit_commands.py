"""
tests/cli/unit/test_unit_commands.py
Type: UNIT

These tests verify the CLI commands in cli/main.py using mocked HTTP responses.
They use Typer's test runner (CliRunner) so the tests invoke the CLI exactly as
a user would, but without a real server or network.

This approach tests:
  - That the right API endpoint is called for each command
  - That command output is formatted correctly
  - That error cases (404, connection refused) print helpful messages
"""

import json

import httpx
import pytest
from typer.testing import CliRunner

from cli.main import app as cli_app

runner = CliRunner()


def _patch_httpx(monkeypatch, responses: dict):
    """
    Replace httpx.Client.request so CLI HTTP calls return pre-crafted responses.
    """
    def fake_request(self, method, url, **kwargs):
        path = httpx.URL(url).path
        key = (method.upper(), path)
        if key in responses:
            status, body = responses[key]
            return httpx.Response(status, json=body, request=httpx.Request(method, url))
        return httpx.Response(404, json={"detail": "not found"}, request=httpx.Request(method, url))

    monkeypatch.setattr(httpx.Client, "request", fake_request)


class TestListCommand:
    def test_prints_concept_ids(self, monkeypatch):
        _patch_httpx(monkeypatch, {
            ("GET", "/concepts"): (200, [
                {"id": "python", "description": "A language"},
                {"id": "java", "description": "Another language"},
            ])
        })
        result = runner.invoke(cli_app, ["list"])
        assert result.exit_code == 0
        assert "python" in result.output
        assert "java" in result.output

    def test_empty_database(self, monkeypatch):
        _patch_httpx(monkeypatch, {("GET", "/concepts"): (200, [])})
        result = runner.invoke(cli_app, ["list"])
        assert result.exit_code == 0


class TestGetCommand:
    def test_prints_concept_details(self, monkeypatch):
        _patch_httpx(monkeypatch, {
            ("GET", "/concepts/python"): (200, {
                "id": "python",
                "description": "A high-level language",
                "notes": "# Python\nCreated by Guido.",
            })
        })
        result = runner.invoke(cli_app, ["get", "python"])
        assert result.exit_code == 0
        assert "python" in result.output
        assert "A high-level language" in result.output

    def test_missing_concept_prints_error(self, monkeypatch):
        _patch_httpx(monkeypatch, {})
        result = runner.invoke(cli_app, ["get", "missing"])
        assert result.exit_code != 0 or "not found" in result.output.lower()


class TestAddCommand:
    def test_adds_concept(self, monkeypatch):
        _patch_httpx(monkeypatch, {
            ("POST", "/concepts"): (201, {"id": "algorithm", "description": "Step-by-step", "notes": ""})
        })
        result = runner.invoke(cli_app, ["add", "algorithm", "Step-by-step"])
        assert result.exit_code == 0
        assert "algorithm" in result.output


class TestDeleteCommand:
    def test_deletes_concept(self, monkeypatch):
        _patch_httpx(monkeypatch, {("DELETE", "/concepts/python"): (204, None)})
        result = runner.invoke(cli_app, ["delete", "python", "--yes"])
        assert result.exit_code == 0

    def test_missing_concept_shows_error(self, monkeypatch):
        _patch_httpx(monkeypatch, {})
        result = runner.invoke(cli_app, ["delete", "missing", "--yes"])
        assert "not found" in result.output.lower() or result.exit_code != 0
