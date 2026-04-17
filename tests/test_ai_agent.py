import pytest
from unittest.mock import MagicMock, patch
from src.ai_agent import _strip_fences, _normalize_dict, build_llm, ExtractionAgent


class TestStripFences:
    def test_plain_json(self):
        assert _strip_fences('{"a": 1}') == '{"a": 1}'

    def test_with_json_fence(self):
        assert _strip_fences('```json\n{"a": 1}\n```') == '{"a": 1}'

    def test_with_plain_fence(self):
        assert _strip_fences('```\n{"a": 1}\n```') == '{"a": 1}'

    def test_with_whitespace(self):
        assert _strip_fences('  ```json\n  {"a": 1}  \n```  ') == '{"a": 1}'

    def test_case_insensitive(self):
        assert _strip_fences('```JSON\n{"a": 1}\n```') == '{"a": 1}'

    def test_empty_string(self):
        assert _strip_fences('') == ''

    def test_no_fences(self):
        text = '{"category": "Others", "reasoning": "promo"}'
        assert _strip_fences(text) == text


class TestNormalizeDict:
    def test_list_to_comma_string(self):
        d = {"links": ["http://a.com", "http://b.com"]}
        result = _normalize_dict(d)
        assert result["links"] == "http://a.com, http://b.com"

    def test_empty_list_to_none(self):
        d = {"links": []}
        result = _normalize_dict(d)
        assert result["links"] is None

    def test_float_to_string(self):
        d = {"amount": 233.0}
        result = _normalize_dict(d)
        assert result["amount"] == "233.0"

    def test_int_to_string(self):
        d = {"count": 5}
        result = _normalize_dict(d)
        assert result["count"] == "5"

    def test_bool_to_string(self):
        d = {"active": True}
        result = _normalize_dict(d)
        assert result["active"] == "True"

    def test_string_unchanged(self):
        d = {"name": "hello"}
        result = _normalize_dict(d)
        assert result["name"] == "hello"

    def test_none_unchanged(self):
        d = {"field": None}
        result = _normalize_dict(d)
        assert result["field"] is None

    def test_mixed(self):
        d = {"a": [1, 2], "b": 3.14, "c": "ok", "d": None, "e": True}
        result = _normalize_dict(d)
        assert result == {"a": "1, 2", "b": "3.14", "c": "ok", "d": None, "e": "True"}


class TestBuildLlm:
    def test_unknown_provider_raises(self):
        with pytest.raises(ValueError, match="Unknown LLM_PROVIDER"):
            build_llm("invalid_provider")

    @patch("src.ai_agent.ChatGoogleGenerativeAI")
    def test_gemini_provider(self, mock_cls):
        build_llm("gemini", api_key="test-key")
        mock_cls.assert_called_once()

    @patch("src.ai_agent.ChatOpenAI")
    def test_openrouter_provider(self, mock_cls):
        build_llm("openrouter", api_key="test-key")
        mock_cls.assert_called_once()

    @patch("src.ai_agent.ChatOllama")
    def test_ollama_provider(self, mock_cls):
        build_llm("ollama")
        mock_cls.assert_called_once()


class TestExtractionAgentClassify:
    @patch("src.ai_agent.build_llm")
    def test_classify_returns_others_on_error(self, mock_build_llm):
        """When the LLM raises, classify_email should return 'Others' gracefully."""
        mock_llm = MagicMock()
        mock_build_llm.return_value = mock_llm
        # Make the LLM chain raise when invoked
        mock_llm.invoke.side_effect = RuntimeError("LLM down")

        agent = ExtractionAgent(provider="ollama")
        result = agent.classify_email(
            subject="Test", sender="a@b.com",
            date_received="2026-01-01", body="Hello",
        )
        assert result == "Others"

    @patch("src.ai_agent.build_llm")
    def test_uses_function_calling_for_gemini(self, mock_build_llm):
        mock_build_llm.return_value = MagicMock()
        agent = ExtractionAgent(provider="gemini")
        assert agent.use_fc is True

    @patch("src.ai_agent.build_llm")
    def test_uses_json_for_ollama(self, mock_build_llm):
        mock_build_llm.return_value = MagicMock()
        agent = ExtractionAgent(provider="ollama")
        assert agent.use_fc is False

    @patch("src.ai_agent.build_llm")
    def test_truncate_long_body(self, mock_build_llm):
        mock_build_llm.return_value = MagicMock()
        agent = ExtractionAgent(provider="ollama")
        long_body = "x" * 5000
        truncated = agent._truncate(long_body)
        assert len(truncated) < 5000
        assert truncated.endswith("[truncated]")

    @patch("src.ai_agent.build_llm")
    def test_short_body_not_truncated(self, mock_build_llm):
        mock_build_llm.return_value = MagicMock()
        agent = ExtractionAgent(provider="ollama")
        short_body = "Hello world"
        assert agent._truncate(short_body) == short_body
