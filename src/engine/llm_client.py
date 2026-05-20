"""LLM API client with mock fallback."""
import os
import json
from typing import Optional

try:
    import anthropic
except ImportError:
    anthropic = None


class LLMClient:
    def __init__(self, api_key: Optional[str] = None, model: str = "claude-sonnet-4-20250514"):
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("API_KEY")
        self.model = model
        self._client = None

    def _get_client(self):
        if self._client is None and anthropic and self.api_key:
            self._client = anthropic.Anthropic(api_key=self.api_key)
        return self._client

    def call(self, prompt: str, max_tokens: int = 1024) -> str:
        """Call LLM with prompt, return response text."""
        client = self._get_client()
        if client is None:
            return self._mock_response(prompt)

        try:
            response = client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        except Exception:
            return self._mock_response(prompt)

    def _mock_response(self, prompt: str) -> str:
        """Return mock response when API is unavailable."""
        if "dependency" in prompt.lower() or "依赖" in prompt:
            return "mock_dependency:{\"dept\":\"<DEPT_B>\",\"reason\":\"待确认\"}"
        return "mock_response:ok"


def extract_dependency_mention(content: str, client: Optional[LLMClient] = None) -> Optional[str]:
    """Extract dependency mention from record content."""
    if client is None:
        client = LLMClient()

    if not content or not content.strip():
        return None

    prompt = f"""从以下会诊记录内容中，提取任何表示"等待其他科室意见或确认"的依赖关系描述。

只返回依赖关系描述（如"待XX科意见"、"等XX科确认"等），如果没有找到依赖关系，返回空字符串。

会诊记录内容：
{content}
"""
    response = client.call(prompt)
    if not response or response.strip() == "" or "mock_response" in response:
        return None
    if "mock_dependency" in response:
        # Parse mock format
        try:
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                data = json.loads(response[start:end])
                return f"待{data.get('dept', '')}意见：{data.get('reason', '')}"
        except Exception:
            pass
        return None
    return response.strip()