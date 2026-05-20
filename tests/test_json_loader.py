"""JSON 加载器测试"""
import json
import tempfile
import os
from pathlib import Path
import pytest
from src.parser.json_loader import (
    load_json_file,
    load_consult_records,
    load_json_or_empty,
    FileNotFoundError,
    JSONDecodeError,
    JSONLoadError
)


class TestLoadJsonFile:
    """测试 load_json_file 函数"""

    def test_load_valid_json(self):
        """测试加载有效 JSON 文件"""
        data = [
            {"consult_id": "C001", "dept_name": "内科"},
            {"consult_id": "C002", "dept_name": "外科"}
        ]
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(data, f)
            f.flush()
            temp_path = f.name

        try:
            result = load_json_file(temp_path)
            assert len(result) == 2
            assert result[0]["consult_id"] == "C001"
        finally:
            os.unlink(temp_path)

    def test_file_not_found(self):
        """测试文件不存在"""
        with pytest.raises(FileNotFoundError):
            load_json_file("nonexistent_file.json")

    def test_invalid_json(self):
        """测试无效 JSON 格式"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            f.write("{invalid json}")
            f.flush()
            temp_path = f.name

        try:
            with pytest.raises(JSONDecodeError):
                load_json_file(temp_path)
        finally:
            os.unlink(temp_path)

    def test_root_not_array(self):
        """测试 JSON 根节点不是数组"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump({"key": "value"}, f)
            f.flush()
            temp_path = f.name

        try:
            with pytest.raises(JSONLoadError) as exc_info:
                load_json_file(temp_path)
            assert "根节点必须是数组" in str(exc_info.value)
        finally:
            os.unlink(temp_path)


class TestLoadConsultRecords:
    """测试 load_consult_records 函数"""

    def test_load_valid_records(self):
        """测试加载有效的会诊记录"""
        data = [
            {
                "consult_id": "C001",
                "dept_name": "内科",
                "doctor_name": "张医生",
                "input_time": "2026-05-21T10:00:00",
                "record_content": "患者情况稳定"
            }
        ]
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(data, f)
            f.flush()
            temp_path = f.name

        try:
            records = load_consult_records(temp_path)
            assert len(records) == 1
            assert records[0].consult_id == "C001"
            assert records[0].dept_name == "内科"
        finally:
            os.unlink(temp_path)

    def test_load_multiple_records(self):
        """测试加载多条记录"""
        data = [
            {
                "consult_id": "C001",
                "dept_name": "内科",
                "doctor_name": "张医生",
                "input_time": "2026-05-21T10:00:00",
                "record_content": "患者情况稳定"
            },
            {
                "consult_id": "C002",
                "dept_name": "外科",
                "doctor_name": "李医生",
                "input_time": "2026-05-21T11:00:00",
                "record_content": "建议手术"
            }
        ]
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(data, f)
            f.flush()
            temp_path = f.name

        try:
            records = load_consult_records(temp_path)
            assert len(records) == 2
            assert records[0].consult_id == "C001"
            assert records[1].consult_id == "C002"
        finally:
            os.unlink(temp_path)

    def test_invalid_record_raises_error(self):
        """测试无效记录抛出异常"""
        data = [
            {
                "consult_id": "C001",
                "dept_name": "内科",
                "doctor_name": "张医生",
                "input_time": "2026-05-21T10:00:00",
                "record_content": "患者情况稳定"
            },
            {
                "consult_id": "",  # 无效：consult_id 为空
                "dept_name": "外科",
                "doctor_name": "李医生",
                "input_time": "2026-05-21T11:00:00",
                "record_content": "建议手术"
            }
        ]
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(data, f)
            f.flush()
            temp_path = f.name

        try:
            with pytest.raises(JSONLoadError) as exc_info:
                load_consult_records(temp_path)
            assert "第 2 条记录解析失败" in str(exc_info.value)
        finally:
            os.unlink(temp_path)


class TestLoadJsonOrEmpty:
    """测试 load_json_or_empty 函数"""

    def test_returns_empty_for_missing_file(self):
        """测试文件不存在时返回空列表"""
        result = load_json_or_empty("nonexistent_file.json")
        assert result == []

    def test_returns_empty_for_invalid_json(self):
        """测试无效 JSON 时返回空列表"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            f.write("{invalid}")
            f.flush()
            temp_path = f.name

        try:
            result = load_json_or_empty(temp_path)
            assert result == []
        finally:
            os.unlink(temp_path)

    def test_loads_valid_json(self):
        """测试加载有效 JSON"""
        data = [{"key": "value"}]
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(data, f)
            f.flush()
            temp_path = f.name

        try:
            result = load_json_or_empty(temp_path)
            assert len(result) == 1
            assert result[0]["key"] == "value"
        finally:
            os.unlink(temp_path)