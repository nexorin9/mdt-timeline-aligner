"""测试数据模型"""
import pytest
from datetime import datetime
from src.parser.models import ConsultRecord, DependencyMention


def test_consult_record_valid():
    """测试正常会诊记录"""
    record = ConsultRecord(
        consult_id="C20240001",
        dept_name="<DEPT_A>",
        doctor_name="<DOCTOR_Z>",
        input_time="2024-01-15T10:30:00",
        record_content="建议继续抗感染治疗，待B科意见后决定下一步方案。"
    )
    assert record.consult_id == "C20240001"
    assert record.dept_name == "<DEPT_A>"
    assert isinstance(record.input_time, datetime)


def test_consult_record_with_dependency():
    """测试带依赖关系的会诊记录"""
    dep = DependencyMention(
        source_dept="<DEPT_A>",
        target_dept="<DEPT_B>",
        mention_text="等B科意见",
        raw_mention="待B科意见"
    )
    record = ConsultRecord(
        consult_id="C20240002",
        dept_name="<DEPT_A>",
        doctor_name="<DOCTOR_X>",
        input_time="2024-01-15T11:00:00",
        record_content="待B科意见后综合评估",
        dependency_mention=dep
    )
    assert record.dependency_mention is not None
    assert record.dependency_mention.target_dept == "<DEPT_B>"


def test_consult_record_empty_id_fails():
    """测试空 consult_id 应报错"""
    with pytest.raises(ValueError):
        ConsultRecord(
            consult_id="",
            dept_name="<DEPT_A>",
            doctor_name="<DOCTOR_X>",
            input_time="2024-01-15T10:30:00",
            record_content="test"
        )


def test_consult_record_invalid_time_fails():
    """测试无效时间格式应报错"""
    with pytest.raises(ValueError):
        ConsultRecord(
            consult_id="C20240001",
            dept_name="<DEPT_A>",
            doctor_name="<DOCTOR_X>",
            input_time="not-a-date",
            record_content="test"
        )


def test_consult_record_to_normalized_dict():
    """测试标准化字典输出"""
    record = ConsultRecord(
        consult_id="C20240001",
        dept_name="<DEPT_A>",
        doctor_name="<DOCTOR_Z>",
        input_time="2024-01-15T10:30:00",
        record_content="test content"
    )
    d = record.to_normalized_dict()
    assert d["input_time"] == "2024-01-15T10:30:00"
    assert d["consult_id"] == "C20240001"