"""Tests for app.services.output_writer."""

from pathlib import Path
from unittest.mock import patch

from app.services.code_optimizer import OptimizationResult
from app.services.output_writer import generate_output_dir, write_output_folder


DUMMY_RESULT = OptimizationResult(
    full_response="full response text",
    optimised_code="class Optimised: pass",
    analysis_markdown="# Analysis\n\nSome analysis.",
)


class TestGenerateOutputDir:
    def test_default_base_dir(self):
        result = generate_output_dir("src/order_processing.py")
        assert result == Path("examples/order_processing")

    def test_custom_base_dir(self):
        result = generate_output_dir("lib/app.js", base_dir="output")
        assert result == Path("output/app")

    def test_nested_path(self):
        result = generate_output_dir("a/b/c/utils.ts")
        assert result == Path("examples/utils")


class TestWriteOutputFolder:
    @patch("app.services.output_writer._timestamp", return_value="20260410_120000")
    def test_creates_folder_and_files(self, _mock_ts, tmp_path):
        src = tmp_path / "app.py"
        src.write_text("original code")

        folder, solid_name, analysis_name = write_output_folder(
            str(src), DUMMY_RESULT, output_dir=tmp_path / "out"
        )

        assert folder.exists()
        assert (folder / "app.py").read_text() == "original code"
        assert solid_name == "app-solid_20260410_120000.py"
        assert (folder / solid_name).exists()
        assert "Optimised" in (folder / solid_name).read_text()
        assert analysis_name == "ANALYSIS_20260410_120000.md"
        assert (folder / analysis_name).exists()
        assert "Analysis" in (folder / analysis_name).read_text()

    @patch("app.services.output_writer._timestamp", return_value="20260410_130000")
    def test_skips_copy_when_source_is_in_output_dir(self, _mock_ts, tmp_path):
        out = tmp_path / "example"
        out.mkdir()
        src = out / "app.py"
        src.write_text("original code")

        folder, solid_name, _ = write_output_folder(
            str(src), DUMMY_RESULT, output_dir=out
        )

        assert (folder / "app.py").read_text() == "original code"
        assert (folder / solid_name).exists()

    @patch("app.services.output_writer._timestamp", return_value="20260410_140000")
    def test_timestamp_in_filenames(self, _mock_ts, tmp_path):
        src = tmp_path / "handler.rb"
        src.write_text("ruby code")

        _, solid_name, analysis_name = write_output_folder(
            str(src), DUMMY_RESULT, output_dir=tmp_path / "out"
        )

        assert "20260410_140000" in solid_name
        assert "20260410_140000" in analysis_name

    @patch("app.services.output_writer._timestamp")
    def test_successive_runs_do_not_overwrite(self, mock_ts, tmp_path):
        src = tmp_path / "app.py"
        src.write_text("code")
        out = tmp_path / "out"

        mock_ts.return_value = "20260410_100000"
        write_output_folder(str(src), DUMMY_RESULT, output_dir=out)

        mock_ts.return_value = "20260410_110000"
        write_output_folder(str(src), DUMMY_RESULT, output_dir=out)

        assert (out / "app-solid_20260410_100000.py").exists()
        assert (out / "app-solid_20260410_110000.py").exists()
        assert (out / "ANALYSIS_20260410_100000.md").exists()
        assert (out / "ANALYSIS_20260410_110000.md").exists()
