"""手动输入降级路径测试"""
import pytest
from unittest.mock import patch, MagicMock
from io import StringIO
from datetime import datetime

from src.parser.fallback import (
    ManualInputError,
    standardize_text,
)
from src.parser.models import ConsultRecord, DependencyMention


class TestStandardizeText:
    """测试文本标准化（复用 validator 中的函数）"""

    def test_normalize_whitespace(self):
        """空白标准化"""
        text = "  心内科  放射科  "
        result = standardize_text(text)
        assert result == "心内科 放射科"


class TestManualInputError:
    """测试手动输入异常"""

    def test_error_class_exists(self):
        """异常类存在"""
        err = ManualInputError("test error")
        assert str(err) == "test error"


class TestFallbackInput:
    """测试降级输入功能"""

    @patch("src.parser.fallback.input")
    def test_prompt_consult_id_valid(self, mock_input):
        """输入有效的 consult_id"""
        from src.parser.fallback import prompt_consult_id

        mock_input.return_value = "C001"
        result = prompt_consult_id()
        assert result == "C001"
        mock_input.assert_called_once()

    @patch("src.parser.fallback.input")
    def test_prompt_consult_id_empty_retry(self, mock_input):
        """输入空的 consult_id 后重试"""
        from src.parser.fallback import prompt_consult_id

        mock_input.side_effect = ["", "  ", "C002"]
        result = prompt_consult_id()
        assert result == "C002"
        assert mock_input.call_count == 3

    @patch("src.parser.fallback.input")
    def test_prompt_dept_name(self, mock_input):
        """输入科室名称"""
        from src.parser.fallback import prompt_dept_name

        mock_input.return_value = "心内科"
        result = prompt_dept_name()
        assert result == "心内科"

    @patch("src.parser.fallback.input")
    def test_prompt_doctor_name(self, mock_input):
        """输入医生姓名"""
        from src.parser.fallback import prompt_doctor_name

        mock_input.return_value = "张医生"
        result = prompt_doctor_name()
        assert result == "张医生"

    @patch("src.parser.fallback.input")
    def test_prompt_input_time_valid(self, mock_input):
        """输入有效时间"""
        from src.parser.fallback import prompt_input_time

        mock_input.return_value = "2024-01-15 10:30:00"
        result = prompt_input_time()
        assert result == datetime(2024, 1, 15, 10, 30, 0)

    @patch("src.parser.fallback.input")
    def test_prompt_input_time_iso_format(self, mock_input):
        """输入 ISO 格式时间"""
        from src.parser.fallback import prompt_input_time

        mock_input.return_value = "2024-01-15T10:30:00"
        result = prompt_input_time()
        assert result == datetime(2024, 1, 15, 10, 30, 0)

    @patch("src.parser.fallback.input")
    def test_prompt_record_content(self, mock_input):
        """输入会诊记录"""
        from src.parser.fallback import prompt_record_content

        mock_input.side_effect = ["第一行", "第二行", ""]
        result = prompt_record_content()
        assert result == "第一行\n第二行"

    @patch("src.parser.fallback.input")
    def test_prompt_dependency_mention_yes(self, mock_input):
        """输入依赖关系"""
        from src.parser.fallback import prompt_dependency_mention

        # yes -> yes, then enter details
        mock_input.side_effect = ["y", "心内科", "放射科", "待放射科意见", "等放射科确认"]
        result = prompt_dependency_mention()
        assert result is not None
        assert result.source_dept == "心内科"
        assert result.target_dept == "放射科"
        assert result.mention_text == "待放射科意见"

    @patch("src.parser.fallback.input")
    def test_prompt_dependency_mention_no(self, mock_input):
        """选择无依赖关系"""
        from src.parser.fallback import prompt_dependency_mention

        mock_input.return_value = "n"
        result = prompt_dependency_mention()
        assert result is None

    @patch("src.parser.fallback.input")
    def test_prompt_dependency_mention_full(self, mock_input):
        """输入完整依赖关系"""
        from src.parser.fallback import prompt_dependency_mention

        mock_input.side_effect = ["yes", "心内科", "放射科", "待B科意见", "等B科回复"]
        result = prompt_dependency_mention()
        assert result is not None
        assert isinstance(result, DependencyMention)
        assert result.source_dept == "心内科"
        assert result.target_dept == "放射科"

    @patch("src.parser.fallback.prompt_consult_id")
    @patch("src.parser.fallback.prompt_dept_name")
    @patch("src.parser.fallback.prompt_doctor_name")
    @patch("src.parser.fallback.prompt_input_time")
    @patch("src.parser.fallback.prompt_record_content")
    @patch("src.parser.fallback.prompt_dependency_mention")
    def test_input_single_record(
        self, mock_dep, mock_content, mock_time, mock_doc, mock_dept, mock_id
    ):
        """测试单条记录输入"""
        from src.parser.fallback import input_single_record

        mock_id.return_value = "C001"
        mock_dept.return_value = "心内科"
        mock_doc.return_value = "张医生"
        mock_time.return_value = datetime(2024, 1, 15, 10, 30, 0)
        mock_content.return_value = "测试内容"
        mock_dep.return_value = None

        result = input_single_record()
        assert isinstance(result, ConsultRecord)
        assert result.consult_id == "C001"
        assert result.dept_name == "心内科"
        assert result.doctor_name == "张医生"
        assert result.record_content == "测试内容"
        assert result.dependency_mention is None

    @patch("builtins.input")
    def test_input_multiple_records(self, mock_input):
        """测试多条记录输入（空输入结束）"""
        from src.parser.fallback import input_multiple_records

        # Empty string to end input immediately
        mock_input.return_value = ""
        result = input_multiple_records()
        assert isinstance(result, list)

    @patch("builtins.input")
    def test_load_from_fallback(self, mock_input):
        """测试降级路径入口"""
        from src.parser.fallback import load_from_fallback

        # 空输入结束
        mock_input.return_value = ""
        result = load_from_fallback()
        assert isinstance(result, list)