"""冲突分类器测试"""
import pytest
from src.engine.conflict_classifier import (
    ConflictType,
    Conflict,
    CycleConflict,
    ReverseConflict,
    ConflictClassifier,
    classify_conflicts,
    has_any_conflict
)
from src.engine.topology_sorter import TopoSortResult
from src.engine.reverse_detector import ReversePair


class TestCycleConflict:
    def test_basic_cycle_conflict(self):
        """测试基本环冲突"""
        conflict = CycleConflict(
            cycle_nodes=["心内科", "呼吸科", "ICU"],
            cycle_path=["心内科", "呼吸科", "ICU", "心内科"]
        )
        assert conflict.conflict_type == ConflictType.CYCLE
        assert set(conflict.involved_depts) == {"心内科", "呼吸科", "ICU"}
        assert "循环依赖" in conflict.description

    def test_cycle_conflict_no_path(self):
        """测试无路径的环冲突"""
        conflict = CycleConflict(
            cycle_nodes=["A", "B"],
            cycle_path=[]
        )
        assert conflict.conflict_type == ConflictType.CYCLE
        assert "A" in conflict.involved_depts
        assert "B" in conflict.involved_depts

    def test_cycle_conflict_to_dict(self):
        """测试环冲突转字典"""
        conflict = CycleConflict(
            cycle_nodes=["心内科"],
            cycle_path=["心内科"]
        )
        d = conflict.to_dict()
        assert d["type"] == "cycle"
        assert "心内科" in d["involved_depts"]


class TestReverseConflict:
    def test_basic_reverse_conflict(self):
        """测试基本逆序冲突"""
        reverse_pair = ReversePair(
            source_dept="急诊科",
            target_dept="心内科",
            source_time="2025-01-15T14:00:00",
            target_time="2025-01-15T10:00:00",
            source_record_content="待心内科意见",
            target_record_content="心内科回复",
            time_diff_hours=4.0,
            raw_mention="待心内科意见"
        )
        conflict = ReverseConflict(reverse_pair)
        assert conflict.conflict_type == ConflictType.REVERSE
        assert conflict.source_dept == "急诊科"
        assert conflict.target_dept == "心内科"
        assert conflict.time_diff_hours == 4.0
        assert "时间顺序冲突" in conflict.description
        assert "急诊科" in conflict.description
        assert "心内科" in conflict.description

    def test_reverse_conflict_to_dict(self):
        """测试逆序冲突转字典"""
        reverse_pair = ReversePair(
            source_dept="A",
            target_dept="B",
            source_time="2025-01-15T14:00:00",
            target_time="2025-01-15T10:00:00",
            source_record_content="",
            target_record_content="",
            time_diff_hours=4.0,
            raw_mention="待B意见"
        )
        conflict = ReverseConflict(reverse_pair)
        d = conflict.to_dict()
        assert d["type"] == "reverse"
        assert "A" in d["involved_depts"]
        assert "B" in d["involved_depts"]


