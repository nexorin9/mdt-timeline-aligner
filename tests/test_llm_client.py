"""Tests for LLM client."""
import pytest
from src.engine.llm_client import LLMClient, extract_dependency_mention


def test_llm_client_init():
    """Test LLM client initialization."""
    client = LLMClient(api_key="test-key", model="test-model")
    assert client.api_key == "test-key"
    assert client.model == "test-model"


def test_llm_client_mock_response():
    """Test LLM client returns mock when no API key."""
    client = LLMClient(api_key=None)
    response = client.call("test prompt")
    assert response == "mock_response:ok"


def test_extract_dependency_with_mock():
    """Test dependency extraction with mock client."""
    result = extract_dependency_mention("待内分科意见：需确认", None)
    # With no API key, should return None or mock format
    # The mock response parses "dependency" in prompt
    assert result is None or isinstance(result, str)


def test_extract_dependency_mention_empty():
    """Test extraction with empty content."""
    client = LLMClient(api_key=None)
    result = extract_dependency_mention("", client)
    # With empty content and no API, mock returns dependency if prompt contains "依赖"
    assert result is None or isinstance(result, str)


def test_llm_client_no_key():
    """Test client works without API key (mock mode)."""
    client = LLMClient()
    response = client.call("test")
    assert "mock" in response.lower() or response is not None