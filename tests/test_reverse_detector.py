"""逆序检测器测试"""
import pytest
from datetime import datetime

from src.engine.reverse_detector import (
    ReverseDetector,
    ReversePair,
    detect_reverse_pairs,
    has_reverse_violation
)
from src.engine.graph_builder import DependencyGraph


class TestReversePair:
    """ReversePair 数据类测试"""

    def test_to_dict(self):
        """测试 to_dict 方法"""
        pair = ReversePair(
            source_dept="心内科",
            target_dept="呼吸科",
            source_time="2025-01-01T10:00:00",
            target_time="2025-01-01T12:00:00",
            source_record_content="等待呼吸科意见",
            target_record_content="呼吸科回复",
            time_diff_hours=2.0,
            raw_mention="待呼吸科意见"
        )
        d = pair.to_dict()
        assert d["source_dept"] == "心内科"
        assert d["target_dept"] == "呼吸科"
        assert d["source_time"] == "2025-01-01T10:00:00"
        assert d["target_time"] == "2025-01-01T12:00:00"
        assert d["time_diff_hours"] == 2.0
        assert d["raw_mention"] == "待呼吸科意见"


class TestReverseDetector:
    """ReverseDetector 逆序检测器测试"""

    def _build_simple_graph(self) -> tuple:
        """构建简单测试图：心内科(10:00) → 呼吸科(12:00)"""
        graph = DependencyGraph()
        records = [
            {
                "dept_name": "心内科",
                "input_time": "2025-01-01T10:00:00",
                "record_content": "<RECORD_A>"
            },
            {
                "dept_name": "呼吸科",
                "input_time": "2025-01-01T12:00:00",
                "record_content": "<RECORD_B>"
            }
        ]
        graph.add_edge("心内科", "呼吸科", "待呼吸科意见", "待呼吸科意见")
        return graph, records

    def test_detect_no_reverse(self):
        """测试无逆序场景：前瞻性等待（等待方比被等待方更早发言）"""
        graph, records = self._build_simple_graph()
        # 心内科(10:00) 说等呼吸科(12:00)
        # 心内科更早发言，呼吸科尚未发言，心内科前瞻性地等待 → 正常
        detector = ReverseDetector(graph, records)
        reverse_pairs = detector.detect_reverse()
        assert len(reverse_pairs) == 0

    def test_detect_reverse(self):
        """测试逆序场景：等待方比被等待方更晚发言"""
        graph = DependencyGraph()
        records = [
            {
                "dept_name": "心内科",
                "input_time": "2025-01-01T14:00:00",  # 心内科 14:00 发
                "record_content": "<RECORD_A>"
            },
            {
                "dept_name": "呼吸科",
                "input_time": "2025-01-01T10:00:00",  # 呼吸科 10:00 发
                "record_content": "<RECORD_B>"
            }
        ]
        graph.add_edge("心内科", "呼吸科", "待呼吸科意见", "待呼吸科意见")

        detector = ReverseDetector(graph, records)
        reverse_pairs = detector.detect_reverse()

        # 心内科(14:00) 在等呼吸科(10:00)
        # 等待方比被等待方更晚发言，却引用已发生的事 → 逆序
        assert len(reverse_pairs) == 1
        assert reverse_pairs[0].source_dept == "心内科"
        assert reverse_pairs[0].target_dept == "呼吸科"

    def test_source_earlier_target_later_no_reverse(self):
        """测试等待方早于被等待方发言（非逆序）"""
        graph = DependencyGraph()
        records = [
            {
                "dept_name": "心内科",
                "input_time": "2025-01-01T08:00:00",  # 心内科 08:00 发
                "record_content": "<RECORD_A>"
            },
            {
                "dept_name": "呼吸科",
                "input_time": "2025-01-01T12:00:00",  # 呼吸科 12:00 发
                "record_content": "<RECORD_B>"
            }
        ]
        graph.add_edge("心内科", "呼吸科", "待呼吸科意见", "待呼吸科意见")

        detector = ReverseDetector(graph, records)
        reverse_pairs = detector.detect_reverse()

        # 心内科(08:00) 说等呼吸科(12:00)
        # 心内科更早发言，前瞻性等待，呼吸科还未发言 → 正常，非逆序
        assert len(reverse_pairs) == 0

    def test_has_reverse(self):
        """测试 has_reverse 方法：当存在逆序时返回 True"""
        graph = DependencyGraph()
        records = [
            {"dept_name": "心内科", "input_time": "2025-01-01T14:00:00", "record_content": ""},
            {"dept_name": "呼吸科", "input_time": "2025-01-01T10:00:00", "record_content": ""}
        ]
        graph.add_edge("心内科", "呼吸科", "", "")

        detector = ReverseDetector(graph, records)
        assert detector.has_reverse() is True

    def test_no_reverse(self):
        """测试无逆序时 has_reverse 返回 False"""
        graph, records = self._build_simple_graph()
        detector = ReverseDetector(graph, records)
        assert detector.has_reverse() is False

    def test_multiple_edges(self):
        """测试多条边的情况"""
        graph = DependencyGraph()
        records = [
            {"dept_name": "A", "input_time": "2025-01-01T14:00:00", "record_content": ""},  # A 比 B 晚发
            {"dept_name": "B", "input_time": "2025-01-01T10:00:00", "record_content": ""},
            {"dept_name": "C", "input_time": "2025-01-01T08:00:00", "record_content": ""}   # C 比 B 早发
        ]
        graph.add_edge("A", "B", "", "")
        graph.add_edge("C", "B", "", "")

        detector = ReverseDetector(graph, records)
        reverse_pairs = detector.detect_reverse()

        # A(14:00) 等 B(10:00) → 逆序（A 比 B 晚发）
        # C(08:00) 等 B(10:00) → 正常（C 比 B 早发，前瞻性等待）
        assert len(reverse_pairs) == 1
        assert reverse_pairs[0].source_dept == "A"

    def test_cycle_reverse(self):
        """测试循环依赖中的逆序检测"""
        graph = DependencyGraph()
        records = [
            {"dept_name": "A", "input_time": "2025-01-01T14:00:00", "record_content": ""},  # A 比 B 晚发
            {"dept_name": "B", "input_time": "2025-01-01T10:00:00", "record_content": ""},
            {"dept_name": "C", "input_time": "2025-01-01T08:00:00", "record_content": ""}
        ]
        graph.add_edge("A", "B", "", "")
        graph.add_edge("B", "C", "", "")
        graph.add_edge("C", "A", "", "")

        detector = ReverseDetector(graph, records)
        reverse_pairs = detector.detect_reverse()

        # A(14:00) 等 B(10:00) → A 比 B 晚发 → 逆序
        # B(10:00) 等 C(08:00) → B 比 C 晚发 → 逆序
        # C(08:00) 等 A(14:00) → C 比 A 早发 → 正常
        assert len(reverse_pairs) == 2
        depts = {p.source_dept for p in reverse_pairs}
        assert depts == {"A", "B"}

    def test_same_time_no_reverse(self):
        """测试相同时间不视为逆序"""
        graph = DependencyGraph()
        records = [
            {"dept_name": "A", "input_time": "2025-01-01T10:00:00", "record_content": ""},
            {"dept_name": "B", "input_time": "2025-01-01T10:00:00", "record_content": ""}
        ]
        graph.add_edge("A", "B", "", "")

        detector = ReverseDetector(graph, records)
        reverse_pairs = detector.detect_reverse()

        # 相同时间不算逆序
        assert len(reverse_pairs) == 0

    def test_missing_time(self):
        """测试缺少时间字段的情况"""
        graph = DependencyGraph()
        records = [
            {"dept_name": "A", "record_content": ""},  # 缺少 input_time
            {"dept_name": "B", "input_time": "2025-01-01T12:00:00", "record_content": ""}
        ]
        graph.add_edge("A", "B", "", "")

        detector = ReverseDetector(graph, records)
        reverse_pairs = detector.detect_reverse()

        # 缺少时间字段的记录不参与检测
        assert len(reverse_pairs) == 0

    def test_time_diff_calculation(self):
        """测试时间差计算"""
        graph = DependencyGraph()
        records = [
            {"dept_name": "A", "input_time": "2025-01-01T14:00:00", "record_content": ""},  # 晚发
            {"dept_name": "B", "input_time": "2025-01-01T10:00:00", "record_content": ""}
        ]
        graph.add_edge("A", "B", "", "")

        detector = ReverseDetector(graph, records)
        reverse_pairs = detector.detect_reverse()

        assert len(reverse_pairs) == 1
        # 14:00 - 10:00 = 4 小时
        assert reverse_pairs[0].time_diff_hours == pytest.approx(4.0, rel=0.01)