class TestConflictClassifier:
    def test_classify_with_cycle_only(self):
        """测试仅环冲突的分类"""
        topo_result = TopoSortResult(
            sorted_depts=["心内科"],
            has_cycle=True,
            cycle_nodes=["心内科", "呼吸科"],
            in_degree={"心内科": 1, "呼吸科": 1}
        )
        reverse_pairs = []

        classifier = ConflictClassifier(topo_result, reverse_pairs)
        conflicts = classifier.classify()

        assert len(conflicts) == 1
        assert conflicts[0].conflict_type == ConflictType.CYCLE

    def test_classify_with_reverse_only(self):
        """测试仅逆序冲突的分类"""
        topo_result = TopoSortResult(
            sorted_depts=["心内科", "呼吸科", "急诊科"],
            has_cycle=False,
            cycle_nodes=[],
            in_degree={"心内科": 0, "呼吸科": 1, "急诊科": 1}
        )

        reverse_pair = ReversePair(
            source_dept="急诊科",
            target_dept="心内科",
            source_time="2025-01-15T14:00:00",
            target_time="2025-01-15T10:00:00",
            source_record_content="",
            target_record_content="",
            time_diff_hours=4.0,
            raw_mention="待心内科意见"
        )
        reverse_pairs = [reverse_pair]

        classifier = ConflictClassifier(topo_result, reverse_pairs)
        conflicts = classifier.classify()

        assert len(conflicts) == 1
        assert conflicts[0].conflict_type == ConflictType.REVERSE

    def test_classify_with_both_conflicts(self):
        """测试同时存在环和逆序冲突的分类"""
        topo_result = TopoSortResult(
            sorted_depts=["心内科"],
            has_cycle=True,
            cycle_nodes=["心内科", "呼吸科"],
            in_degree={"心内科": 1, "呼吸科": 1}
        )

        reverse_pair = ReversePair(
            source_dept="急诊科",
            target_dept="ICU",
            source_time="2025-01-15T14:00:00",
            target_time="2025-01-15T10:00:00",
            source_record_content="",
            target_record_content="",
            time_diff_hours=4.0,
            raw_mention="待ICU确认"
        )
        reverse_pairs = [reverse_pair]

        classifier = ConflictClassifier(topo_result, reverse_pairs)
        conflicts = classifier.classify()

        assert len(conflicts) == 2
        conflict_types = {c.conflict_type for c in conflicts}
        assert ConflictType.CYCLE in conflict_types
        assert ConflictType.REVERSE in conflict_types

    def test_has_conflicts(self):
        """测试冲突存在性检测"""
        topo_result = TopoSortResult(
            sorted_depts=["心内科"],
            has_cycle=True,
            cycle_nodes=["心内科"],
            in_degree={"心内科": 1}
        )
        reverse_pairs = []

        classifier = ConflictClassifier(topo_result, reverse_pairs)
        assert classifier.has_conflicts() is True

    def test_no_conflicts(self):
        """测试无冲突场景"""
        topo_result = TopoSortResult(
            sorted_depts=["心内科", "呼吸科", "急诊科"],
            has_cycle=False,
            cycle_nodes=[],
            in_degree={"心内科": 0, "呼吸科": 1, "急诊科": 1}
        )
        reverse_pairs = []

        classifier = ConflictClassifier(topo_result, reverse_pairs)
        assert classifier.has_conflicts() is False
        assert len(classifier.classify()) == 0

    def test_get_conflict_summary(self):
        """测试冲突摘要生成"""
        topo_result = TopoSortResult(
            sorted_depts=["心内科"],
            has_cycle=True,
            cycle_nodes=["心内科", "呼吸科"],
            in_degree={"心内科": 1, "呼吸科": 1}
        )

        reverse_pair = ReversePair(
            source_dept="急诊科",
            target_dept="心内科",
            source_time="2025-01-15T14:00:00",
            target_time="2025-01-15T10:00:00",
            source_record_content="",
            target_record_content="",
            time_diff_hours=4.0,
            raw_mention="待心内科意见"
        )
        reverse_pairs = [reverse_pair]

        classifier = ConflictClassifier(topo_result, reverse_pairs)
        summary = classifier.get_conflict_summary()

        assert summary["total_count"] == 2
        assert summary["cycle_conflict_count"] == 1
        assert summary["reverse_conflict_count"] == 1
        assert "心内科" in summary["involved_depts"]
        assert "呼吸科" in summary["involved_depts"]
        assert "急诊科" in summary["involved_depts"]


class TestModuleFunctions:
    def test_classify_conflicts_function(self):
        """测试模块级 classify_conflicts 函数"""
        topo_result = TopoSortResult(
            sorted_depts=[],
            has_cycle=True,
            cycle_nodes=["A", "B"],
            in_degree={"A": 1, "B": 1}
        )
        reverse_pairs = []

        conflicts = classify_conflicts(topo_result, reverse_pairs)
        assert len(conflicts) == 1
        assert conflicts[0].conflict_type == ConflictType.CYCLE

    def test_has_any_conflict_function(self):
        """测试模块级 has_any_conflict 函数"""
        topo_result = TopoSortResult(
            sorted_depts=["A", "B"],
            has_cycle=False,
            cycle_nodes=[],
            in_degree={"A": 0, "B": 1}
        )
        reverse_pairs = []

        assert has_any_conflict(topo_result, reverse_pairs) is False