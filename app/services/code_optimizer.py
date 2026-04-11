"""Code optimisation orchestration service.

Single responsibility: coordinate the prompt builder, the Groq client,
and the response parser to produce an ``OptimizationResult``.  File I/O
and response parsing live in their own modules.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.prompts.solid_cot import build_prompt
from app.clients.groq_client import chat_completion
from app.services.response_parser import extract_code_block, extract_analysis


@dataclass
class OptimizationResult:
    """Container for all artefacts produced by a single optimisation run.

    Attributes:
        full_response: The raw LLM reply including COT reasoning.
        optimised_code: Refactored source code extracted from the response.
        analysis_markdown: Structured Markdown report of SOLID violations,
            suggestions, and docstring change annotations.
    """

    full_response: str
    optimised_code: str
    analysis_markdown: str


def optimize(
    source_code: str,
    filename: str,
    *,
    model: str | None = None,
    stream: bool = False,
) -> OptimizationResult:
    """Run a SOLID COT analysis and return all artefacts.

    Args:
        source_code: Raw contents of the file to optimise.
        filename: Original filename (used for language detection).
        model: Optional Groq model override.
        stream: When True, tokens are printed to stdout in real time.

    Returns:
        An ``OptimizationResult`` containing the full response, the
        extracted optimised code, and a structured analysis report.
    """
    messages = build_prompt(source_code, filename)
    full_response = chat_completion(messages, model=model, stream=stream)
    code = extract_code_block(full_response)
    analysis = extract_analysis(full_response, filename)
    return OptimizationResult(
        full_response=full_response,
        optimised_code=code,
        analysis_markdown=analysis,
    )
