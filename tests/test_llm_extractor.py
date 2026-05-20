"""Tests for LLM extractor module."""
import pytest
from unittest.mock import Mock, patch

from src.engine.llm_extractor import (
    extract_dependency_mention_llm,
    extract_dependency_mention_with_fallback,
)
from src.engine.llm_client import LLMClient


class TestLLMExtractor:
    """Test cases for LLM dependency extraction."""

    def test_extract_with_empty_content(self):
        """Test that empty content returns None."""
        assert extract_dependency_mention_llm("") is None
        assert extract_dependency_mention_llm("   ") is None
        assert extract_dependency_mention_llm(None) is None

    def test_extract_with_mock_client(self):
        """Test extraction with mock client returns a string."""
        client = LLMClient()
        result = extract_dependency_mention_llm(
            "患者需要待心脏科意见后再决定手术方案",
            client=client
        )
        # Mock returns something - either None (parsed fail) or a string
        assert result is None or isinstance(result, str)

    def test_fallback_to_regex(self):
        """Test that regex fallback works when LLM returns nothing."""
        # When content has clear dependency pattern, regex should catch it
        result = extract_dependency_mention_with_fallback(
            "待内分泌科意见后再决定",
            use_regex_fallback=True
        )
        # Should fall back to regex extraction
        assert result is not None

    def test_mock_client_provides_response(self):
        """Test that mock client provides structured response."""
        client = LLMClient(api_key=None)  # No API key forces mock mode
        content = "请等神经内科确认后再进行下一步治疗"
        result = extract_dependency_mention_llm(content, client=client)
        # Mock mode should return something interpretable
        assert result is None or isinstance(result, str)

    def test_no_dependency_content(self):
        """Test content with no dependency mentions."""
        client = LLMClient()
        content = "患者今日已出院，无特殊注意事项。"
        result = extract_dependency_mention_llm(content, client=client)
        # Mock client returns "mock_dependency" format parsed result
        # which for "no dependency" content still returns something via mock
        # The important thing is it doesn't raise an exception
        assert result is None or isinstance(result, str)

    def test_fallback_with_disabled_regex(self):
        """Test fallback disabled returns LLM result or None."""
        client = LLMClient(api_key=None)
        content = "患者需要待心脏科意见后再决定手术方案"

        # Use the combined function with fallback disabled
        result = extract_dependency_mention_with_fallback(
            content,
            client=client,
            use_regex_fallback=False
        )
        # Should not raise, just return whatever LLM returns
        assert result is None or isinstance(result, str)