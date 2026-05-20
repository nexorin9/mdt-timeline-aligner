"""测试正则依赖抽取降级模块"""
import re
import pytest
from src.engine.regex_extractor import (
    extract_dependency_mention_regex,
    extract_all_dependencies,
    get_dependency_target,
    DEPENDENCY_PATTERNS,
)


class TestExtractDependencyMentionRegex:
    """测试 extract_dependency_mention_regex 函数"""

    def test_pattern_待意见(self):
        """测试「待XX意见」模式"""
        text = "请心内科待消化科意见后综合评估"
        result = extract_dependency_mention_regex(text)
        assert result == "待消化科意见"

    def test_pattern_等确认(self):
        """测试「等XX确认」模式"""
        text = "请等呼吸科确认后再出院"
        result = extract_dependency_mention_regex(text)
        assert result == "等呼吸科确认"

    def test_pattern_等回复(self):
        """测试「等XX回复」模式"""
        text = "请等神经内科回复后再决定"
        result = extract_dependency_mention_regex(text)
        assert result == "等神经内科回复"

    def test_pattern_需会签(self):
        """测试「需XX会签」模式"""
        text = "该方案需财务科会签"
        result = extract_dependency_mention_regex(text)
        assert result == "需财务科会签"

    def test_pattern_等审批(self):
        """测试「等XX审批」模式"""
        text = "等医务处审批后执行"
        result = extract_dependency_mention_regex(text)
        assert result == "等医务处审批"

    def test_pattern_待回复(self):
        """测试「待XX回复」模式"""
        text = "请待放射科回复确定检查方案"
        result = extract_dependency_mention_regex(text)
        assert result == "待放射科回复"

    def test_pattern_需确认(self):
        """测试「需XX确认」模式"""
        text = "需麻醉科确认手术时间"
        result = extract_dependency_mention_regex(text)
        assert result == "需麻醉科确认"

    def test_pattern_待审核(self):
        """测试「待XX审核」模式"""
        text = "病历待医务处审核后归档"
        result = extract_dependency_mention_regex(text)
        assert result == "待医务处审核"

    def test_pattern_需批准(self):
        """测试「需XX批准」模式"""
        text = "特殊用药需药剂科批准"
        result = extract_dependency_mention_regex(text)
        assert result == "需药剂科批准"

    def test_no_match(self):
        """测试无匹配情况"""
        text = "患者目前病情稳定，继续当前治疗方案"
        result = extract_dependency_mention_regex(text)
        assert result is None

    def test_empty_text(self):
        """测试空文本"""
        result = extract_dependency_mention_regex("")
        assert result is None

    def test_none_text(self):
        """测试 None 输入"""
        result = extract_dependency_mention_regex(None)
        assert result is None

    def test_returns_first_match(self):
        """测试返回文本中最早的匹配"""
        text = "等内科意见，请等外科确认后再处理"
        result = extract_dependency_mention_regex(text)
        # 第一个匹配是 "等内科意见"
        assert result == "等内科意见"


class TestExtractAllDependencies:
    """测试 extract_all_dependencies 函数"""

    def test_extract_multiple(self):
        """测试抽取多个依赖关系"""
        text = "等内科意见，请等外科确认后再处理"
        results = extract_all_dependencies(text)
        assert "等内科意见" in results
        assert "等外科确认" in results

    def test_extract_single(self):
        """测试单个依赖关系"""
        text = "请心内科待消化科意见后综合评估"
        results = extract_all_dependencies(text)
        assert len(results) == 1
        assert results[0] == "待消化科意见"

    def test_no_dependencies(self):
        """测试无依赖关系"""
        text = "患者目前病情稳定"
        results = extract_all_dependencies(text)
        assert len(results) == 0

    def test_empty_text(self):
        """测试空文本"""
        results = extract_all_dependencies("")
        assert results == []


class TestGetDependencyTarget:
    """测试 get_dependency_target 函数"""

    def test_target_待意见(self):
        """测试从「待XX意见」提取目标"""
        result = get_dependency_target("待消化科意见")
        assert result == "消化科"

    def test_target_等确认(self):
        """测试从「等XX确认」提取目标"""
        result = get_dependency_target("等呼吸科确认")
        assert result == "呼吸科"

    def test_target_需会签(self):
        """测试从「需XX会签」提取目标"""
        result = get_dependency_target("需财务科会签")
        assert result == "财务科"

    def test_target_需审批(self):
        """测试从「需XX审批」提取目标"""
        result = get_dependency_target("需医务处审批")
        assert result == "医务处"

    def test_target_invalid(self):
        """测试无效输入"""
        result = get_dependency_target("")
        assert result is None

    def test_target_none(self):
        """测试 None 输入"""
        result = get_dependency_target(None)
        assert result is None


class TestDependencyPatterns:
    """测试正则模式列表"""

    def test_at_least_five_patterns(self):
        """验证至少有5种依赖表述模式"""
        assert len(DEPENDENCY_PATTERNS) >= 5

    def test_patterns_are_compiled(self):
        """验证所有模式都是已编译的正则对象"""
        for pattern in DEPENDENCY_PATTERNS:
            assert isinstance(pattern, type(re.compile("")))