class TestModuleFunctions:
    """模块级函数测试"""

    def test_detect_reverse_pairs_function(self):
        """测试 detect_reverse_pairs 函数"""
        graph = DependencyGraph()
        records = [
            {"dept_name": "X", "input_time": "2025-01-01T14:00:00", "record_content": ""},  # X 比 Y 晚发
            {"dept_name": "Y", "input_time": "2025-01-01T10:00:00", "record_content": ""}
        ]
        graph.add_edge("X", "Y", "", "")

        reverse_pairs = detect_reverse_pairs(graph, records)
        assert len(reverse_pairs) == 1

    def test_has_reverse_violation_function(self):
        """测试 has_reverse_violation 函数"""
        graph = DependencyGraph()
        records = [
            {"dept_name": "X", "input_time": "2025-01-01T14:00:00", "record_content": ""},  # X 比 Y 晚发
            {"dept_name": "Y", "input_time": "2025-01-01T10:00:00", "record_content": ""}
        ]
        graph.add_edge("X", "Y", "", "")

        assert has_reverse_violation(graph, records) is True

    def test_has_no_reverse_violation(self):
        """测试无逆序违背的情况（等待方比被等待方更早发言）"""
        graph = DependencyGraph()
        records = [
            {"dept_name": "X", "input_time": "2025-01-01T08:00:00", "record_content": ""},  # X 比 Y 早发
            {"dept_name": "Y", "input_time": "2025-01-01T12:00:00", "record_content": ""}
        ]
        graph.add_edge("X", "Y", "", "")

        # X(08:00) 等 Y(12:00)，Y 还没发，X 前瞻性等待 → 正常
        assert has_reverse_violation(graph, records) is False


