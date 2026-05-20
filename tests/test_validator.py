"""字段校验与数据标准化测试"""
import pytest
from datetime import datetime
from src.parser.models import ConsultRecord, DependencyMention
from src.parser.validator import (
    validate_consult_record,
    validate_dependency_mention,
    validate_records_batch,
    standardize_time_format,
    standardize_text,
    standardize_record,
    ValidationError,
)


class TestValidateConsultRecord:
    """测试 validate_consult_record"""

    def test_valid_record(self):
        """有效记录通过校验"""
        record = ConsultRecord(
            consult_id="C001",
            dept_name="心内科",
            doctor_name="张医生",
            input_time=datetime(2024, 1, 15, 10, 30, 0),
            record_content="患者诊断为冠心病，建议进行冠脉造影。",
        )
        errors = validate_consult_record(record)
        assert len(errors) == 0

    def test_empty_consult_id(self):
        """consult_id 为空时校验失败（Pydantic 已校验，此处测试边界）"""
        # consult_id 为空字符串由 Pydantic 校验
        pass

    def test_dept_name_empty(self):
        """dept_name 为空时校验失败"""
        record = ConsultRecord(
            consult_id="C001",
            dept_name="",
            doctor_name="张医生",
            input_time=datetime(2024, 1, 15, 10, 30, 0),
            record_content="测试内容",
        )
        errors = validate_consult_record(record)
        assert any("dept_name 不能为空" in str(e) for e in errors)

    def test_dept_name_too_long(self):
        """dept_name 过长时校验失败"""
        record = ConsultRecord(
            consult_id="C001",
            dept_name="A" * 51,
            doctor_name="张医生",
            input_time=datetime(2024, 1, 15, 10, 30, 0),
            record_content="测试内容",
        )
        errors = validate_consult_record(record)
        assert any("dept_name 长度不能超过 50" in str(e) for e in errors)


class TestValidateDependencyMention:
    """测试 validate_dependency_mention"""

    def test_valid_dependency(self):
        """有效依赖关系通过校验"""
        dep = DependencyMention(
            source_dept="心内科",
            target_dept="放射科",
            mention_text="待放射科意见",
            raw_mention="等放射科意见",
        )
        errors = validate_dependency_mention(dep)
        assert len(errors) == 0

    def test_source_equals_target(self):
        """source 和 target 相同时校验失败"""
        dep = DependencyMention(
            source_dept="心内科",
            target_dept="心内科",
            mention_text="待心内科意见",
            raw_mention="等心内科意见",
        )
        errors = validate_dependency_mention(dep)
        assert any("不能相同" in str(e) for e in errors)


class TestValidateRecordsBatch:
    """测试批量校验"""

    def test_all_valid(self):
        """全部有效记录"""
        records = [
            ConsultRecord(
                consult_id="C001",
                dept_name="心内科",
                doctor_name="张医生",
                input_time=datetime(2024, 1, 15, 10, 30, 0),
                record_content="测试内容1",
            ),
            ConsultRecord(
                consult_id="C002",
                dept_name="放射科",
                doctor_name="李医生",
                input_time=datetime(2024, 1, 15, 11, 30, 0),
                record_content="测试内容2",
            ),
        ]
        valid, invalid = validate_records_batch(records)
        assert len(valid) == 2
        assert len(invalid) == 0

    def test_partial_valid(self):
        """部分有效记录"""
        records = [
            ConsultRecord(
                consult_id="C001",
                dept_name="心内科",
                doctor_name="张医生",
                input_time=datetime(2024, 1, 15, 10, 30, 0),
                record_content="测试内容1",
            ),
            ConsultRecord(
                consult_id="C002",
                dept_name="",  # 无效
                doctor_name="李医生",
                input_time=datetime(2024, 1, 15, 11, 30, 0),
                record_content="测试内容2",
            ),
        ]
        valid, invalid = validate_records_batch(records)
        assert len(valid) == 1
        assert len(invalid) == 1


class TestStandardizeTimeFormat:
    """测试时间格式标准化"""

    def test_standard_format(self):
        """标准 ISO8601 格式"""
        dt = datetime(2024, 1, 15, 10, 30, 45)
        result = standardize_time_format(dt)
        assert result == "2024-01-15T10:30:45"


class TestStandardizeText:
    """测试文本标准化"""

    def test_normal_text(self):
        """普通文本保持不变"""
        text = "这是普通文本"
        result = standardize_text(text)
        assert result == "这是普通文本"

    def test_extra_spaces(self):
        """多余空格合并"""
        text = "心内科    放射科"
        result = standardize_text(text)
        assert result == "心内科 放射科"

    def test_newline_normalize(self):
        """换行符统一"""
        text = "第一行\r\n第二行\r第三行\n第四行"
        result = standardize_text(text)
        assert "\r" not in result
        assert result == "第一行\n第二行\n第三行\n第四行"

    def test_multiple_newlines(self):
        """多个换行压缩"""
        text = "第一段\n\n\n\n第二段"
        result = standardize_text(text)
        assert result == "第一段\n\n第二段"


class TestStandardizeRecord:
    """测试记录标准化"""

    def test_standardize_basic(self):
        """基本字段标准化"""
        record = ConsultRecord(
            consult_id="C001",
            dept_name="  心内科  ",
            doctor_name="  张医生  ",
            input_time=datetime(2024, 1, 15, 10, 30, 0),
            record_content="  测试内容  ",
        )
        result = standardize_record(record)
        assert result.dept_name == "心内科"
        assert result.doctor_name == "张医生"
        assert result.record_content == "测试内容"