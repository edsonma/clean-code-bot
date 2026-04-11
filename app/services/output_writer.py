"""Output file-system writer service.

Handles all disk I/O for optimisation results: folder creation, file
copying, and artefact writing.  Output filenames include a timestamp
so that previous results are never overwritten.
"""

from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from app.services.code_optimizer import OptimizationResult


def _timestamp() -> str:
    """Return a filesystem-safe timestamp string for the current moment.

    Returns:
        A string like ``"20260410_231822"`` (YYYYMMDD_HHMMSS).
    """
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def generate_output_dir(input_path: str, base_dir: str = "examples") -> Path:
    """Derive the output folder path for a processed file.

    Args:
        input_path: Path to the original source file.
        base_dir: Parent directory under which the output folder is created.

    Returns:
        A ``Path`` to the output folder (not yet created on disk).

    Examples:
        >>> generate_output_dir("src/order_processing.py")
        PosixPath('examples/order_processing')
    """
    stem = Path(input_path).stem
    return Path(base_dir) / stem


def write_output_folder(
    input_path: str,
    result: OptimizationResult,
    *,
    output_dir: Path | None = None,
) -> tuple[Path, str, str]:
    """Write all optimisation artefacts into a per-file folder.

    Output files are timestamped so successive runs accumulate in the
    same folder without overwriting each other.

    Folder layout::

        examples/order_processing/
        ├── order_processing.py                       # original (before)
        ├── order_processing-solid_20260410_231822.py  # optimised (after)
        └── ANALYSIS_20260410_231822.md                # SOLID report

    Args:
        input_path: Path to the original source file.
        result: The ``OptimizationResult`` produced by the optimiser.
        output_dir: Override the destination folder.  When ``None``, defaults
            to ``examples/<stem>/``.

    Returns:
        A ``(folder, solid_name, analysis_name)`` tuple with the output
        folder path and the timestamped filenames that were written.
    """
    ts = _timestamp()
    src = Path(input_path).resolve()
    folder = (output_dir or generate_output_dir(input_path)).resolve()
    folder.mkdir(parents=True, exist_ok=True)

    dest = folder / src.name
    if dest.resolve() != src:
        shutil.copy2(src, dest)

    solid_name = f"{src.stem}-solid_{ts}{src.suffix}"
    (folder / solid_name).write_text(result.optimised_code + "\n", encoding="utf-8")

    analysis_name = f"ANALYSIS_{ts}.md"
    (folder / analysis_name).write_text(result.analysis_markdown + "\n", encoding="utf-8")

    return folder, solid_name, analysis_name
