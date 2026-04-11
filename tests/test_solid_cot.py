"""Tests for app.prompts.solid_cot."""

from app.prompts.solid_cot import build_prompt, _detect_language, SYSTEM_PROMPT


class TestDetectLanguage:
    def test_python(self):
        assert _detect_language("app.py") == "python"

    def test_javascript(self):
        assert _detect_language("index.js") == "javascript"

    def test_typescript(self):
        assert _detect_language("utils.ts") == "typescript"

    def test_ruby(self):
        assert _detect_language("app.rb") == "ruby"

    def test_java(self):
        assert _detect_language("Main.java") == "java"

    def test_go(self):
        assert _detect_language("main.go") == "go"

    def test_unknown_extension_uses_raw(self):
        assert _detect_language("data.xyz") == "xyz"

    def test_no_extension_returns_text(self):
        assert _detect_language("Makefile") == "text"

    def test_case_insensitive(self):
        assert _detect_language("App.PY") == "python"

    def test_path_with_directories(self):
        assert _detect_language("src/lib/utils.ts") == "typescript"


class TestBuildPrompt:
    def test_returns_two_messages(self):
        messages = build_prompt("code", "app.py")
        assert len(messages) == 2

    def test_system_message_first(self):
        messages = build_prompt("code", "app.py")
        assert messages[0]["role"] == "system"
        assert messages[0]["content"] == SYSTEM_PROMPT

    def test_user_message_second(self):
        messages = build_prompt("code", "app.py")
        assert messages[1]["role"] == "user"

    def test_user_message_contains_source_code(self):
        messages = build_prompt("class Foo: pass", "app.py")
        assert "class Foo: pass" in messages[1]["content"]

    def test_user_message_contains_filename(self):
        messages = build_prompt("code", "my_module.py")
        assert "my_module.py" in messages[1]["content"]

    def test_user_message_contains_language_tag(self):
        messages = build_prompt("code", "app.rb")
        assert "```ruby" in messages[1]["content"]

    def test_system_prompt_contains_security_constraint(self):
        assert "SECURITY CONSTRAINT" in SYSTEM_PROMPT

    def test_all_solid_steps_present(self):
        messages = build_prompt("code", "app.py")
        content = messages[1]["content"]
        assert "Step 1" in content
        assert "Step 2" in content
        assert "Step 3" in content
        assert "Step 4" in content
        assert "Step 5" in content
        assert "Step 6" in content
        assert "Step 7" in content
