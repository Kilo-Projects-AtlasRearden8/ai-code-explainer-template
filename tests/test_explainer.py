"""Offline tests for ai-code-explainer.

All network calls are mocked so these tests run without a live LLM endpoint.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

import pytest

import explainer


class FakeResponse:
    """Minimal stand-in for urllib's HTTP response object."""

    def __init__(self, payload: dict, status: int = 200) -> None:
        self._payload = payload
        self.status = status

    def read(self) -> bytes:
        return json.dumps(self._payload).encode("utf-8")

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None


@pytest.fixture
def any_config() -> explainer.Config:
    return explainer.Config(
        base_url="http://localhost:11434/v1",
        model="codellama",
        temperature=0.2,
        api_key=None,
        timeout=30,
    )


class TestLoadConfig:
    def test_defaults(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("CODE_EXPLAINER_BASE_URL", raising=False)
        monkeypatch.delenv("CODE_EXPLAINER_MODEL", raising=False)
        monkeypatch.delenv("CODE_EXPLAINER_TEMPERATURE", raising=False)
        monkeypatch.delenv("CODE_EXPLAINER_API_KEY", raising=False)
        monkeypatch.delenv("CODE_EXPLAINER_TIMEOUT", raising=False)
        config = explainer.load_config()
        assert config.base_url == explainer.DEFAULT_BASE_URL
        assert config.model == explainer.DEFAULT_MODEL
        assert config.temperature == explainer.DEFAULT_TEMPERATURE
        assert config.api_key is None
        assert config.timeout == explainer.DEFAULT_TIMEOUT

    def test_env_overrides_defaults(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("CODE_EXPLAINER_BASE_URL", "http://local:9000/v1")
        monkeypatch.setenv("CODE_EXPLAINER_MODEL", "llama3.2")
        monkeypatch.setenv("CODE_EXPLAINER_TEMPERATURE", "0.7")
        monkeypatch.setenv("CODE_EXPLAINER_API_KEY", "sk-test")
        monkeypatch.setenv("CODE_EXPLAINER_TIMEOUT", "60")
        config = explainer.load_config()
        assert config.base_url == "http://local:9000/v1"
        assert config.model == "llama3.2"
        assert config.temperature == 0.7
        assert config.api_key == "sk-test"
        assert config.timeout == 60

    def test_args_override_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("CODE_EXPLAINER_MODEL", "env-model")
        config = explainer.load_config(model="arg-model")
        assert config.model == "arg-model"


class TestExplainCode:
    def test_returns_content_and_sends_correct_payload(
        self, any_config: explainer.Config
    ) -> None:
        captured = {}

        def fake_open(request, timeout=None):
            captured["url"] = request.full_url
            captured["method"] = request.method
            captured["headers"] = dict(request.header_items())
            captured["body"] = json.loads(request.data.decode("utf-8"))
            return FakeResponse(
                {"choices": [{"message": {"content": "# Explanation\n\nIt adds two numbers."}}]}
            )

        with patch.object(explainer.urllib.request, "urlopen", side_effect=fake_open):
            result = explainer.explain_code("def add(a, b):\n    return a + b", "math.py", any_config)

        assert result == "# Explanation\n\nIt adds two numbers."
        assert captured["url"] == "http://localhost:11434/v1/chat/completions"
        assert captured["method"] == "POST"
        assert "Authorization" not in captured["headers"]
        assert captured["body"]["model"] == "codellama"
        assert captured["body"]["temperature"] == 0.2
        assert "def add" in captured["body"]["messages"][1]["content"]
        assert captured["body"]["messages"][0]["role"] == "system"

    def test_sends_api_key_when_configured(self, any_config: explainer.Config) -> None:
        config = explainer.Config(
            base_url="http://localhost:11434/v1",
            model="codellama",
            temperature=0.2,
            api_key="sk-secret",
            timeout=30,
        )

        def fake_open(request, timeout=None):
            headers = {k.lower(): v for k, v in request.header_items()}
            assert headers.get("authorization") == "Bearer sk-secret"
            assert headers.get("content-type") == "application/json"
            return FakeResponse(
                {"choices": [{"message": {"content": "# Explanation"}}]}
            )

        with patch.object(explainer.urllib.request, "urlopen", side_effect=fake_open):
            explainer.explain_code("x = 1", "tiny.py", config)

    def test_http_error_raises_runtime_error(self, any_config: explainer.Config) -> None:
        def fake_open(request, timeout=None):
            raise HTTPError("http://localhost:11434/v1/chat/completions", 500, "boom", {}, None)  # type: ignore[arg-type]

        with patch.object(explainer.urllib.request, "urlopen", side_effect=fake_open):
            with pytest.raises(RuntimeError, match="HTTP 500"):
                explainer.explain_code("x = 1", "tiny.py", any_config)

    def test_connection_error_raises_runtime_error(self, any_config: explainer.Config) -> None:
        def fake_open(request, timeout=None):
            raise URLError("connection refused")

        with patch.object(explainer.urllib.request, "urlopen", side_effect=fake_open):
            with pytest.raises(RuntimeError, match="Could not reach LLM endpoint"):
                explainer.explain_code("x = 1", "tiny.py", any_config)

    def test_invalid_json_raises_runtime_error(self, any_config: explainer.Config) -> None:
        class RawResponse:
            def read(self) -> bytes:
                return b"{not valid json"

            def __enter__(self) -> "RawResponse":
                return self

            def __exit__(self, *args: object) -> None:
                return None

        def fake_open(request, timeout=None):
            return RawResponse()  # type: ignore[return-value]

        with patch.object(explainer.urllib.request, "urlopen", side_effect=fake_open):
            with pytest.raises(RuntimeError, match="invalid JSON"):
                explainer.explain_code("x = 1", "tiny.py", any_config)

    def test_unexpected_payload_raises_runtime_error(self, any_config: explainer.Config) -> None:
        def fake_open(request, timeout=None):
            return FakeResponse({"choices": []})

        with patch.object(explainer.urllib.request, "urlopen", side_effect=fake_open):
            with pytest.raises(RuntimeError, match="unexpected payload"):
                explainer.explain_code("x = 1", "tiny.py", any_config)

    def test_empty_content_raises_runtime_error(self, any_config: explainer.Config) -> None:
        def fake_open(request, timeout=None):
            return FakeResponse({"choices": [{"message": {"content": ""}}]})

        with patch.object(explainer.urllib.request, "urlopen", side_effect=fake_open):
            with pytest.raises(RuntimeError, match="empty explanation"):
                explainer.explain_code("x = 1", "tiny.py", any_config)


class TestExplainFile:
    def test_reads_file_and_explains(
        self, any_config: explainer.Config, tmp_path: Path
    ) -> None:
        source = tmp_path / "sample.py"
        source.write_text("print('hi')\n", encoding="utf-8")

        def fake_open(request, timeout=None):
            return FakeResponse(
                {"choices": [{"message": {"content": "# Explained\n\nIt prints hi."}}]}
            )

        with patch.object(explainer.urllib.request, "urlopen", side_effect=fake_open):
            result = explainer.explain_file(source, any_config)

        assert result == "# Explained\n\nIt prints hi."


class TestMain:
    def test_writes_to_stdout(self, any_config: explainer.Config, tmp_path: Path, capsys) -> None:
        source = tmp_path / "sample.py"
        source.write_text("x = 1\n", encoding="utf-8")

        def fake_open(request, timeout=None):
            return FakeResponse(
                {"choices": [{"message": {"content": "# Markdown"}}]}
            )

        with patch.object(explainer.urllib.request, "urlopen", side_effect=fake_open), patch.object(
            explainer, "load_config", return_value=any_config
        ):
            code = explainer.main([str(source)])

        assert code == 0
        out = capsys.readouterr().out
        assert "# Markdown" in out

    def test_writes_to_output_file(
        self, any_config: explainer.Config, tmp_path: Path
    ) -> None:
        source = tmp_path / "sample.py"
        source.write_text("x = 1\n", encoding="utf-8")
        output = tmp_path / "explanation.md"

        def fake_open(request, timeout=None):
            return FakeResponse(
                {"choices": [{"message": {"content": "# Markdown"}}]}
            )

        with patch.object(explainer.urllib.request, "urlopen", side_effect=fake_open), patch.object(
            explainer, "load_config", return_value=any_config
        ):
            code = explainer.main([str(source), "--output", str(output)])

        assert code == 0
        assert output.read_text(encoding="utf-8") == "# Markdown"

    def test_missing_file_returns_error(self) -> None:
        with pytest.raises(SystemExit):
            explainer.main(["/nonexistent/file.py"])

    def test_connection_error_returns_error(
        self, any_config: explainer.Config, tmp_path: Path
    ) -> None:
        source = tmp_path / "sample.py"
        source.write_text("x = 1\n", encoding="utf-8")

        def fake_open(request, timeout=None):
            raise OSError("connection refused")

        with patch.object(explainer.urllib.request, "urlopen", side_effect=fake_open), patch.object(
            explainer, "load_config", return_value=any_config
        ):
            code = explainer.main([str(source)])

        assert code == 1
