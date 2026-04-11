"""Tests for app.services.code_optimizer."""

from unittest.mock import patch

from app.services.code_optimizer import optimize, OptimizationResult


MOCK_LLM_RESPONSE = """\
## Step 1 — Understand the code

A Python module.

## Step 2 — Single Responsibility Principle (SRP)

*No SRP violations found.*

## Step 7 — Produce the refactored code

```python
class Refactored:
    pass
```
"""


class TestOptimize:
    @patch("app.services.code_optimizer.chat_completion")
    def test_returns_optimization_result(self, mock_chat):
        mock_chat.return_value = MOCK_LLM_RESPONSE

        result = optimize("class Foo: pass", "app.py")

        assert isinstance(result, OptimizationResult)

    @patch("app.services.code_optimizer.chat_completion")
    def test_extracted_code(self, mock_chat):
        mock_chat.return_value = MOCK_LLM_RESPONSE

        result = optimize("class Foo: pass", "app.py")

        assert "class Refactored" in result.optimised_code

    @patch("app.services.code_optimizer.chat_completion")
    def test_full_response_preserved(self, mock_chat):
        mock_chat.return_value = MOCK_LLM_RESPONSE

        result = optimize("class Foo: pass", "app.py")

        assert result.full_response == MOCK_LLM_RESPONSE

    @patch("app.services.code_optimizer.chat_completion")
    def test_analysis_markdown_generated(self, mock_chat):
        mock_chat.return_value = MOCK_LLM_RESPONSE

        result = optimize("class Foo: pass", "app.py")

        assert "SOLID Analysis" in result.analysis_markdown
        assert "app.py" in result.analysis_markdown

    @patch("app.services.code_optimizer.chat_completion")
    def test_passes_model_to_client(self, mock_chat):
        mock_chat.return_value = MOCK_LLM_RESPONSE

        optimize("code", "app.py", model="llama-3.1-8b-instant")

        _, kwargs = mock_chat.call_args
        assert kwargs["model"] == "llama-3.1-8b-instant"

    @patch("app.services.code_optimizer.chat_completion")
    def test_passes_stream_flag(self, mock_chat):
        mock_chat.return_value = MOCK_LLM_RESPONSE

        optimize("code", "app.py", stream=True)

        _, kwargs = mock_chat.call_args
        assert kwargs["stream"] is True

    @patch("app.services.code_optimizer.chat_completion")
    def test_builds_prompt_with_correct_filename(self, mock_chat):
        mock_chat.return_value = MOCK_LLM_RESPONSE

        optimize("code", "handler.rb")

        messages = mock_chat.call_args[0][0]
        assert any("handler.rb" in m["content"] for m in messages)
