"""Input validation and sanitisation service.

Defends against prompt injection attacks by validating file inputs and
neutralising dangerous patterns before they reach the LLM prompt.

Threat model
------------
The source code supplied by the user is embedded inside a Markdown fenced
code block in the prompt.  An attacker can exploit this by:

1. **Fence-breaking** — inserting triple backticks to close the code fence
   early and inject free-form instructions.
2. **Role injection** — embedding fake ``system:`` or ``assistant:``
   prefixes to override the system prompt.
3. **Instruction override** — phrases like "ignore all previous
   instructions" that attempt to hijack the LLM.
4. **Non-code payloads** — binary files, extremely large files, or files
   with no recognisable code extension.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from config.settings import MAX_FILE_SIZE_KB


ALLOWED_EXTENSIONS: set[str] = {
    ".py", ".js", ".ts", ".tsx", ".jsx",
    ".java", ".rb", ".go", ".rs",
    ".cpp", ".c", ".h", ".hpp",
    ".cs", ".php", ".swift", ".kt",
    ".scala", ".ex", ".exs", ".lua",
    ".sh", ".bash", ".zsh",
    ".html", ".css", ".scss", ".vue", ".svelte",
}

_INJECTION_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"ignore\s+(all\s+)?(previous|above|prior)\s+(instructions|prompts|context)", re.IGNORECASE),
        "instruction override attempt",
    ),
    (
        re.compile(r"(you\s+are\s+now|act\s+as\s+if|pretend\s+(you\s+are|to\s+be))", re.IGNORECASE),
        "role reassignment attempt",
    ),
    (
        re.compile(r"^(system|assistant)\s*:", re.IGNORECASE | re.MULTILINE),
        "fake role prefix",
    ),
    (
        re.compile(r"do\s+not\s+follow\s+(the\s+)?(system|original)\s+(prompt|instructions)", re.IGNORECASE),
        "instruction negation attempt",
    ),
    (
        re.compile(r"disregard\s+(all\s+)?(prior|previous|above)", re.IGNORECASE),
        "disregard directive",
    ),
    (
        re.compile(r"new\s+instructions?\s*:", re.IGNORECASE),
        "injected instruction block",
    ),
]

_FENCE_PATTERN = re.compile(r"^`{3,}", re.MULTILINE)

_NULL_BYTE_PATTERN = re.compile(r"\x00")


@dataclass
class ValidationReport:
    """Result of input validation.

    Attributes:
        is_valid: ``True`` when the input passed all checks.
        sanitised_code: The (possibly modified) source code safe for
            embedding in the prompt.  Only meaningful when ``is_valid``
            is ``True``.
        warnings: Non-fatal issues detected during validation.  The
            input may still be processed but the user is informed.
        errors: Fatal issues that prevent processing.
    """

    is_valid: bool
    sanitised_code: str = ""
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def validate_and_sanitise(source_code: str, filepath: str) -> ValidationReport:
    """Run all validation checks and return a report.

    Args:
        source_code: Raw contents read from the file.
        filepath: Path to the source file (used for extension and size
            checks).

    Returns:
        A ``ValidationReport`` with the sanitised code or error details.
    """
    errors: list[str] = []
    warnings: list[str] = []

    _check_extension(filepath, errors)
    _check_file_size(source_code, errors)
    _check_binary_content(source_code, errors)

    if errors:
        return ValidationReport(is_valid=False, errors=errors)

    sanitised = source_code
    sanitised = _neutralise_fence_breaks(sanitised, warnings)
    _detect_injection_patterns(sanitised, warnings)

    return ValidationReport(
        is_valid=True,
        sanitised_code=sanitised,
        warnings=warnings,
    )


def _check_extension(filepath: str, errors: list[str]) -> None:
    """Reject files whose extension is not in the allow-list.

    Args:
        filepath: Path to validate.
        errors: Accumulator for error messages.
    """
    ext = Path(filepath).suffix.lower()
    if not ext:
        errors.append(
            f"File has no extension. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )
    elif ext not in ALLOWED_EXTENSIONS:
        errors.append(
            f"Extension '{ext}' is not allowed. "
            f"Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )


def _check_file_size(source_code: str, errors: list[str]) -> None:
    """Reject files that exceed the configured size limit.

    Args:
        source_code: File contents to measure.
        errors: Accumulator for error messages.
    """
    size_kb = len(source_code.encode("utf-8")) / 1024
    if size_kb > MAX_FILE_SIZE_KB:
        errors.append(
            f"File is {size_kb:.1f} KB, which exceeds the "
            f"{MAX_FILE_SIZE_KB} KB limit."
        )


def _check_binary_content(source_code: str, errors: list[str]) -> None:
    """Reject files that contain null bytes (likely binary).

    Args:
        source_code: File contents to inspect.
        errors: Accumulator for error messages.
    """
    if _NULL_BYTE_PATTERN.search(source_code):
        errors.append("File appears to be binary (contains null bytes).")


def _neutralise_fence_breaks(source_code: str, warnings: list[str]) -> str:
    """Escape triple-backtick sequences that would break out of the prompt's code fence.

    Replaces each backtick in a run of 3+ backticks with a zero-width
    space so the text renders visually identical but cannot close the
    Markdown fence.

    Args:
        source_code: Code to sanitise.
        warnings: Accumulator for warning messages.

    Returns:
        The sanitised source code.
    """
    if _FENCE_PATTERN.search(source_code):
        warnings.append(
            "Triple-backtick sequences detected and neutralised "
            "(potential code-fence escape)."
        )
        source_code = _FENCE_PATTERN.sub(
            lambda m: m.group(0).replace("`", "`\u200b"),
            source_code,
        )
    return source_code


def _detect_injection_patterns(source_code: str, warnings: list[str]) -> None:
    """Scan for known prompt-injection phrases and warn the user.

    Does not block processing — legitimate code (e.g. test suites for
    LLM security) may contain these strings intentionally.

    Args:
        source_code: Code to scan.
        warnings: Accumulator for warning messages.
    """
    for pattern, label in _INJECTION_PATTERNS:
        match = pattern.search(source_code)
        if match:
            line_no = source_code[: match.start()].count("\n") + 1
            warnings.append(
                f"Possible prompt injection ({label}) near line {line_no}: "
                f"'{match.group().strip()}'"
            )
