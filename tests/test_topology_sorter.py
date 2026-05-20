"""拓扑排序测试"""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from engine.graph_builder import DependencyGraph
from engine.topology_sorter import (
    TopologySorter,
    TopoSortResult,
    topological_sort_graph,
    has_cycle
)


class TestTopoSortResult:
    """测试 TopoSortResult 数据类"""

    def test_creation(self):
        result = TopoSortResult(
            sorted_depts=["心内科", "呼吸科"],
            has_cycle=False,
            cycle_nodes=[],
            in_degree={"心内科": 0, "呼吸科": 1}
        )
        assert len(result.sorted_depts) == 2
        assert result.has_cycle is False
        assert result.cycle_nodes == []


class TestTopologySorter:
    """测试 TopologySorter"""

    def test_init_empty_graph(self):
        graph = DependencyGraph()
        sorter = TopologySorter(graph)
        assert sorter.in_degree == {}

    def test_init_graph(self):
        graph = DependencyGraph()
        graph.add_edge("心内科", "呼吸科")
        graph.add_edge("呼吸科", "消化科")
        sorter = TopologySorter(graph)
        assert sorter.in_degree["心内科"] == 0
        assert sorter.in_degree["呼吸科"] == 1
        assert sorter.in_degree["消化科"] == 1

    def test_topological_sort_no_cycle(self):
        graph = DependencyGraph()
        graph.add_edge("心内科", "呼吸科")
        graph.add_edge("呼吸科", "消化科")
        sorter = TopologySorter(graph)
        result = sorter.topological_sort()
        assert result.has_cycle is False
        assert result.cycle_nodes == []
        assert len(result.sorted_depts) == 3

    def test_topological_sort_with_cycle(self):
        graph = DependencyGraph()
        # A -> B -> C -> A (环形)
        graph.add_edge("A", "B")
        graph.add_edge("B", "C")
        graph.add_edge("C", "A")
        sorter = TopologySorter(graph)
        result = sorter.topological_sort()
        assert result.has_cycle is True
        assert len(result.cycle_nodes) == 3

    def test_get_linear_order_no_cycle(self):
        graph = DependencyGraph()
        graph.add_edge("心内科", "呼吸科")
        graph.add_edge("呼吸科", "消化科")
        sorter = TopologySorter(graph)
        order = sorter.get_linear_order()
        assert len(order) == 3

    def test_get_linear_order_with_cycle(self):
        graph = DependencyGraph()
        graph.add_edge("A", "B")
        graph.add_edge("B", "C")
        graph.add_edge("C", "A")
        sorter = TopologySorter(graph)
        order = sorter.get_linear_order()
        assert order == []

    def test_detect_cycle_no_cycle(self):
        graph = DependencyGraph()
        graph.add_edge("心内科", "呼吸科")
        sorter = TopologySorter(graph)
        has_c, cycle = sorter.detect_cycle()
        assert has_c is False
        assert cycle == []

    def test_detect_cycle_with_cycle(self):
        graph = DependencyGraph()
        graph.add_edge("A", "B")
        graph.add_edge("B", "C")
        graph.add_edge("C", "A")
        sorter = TopologySorter(graph)
        has_c, cycle = sorter.detect_cycle()
        assert has_c is True
        assert len(cycle) == 3


class TestTopologicalSortFunctions:
    """测试模块级函数"""

    def test_topological_sort_graph_no_cycle(self):
        graph = DependencyGraph()
        graph.add_edge("X", "Y")
        graph.add_edge("Y", "Z")
        result = topological_sort_graph(graph)
        assert result.has_cycle is False

    def test_topological_sort_graph_with_cycle(self):
        graph = DependencyGraph()
        graph.add_edge("A", "B")
        graph.add_edge("B", "C")
        graph.add_edge("C", "A")
        result = topological_sort_graph(graph)
        assert result.has_cycle is True

    def test_has_cycle_false(self):
        graph = DependencyGraph()
        graph.add_edge("心内科", "呼吸科")
        assert has_cycle(graph) is False

    def test_has_cycle_true(self):
        graph = DependencyGraph()
        graph.add_edge("A", "B")
        graph.add_edge("B", "A")
        assert has_cycle(graph) is True


class TestTopologicalSortComplex:
    """复杂场景测试"""

    def test_multi_dependencies(self):
        graph = DependencyGraph()
        # 心内科依赖呼吸科和消化科
        graph.add_edge("心内科", "呼吸科")
        graph.add_edge("心内科", "消化科")
        # 呼吸科依赖急诊科（即 急诊科 须在 呼吸科 之前）
        graph.add_edge("呼吸科", "急诊科")
        sorter = TopologySorter(graph)
        result = sorter.topological_sort()
        assert result.has_cycle is False
        # 正确顺序：心内科无依赖先出；呼吸科和消化科在各自依赖满足后出
        # 呼吸科依赖急诊科，但急诊科仅被呼吸科依赖，所以顺序可能是：
        # 心内科, 急诊科, 呼吸科, 消化科 或 心内科, 呼吸科, 消化科, 急诊科
        # Kahn 算法保证所有依赖在被依赖节点之前
        # 检查：心内科在呼吸科之前
        assert result.sorted_depts.index("心内科") < result.sorted_depts.index("呼吸科")
        # 呼吸科在急诊科之前（因为呼吸科依赖急诊科）
        assert result.sorted_depts.index("呼吸科") < result.sorted_depts.index("急诊科")

    def test_partial_order(self):
        graph = DependencyGraph()
        # 创建以下依赖链：
        # A -> B -> D
        # C -> D
        # D 无依赖
        graph.add_edge("A", "B")
        graph.add_edge("B", "D")
        graph.add_edge("C", "D")
        sorter = TopologySorter(graph)
        result = sorter.topological_sort()
        assert result.has_cycle is False
        # D 应该在 A、B 之后
        assert result.sorted_depts.index("D") > result.sorted_depts.index("B")
        assert result.sorted_depts.index("D") > result.sorted_depts.index("C")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])