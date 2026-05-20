"""LLM 依赖关系抽取模块

使用 LLM 从会诊记录内容中抽取依赖关系描述。
"""
from typing import Optional
import json

from .llm_client import LLMClient


def extract_dependency_mention_llm(
    content: str,
    client: Optional[LLMClient] = None,
    use_mock: bool = False
) -> Optional[str]:
    """使用 LLM 从 record_content 中抽取 dependency_mention

    Args:
        content: 会诊记录内容
        client: LLMClient 实例，默认新建
        use_mock: 是否强制使用 mock（不调用真实 API）

    Returns:
        dependency_mention 字符串（如"待XX科意见"），若无则返回 None
    """
    if not content or not content.strip():
        return None

    if client is None:
        client = LLMClient()

    prompt = f"""从以下会诊记录内容中，提取任何表示"等待其他科室意见或确认"的依赖关系描述。

只返回依赖关系描述（如"待XX科意见"、"等XX科确认"等），如果没有找到依赖关系，返回空字符串。

会诊记录内容：
{content}
"""
    response = client.call(prompt)
    if not response or response.strip() == "":
        return None

    # 解析 mock 格式
    if "mock_dependency" in response:
        try:
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                data = json.loads(response[start:end])
                return f"待{data.get('dept', '')}意见：{data.get('reason', '')}"
        except Exception:
            pass
        return None

    # 清理响应
    response = response.strip()
    if response == "" or response.lower() == "none" or response.lower() == "无":
        return None

    return response


def extract_dependency_mention_with_fallback(
    content: str,
    client: Optional[LLMClient] = None,
    use_regex_fallback: bool = True
) -> Optional[str]:
    """优先尝试 LLM 抽取，失败时降级到正则

    Args:
        content: 会诊记录内容
        client: LLMClient 实例
        use_regex_fallback: LLM 失败时是否使用正则降级

    Returns:
        dependency_mention 字符串或 None
    """
    from .regex_extractor import extract_dependency_mention_regex

    # 尝试 LLM
    result = extract_dependency_mention_llm(content, client)
    if result is not None:
        return result

    # 降级到正则
    if use_regex_fallback:
        return extract_dependency_mention_regex(content)

    return None