class TestEdgeCases:
    """边界情况测试"""

    def test_node_without_edges(self):
        """测试无关联边的节点"""
        graph = DependencyGraph()
        records = [
            {"dept_name": "A", "input_time": "2025-01-01T14:00:00", "record_content": ""},
            {"dept_name": "B", "input_time": "2025-01-01T10:00:00", "record_content": ""}
        ]
        graph.add_node("A")
        graph.add_node("B")

        detector = ReverseDetector(graph, records)
        reverse_pairs = detector.detect_reverse()

        assert len(reverse_pairs) == 0

    def test_empty_graph(self):
        """测试空图"""
        graph = DependencyGraph()
        records = []

        detector = ReverseDetector(graph, records)
        reverse_pairs = detector.detect_reverse()

        assert len(reverse_pairs) == 0

    def test_iso8601_variants(self):
        """测试多种 ISO8601 时间格式"""
        graph = DependencyGraph()
        records = [
            {"dept_name": "A", "input_time": "2025-01-01T14:00:00Z", "record_content": ""},
            {"dept_name": "B", "input_time": "2025-01-01T10:00:00Z", "record_content": ""}
        ]
        graph.add_edge("A", "B", "", "")

        detector = ReverseDetector(graph, records)
        reverse_pairs = detector.detect_reverse()

        assert len(reverse_pairs) == 1

    def test_multiple_records_same_dept(self):
        """测试同一科室多条记录的情况（取最早时间）"""
        graph = DependencyGraph()
        records = [
            {"dept_name": "A", "input_time": "2025-01-01T14:00:00", "record_content": "later"},
            {"dept_name": "A", "input_time": "2025-01-01T08:00:00", "record_content": "earlier"},
            {"dept_name": "B", "input_time": "2025-01-01T10:00:00", "record_content": ""}
        ]
        graph.add_edge("A", "B", "", "")

        detector = ReverseDetector(graph, records)
        reverse_pairs = detector.detect_reverse()

        # 取 A 的最早时间 08:00，B 是 10:00
        # A(08:00) 等 B(10:00) → A 比 B 早发，正常
        assert len(reverse_pairs) == 0