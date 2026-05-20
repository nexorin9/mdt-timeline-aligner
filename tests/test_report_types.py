"""冲突报告数据类型测试"""
import pytest
from src.engine.report_types import (
    ConsultInfo,
    ConflictReport,
    create_report_from_conflicts
)
from src.engine.conflict_classifier import Conflict, ConflictType


class TestConsultInfo:
    """测试 ConsultInfo 数据类"""

    def test_consult_info_creation(self):
        """测试创建会诊信息"""
        info = ConsultInfo(
            consult_id="CONSULT_001",
            dept_count=4,
            record_count=6,
            time_range="2024-01-15 09:00 至 2024-01-15 17:00"
        )
        assert info.consult_id == "CONSULT_001"
        assert info.dept_count == 4
        assert info.record_count == 6

    def test_consult_info_to_dict(self):
        """测试转换为字典"""
        info = ConsultInfo(
            consult_id="CONSULT_001",
            dept_count=4,
            record_count=6,
            time_range="2024-01-15 09:00 至 2024-01-15 17:00"
        )
        d = info.to_dict()
        assert d["consult_id"] == "CONSULT_001"
        assert d["dept_count"] == 4


class TestConflictReport:
    """测试 ConflictReport 数据类"""

    def test_empty_report(self):
        """测试空报告"""
        info = ConsultInfo(
            consult_id="CONSULT_001",
            dept_count=4,
            record_count=6,
            time_range="2024-01-15 09:00 至 2024-01-15 17:00"
        )
        report = ConflictReport(consult_info=info)
        assert report.get_summary()["total_conflicts"] == 0
        assert not report.get_summary()["has_conflicts"]

    def test_add_conflict(self):
        """测试添加冲突"""
        info = ConsultInfo(
            consult_id="CONSULT_001",
            dept_count=4,
            record_count=6,
            time_range="2024-01-15 09:00 至 2024-01-15 17:00"
        )
        report = ConflictReport(consult_info=info)

        # 创建模拟冲突对象
        class MockConflict:
            def __init__(self):
                self.conflict_type = ConflictType.CYCLE
                self.involved_depts = ["A", "B"]
                self.description = "测试冲突"

            def to_dict(self):
                return {
                    "type": self.conflict_type.value,
                    "description": self.description,
                    "involved_depts": self.involved_depts
                }

        conflict = MockConflict()
        report.add_conflict(conflict)

        assert len(report.conflicts) == 1
        assert report.get_summary()["total_conflicts"] == 1

    def test_get_summary(self):
        """测试统计摘要"""
        info = ConsultInfo(
            consult_id="CONSULT_001",
            dept_count=4,
            record_count=6,
            time_range="2024-01-15 09:00 至 2024-01-15 17:00"
        )
        report = ConflictReport(consult_info=info)

        class MockCycleConflict:
            def __init__(self):
                self.conflict_type = ConflictType.CYCLE
                self.involved_depts = ["A", "B", "C"]
                self.description = "循环依赖"

            def to_dict(self):
                return {
                    "type": self.conflict_type.value,
                    "description": self.description,
                    "involved_depts": self.involved_depts
                }

        report.add_conflict(MockCycleConflict())

        summary = report.get_summary()
        assert summary["total_conflicts"] == 1
        assert summary["cycle_conflict_count"] == 1
        assert summary["reverse_conflict_count"] == 0
        assert "A" in summary["involved_depts"]
        assert summary["has_conflicts"]

    def test_to_dict(self):
        """测试序列化"""
        info = ConsultInfo(
            consult_id="CONSULT_001",
            dept_count=4,
            record_count=6,
            time_range="2024-01-15 09:00 至 2024-01-15 17:00"
        )
        report = ConflictReport(consult_info=info)
        d = report.to_dict()

        assert "consult_info" in d
        assert "conflicts" in d
        assert "summary" in d
        assert "generated_at" in d
        assert d["consult_info"]["consult_id"] == "CONSULT_001"

    def test_str_representation(self):
        """测试字符串表示"""
        info = ConsultInfo(
            consult_id="CONSULT_001",
            dept_count=4,
            record_count=6,
            time_range="2024-01-15 09:00 至 2024-01-15 17:00"
        )
        report = ConflictReport(consult_info=info)

        # 无冲突时
        assert "未发现时序冲突" in str(report)


class TestCreateReportFromConflicts:
    """测试便捷创建函数"""

    def test_create_report_from_conflicts(self):
        """测试从冲突列表创建报告"""
        class MockConflict:
            def __init__(self):
                self.conflict_type = ConflictType.REVERSE
                self.involved_depts = ["X", "Y"]
                self.description = "逆序冲突"

            def to_dict(self):
                return {
                    "type": self.conflict_type.value,
                    "description": self.description,
                    "involved_depts": self.involved_depts
                }

        conflicts = [MockConflict()]
        report = create_report_from_conflicts(
            consult_id="TEST_001",
            dept_count=2,
            record_count=3,
            time_range="2024-01-15 09:00 至 2024-01-15 12:00",
            conflicts=conflicts
        )

        assert report.consult_info.consult_id == "TEST_001"
        assert len(report.conflicts) == 1