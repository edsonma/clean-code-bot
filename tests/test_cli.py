"""Tests for app.cli using Click's test runner."""

from pathlib import Path
from unittest.mock import patch, MagicMock

from click.testing import CliRunner

from app.cli import cli
from app.services.code_optimizer import OptimizationResult


MOCK_RESULT = OptimizationResult(
    full_response=(
        "## Step 1 — Understand the code\n\nPython module.\n\n"
        "## Step 2 — Single Responsibility Principle (SRP)\n\n"
        "*No violations.*\n\n"
        "## Step 7 — Produce the refactored code\n\n"
        "```python\nclass Clean: pass\n```\n"
    ),
    optimised_code="class Clean: pass",
    analysis_markdown="# Analysis\n\nDone.",
)


@patch("app.cli.validate_and_sanitise")
@patch("app.cli.optimize", return_value=MOCK_RESULT)
@patch("app.cli.write_output_folder")
@patch("app.cli.settings")
class TestOptimizeCommand:
    def _make_file(self, tmp_path: Path) -> Path:
        f = tmp_path / "sample.py"
        f.write_text("class Foo: pass")
        return f

    def test_basic_run_exits_zero(
        self, mock_settings, mock_write, mock_opt, mock_val, tmp_path
    ):
        mock_settings.DEFAULT_MODEL = "test-model"
        mock_val.return_value = MagicMock(
            is_valid=True, sanitised_code="class Foo: pass", warnings=[]
        )
        mock_write.return_value = (tmp_path, "sample-solid_ts.py", "ANALYSIS_ts.md")

        runner = CliRunner()
        result = runner.invoke(cli, ["optimize", str(self._make_file(tmp_path))])

        assert result.exit_code == 0

    def test_output_message_shown(
        self, mock_settings, mock_write, mock_opt, mock_val, tmp_path
    ):
        mock_settings.DEFAULT_MODEL = "test-model"
        mock_val.return_value = MagicMock(
            is_valid=True, sanitised_code="class Foo: pass", warnings=[]
        )
        mock_write.return_value = (tmp_path, "sample-solid_ts.py", "ANALYSIS_ts.md")

        runner = CliRunner()
        result = runner.invoke(cli, ["optimize", str(self._make_file(tmp_path))])

        assert "Output written to" in result.output

    def test_validation_failure_exits_one(
        self, mock_settings, mock_write, mock_opt, mock_val, tmp_path
    ):
        mock_settings.DEFAULT_MODEL = "test-model"
        mock_val.return_value = MagicMock(
            is_valid=False, errors=["bad extension"], warnings=[]
        )

        runner = CliRunner()
        result = runner.invoke(cli, ["optimize", str(self._make_file(tmp_path))])

        assert result.exit_code == 1
        assert "bad extension" in result.output

    def test_warnings_displayed(
        self, mock_settings, mock_write, mock_opt, mock_val, tmp_path
    ):
        mock_settings.DEFAULT_MODEL = "test-model"
        mock_val.return_value = MagicMock(
            is_valid=True,
            sanitised_code="code",
            warnings=["possible injection"],
        )
        mock_write.return_value = (tmp_path, "s.py", "a.md")

        runner = CliRunner()
        result = runner.invoke(cli, ["optimize", str(self._make_file(tmp_path))])

        assert "possible injection" in result.output

    def test_custom_output_dir_passed(
        self, mock_settings, mock_write, mock_opt, mock_val, tmp_path
    ):
        mock_settings.DEFAULT_MODEL = "test-model"
        mock_val.return_value = MagicMock(
            is_valid=True, sanitised_code="code", warnings=[]
        )
        mock_write.return_value = (tmp_path / "custom", "s.py", "a.md")

        runner = CliRunner()
        src = self._make_file(tmp_path)
        out = str(tmp_path / "custom")
        result = runner.invoke(cli, ["optimize", str(src), "--output", out])

        assert result.exit_code == 0
        call_kwargs = mock_write.call_args[1]
        assert call_kwargs["output_dir"] == Path(out)

    def test_model_flag_passed(
        self, mock_settings, mock_write, mock_opt, mock_val, tmp_path
    ):
        mock_settings.DEFAULT_MODEL = "test-model"
        mock_val.return_value = MagicMock(
            is_valid=True, sanitised_code="code", warnings=[]
        )
        mock_write.return_value = (tmp_path, "s.py", "a.md")

        runner = CliRunner()
        src = self._make_file(tmp_path)
        result = runner.invoke(
            cli, ["optimize", str(src), "--model", "llama-custom"]
        )

        assert result.exit_code == 0
        _, kwargs = mock_opt.call_args
        assert kwargs["model"] == "llama-custom"


class TestVersionFlag:
    def test_version_output(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        assert "0.1.0" in result.output
