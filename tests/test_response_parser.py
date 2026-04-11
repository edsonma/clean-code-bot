"""Tests for app.services.response_parser."""

from app.services.response_parser import (
    extract_code_block,
    extract_analysis,
    split_into_steps,
)


SAMPLE_RESPONSE = """\
## Step 1 — Understand the code

This is a Python file with a single class.

## Step 2 — Single Responsibility Principle (SRP)

The class does too much.

### Violation

**Offending code:**

```python
class Foo:
    pass
```

## Step 3 — Open/Closed Principle (OCP)

*No OCP violations found.*

## Step 7 — Produce the refactored code

```python
class FooRefactored:
    pass
```
"""


class TestExtractCodeBlock:
    def test_returns_last_code_block(self):
        response = "text\n```python\nfirst\n```\nmore\n```python\nsecond\n```"
        assert extract_code_block(response) == "second"

    def test_returns_single_code_block(self):
        response = "before\n```js\nconst x = 1;\n```\nafter"
        assert extract_code_block(response) == "const x = 1;"

    def test_strips_whitespace(self):
        response = "```python\n  hello  \n```"
        assert extract_code_block(response) == "hello"

    def test_fallback_when_no_fence(self):
        response = "  no code block here  "
        assert extract_code_block(response) == "no code block here"

    def test_empty_response(self):
        assert extract_code_block("") == ""

    def test_language_tag_ignored_in_extraction(self):
        response = "```ruby\nputs 'hi'\n```"
        assert extract_code_block(response) == "puts 'hi'"


class TestExtractAnalysis:
    def test_includes_header_with_filename(self):
        result = extract_analysis("some text", "app.py")
        assert "# SOLID Analysis — `app.py`" in result

    def test_strips_code_blocks(self):
        response = "analysis\n```python\ncode\n```\nmore analysis"
        result = extract_analysis(response, "test.py")
        assert "```" not in result
        assert "analysis" in result
        assert "more analysis" in result

    def test_includes_separator(self):
        result = extract_analysis("body", "f.py")
        assert "---" in result


class TestSplitIntoSteps:
    def test_parses_correct_number_of_steps(self):
        steps = split_into_steps(SAMPLE_RESPONSE)
        assert len(steps) == 4

    def test_step_numbers(self):
        steps = split_into_steps(SAMPLE_RESPONSE)
        assert [s.number for s in steps] == [1, 2, 3, 7]

    def test_step_titles(self):
        steps = split_into_steps(SAMPLE_RESPONSE)
        assert steps[0].title == "Understand the code"
        assert "Single Responsibility" in steps[1].title

    def test_step_body_content(self):
        steps = split_into_steps(SAMPLE_RESPONSE)
        assert "Python file" in steps[0].body
        assert "does too much" in steps[1].body

    def test_returns_empty_list_for_no_headers(self):
        assert split_into_steps("no step headers here") == []

    def test_returns_empty_list_for_empty_string(self):
        assert split_into_steps("") == []

    def test_handles_dash_separator(self):
        response = "## Step 1 - My Title\n\nbody text"
        steps = split_into_steps(response)
        assert len(steps) == 1
        assert steps[0].title == "My Title"

    def test_handles_en_dash_separator(self):
        response = "## Step 1 – My Title\n\nbody text"
        steps = split_into_steps(response)
        assert len(steps) == 1
        assert steps[0].number == 1
