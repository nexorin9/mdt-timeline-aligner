"""正则依赖抽取降级模块

当 LLM 不可用时，使用正则表达式抽取依赖关系。
"""
import re
from typing import Optional


# 中文依赖关系关键词正则模式（至少5种）
# 使用非贪婪匹配，避免目标名吞掉动作词
# 注意：等系列模式不带 \b，因为中文不断字边界
# 修改：支持多种前导词（待/等/需），支持更多依赖表述
DEPENDENCY_PATTERNS = [
    # 待XX意见 / 等XX意见 / 需XX意见
    re.compile(r'(?:待|等|需)\s*([\u4e00-\u9fa5]{2,4})(?:初步)?\s*(?:意见|回复|确认|会签|审批|审核|批准)'),
    # 等XX确认 / 待XX确认 / 需XX确认
    re.compile(r'(?:待|等|需)\s*([\u4e00-\u9fa5]{2,4})(?:初步)?\s*(?:确认)'),
    # 等XX回复 / 待XX回复 / 需XX回复
    re.compile(r'(?:待|等|需)\s*([\u4e00-\u9fa5]{2,4})(?:初步)?\s*(?:回复)'),
    # 需XX会签
    re.compile(r'(?:待|等|需)\s*([\u4e00-\u9fa5]{2,4})\s*(?:会签)'),
    # 等XX审批 / 待XX审批
    re.compile(r'(?:待|等)\s*([\u4e00-\u9fa5]{2,4})\s*(?:审批)'),
    # 待XX审核 / 需XX审核
    re.compile(r'(?:待|需)\s*([\u4e00-\u9fa5]{2,4})\s*(?:审核)'),
    # 需XX批准
    re.compile(r'需\s*([\u4e00-\u9fa5]{2,4})\s*(?:批准)'),
    # 等XX会诊结果 / 待XX会诊结果 / 需XX会诊结果
    re.compile(r'(?:待|等|需)\s*([\u4e00-\u9fa5]{2,4})\s*(?:会诊结果)'),
    # 需XX意见
    re.compile(r'需\s*([\u4e00-\u9fa5]{2,4})\s*(?:意见)'),
    # 需待XX先 / 需待XX后（复杂依赖表述）- 捕获科室名而非整句话
    re.compile(r'需待\s*([\u4e00-\u9fa5]{2,4})(?:初步)?\s*(?:意见)?\s*(?:先|后)'),
    # 等XX补充资料 / 待XX补充资料 / 需XX补充资料
    re.compile(r'(?:待|等|需)\s*([\u4e00-\u9fa5]{2,4})\s*(?:补充资料)'),
    # 等XX补充 / 待XX补充 / 需XX补充
    re.compile(r'(?:待|等|需)\s*([\u4e00-\u9fa5]{2,4})\s*(?:补充)(?![资料])'),
]


def extract_dependency_mention_regex(text: str) -> Optional[str]:
    """使用正则表达式从文本中抽取依赖关系

    Args:
        text: 会诊记录内容

    Returns:
        依赖关系描述字符串，如 "等XX意见"，若无匹配返回 None
    """
    if not text:
        return None

    # 按文本顺序遍历，找到第一个匹配
    matches = []
    for pattern in DEPENDENCY_PATTERNS:
        match = pattern.search(text)
        if match:
            # 记录匹配位置、完整匹配字符串和捕获组
            matches.append((match.start(), match.group(0), match.group(1) if match.lastindex else None))

    if not matches:
        return None

    # 返回文本中最早的匹配
    matches.sort(key=lambda x: x[0])
    return matches[0][1]


def extract_department_name(text: str) -> Optional[str]:
    """使用正则表达式从文本中抽取目标科室名称（直接捕获，无需后处理）

    Args:
        text: 会诊记录内容

    Returns:
        目标科室名称，如 "XX"，若无匹配返回 None
    """
    if not text:
        return None

    # 按文本顺序遍历，找到第一个匹配
    matches = []
    for pattern in DEPENDENCY_PATTERNS:
        match = pattern.search(text)
        if match:
            if match.lastindex:
                capture = match.group(1)
                # 过滤掉以动作词开头的捕获（这些是错误捕获）
                if capture and not capture.startswith(('等', '待', '需')):
                    matches.append((match.start(), capture))

    if not matches:
        return None

    # 返回文本中最早的匹配（按位置排序）
    matches.sort(key=lambda x: x[0])
    return matches[0][1]


def extract_all_dependencies(text: str) -> list[str]:
    """抽取文本中所有依赖关系

    Args:
        text: 会诊记录内容

    Returns:
        所有匹配到的依赖关系列表
    """
    if not text:
        return []

    results = []
    for pattern in DEPENDENCY_PATTERNS:
        for match in pattern.finditer(text):
            results.append(match.group(0))

    # 去重并保持顺序
    seen = set()
    unique_results = []
    for item in results:
        if item not in seen:
            seen.add(item)
            unique_results.append(item)

    return unique_results


def get_dependency_target(dep_str: str) -> Optional[str]:
    """从依赖关系字符串中提取目标科室/角色名

    Args:
        dep_str: 依赖关系字符串，如 "等XX意见" 或 "待XX意见" 或 "需待XX先"

    Returns:
        目标名称，如 "XX"，若无提取返回 None
    """
    if not dep_str:
        return None

    # 动作词列表（用于识别后缀，按长度降序排列避免部分匹配）
    action_words = sorted(['意见', '回复', '确认', '会签', '审批', '审核', '批准', '会诊结果', '先', '后'], key=len, reverse=True)

    # 遍历动作词列表，找到最长的后缀匹配
    for action in action_words:
        if dep_str.endswith(action):
            # 提取前缀部分（去掉动作词）
            prefix = dep_str[:-len(action)]
            # 去掉前导动作词（待/等/需）或组合（需待/待等/等需）
            # 需要同时检查开头和结尾来处理不同的组合情况
            compound_prefixes = ('需待', '待等', '等需', '待', '等', '需')
            while prefix:
                stripped = False
                for prefix_word in compound_prefixes:
                    if prefix.startswith(prefix_word):
                        prefix = prefix[len(prefix_word):].strip()
                        stripped = True
                        break
                    elif prefix.endswith(prefix_word):
                        prefix = prefix[:-len(prefix_word)].strip()
                        stripped = True
                        break
                if not stripped:
                    break
            # 如果成功提取了目标，返回
            if prefix:
                return prefix
            break

    # 备选：按空格和标点分割
    parts = re.split(r'[\s,，、。]+', dep_str)
    if len(parts) >= 2:
        # 第一段是动作前缀词，第二段是目标
        if parts[0] in ('待', '等', '需'):
            return parts[1]

    return None


def get_department_from_dependency(dep_str: str) -> Optional[str]:
    """从依赖关系字符串中提取目标科室（使用动作词匹配）

    这是 get_dependency_target 的别名，保持向后兼容
    """
    return get_dependency_target(dep_str)