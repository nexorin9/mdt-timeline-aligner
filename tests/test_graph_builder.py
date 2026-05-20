"""依赖关系图构建测试"""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from engine.graph_builder import (
    DependencyGraph,
    GraphNode,
    GraphEdge,
    build_graph_from_records,
    build_graph_from_dependency_mentions
)


class TestGraphNode:
    """测试 GraphNode"""

    def test_node_creation(self):
        node = GraphNode(dept_name="心内科")
        assert node.dept_name == "心内科"
        assert node.incoming == []
        assert node.outgoing == []

    def test_node_hash(self):
        node1 = GraphNode(dept_name="心内科")
        node2 = GraphNode(dept_name="心内科")
        assert hash(node1) == hash(node2)

    def test_node_equality(self):
        node1 = GraphNode(dept_name="心内科")
        node2 = GraphNode(dept_name="心内科")
        node3 = GraphNode(dept_name="呼吸科")
        assert node1 == node2
        assert node1 != node3


class TestDependencyGraph:
    """测试 DependencyGraph"""

    def test_add_node(self):
        graph = DependencyGraph()
        node = graph.add_node("心内科")
        assert node.dept_name == "心内科"
        assert graph.has_node("心内科")
        assert graph.node_count() == 1

    def test_add_duplicate_node(self):
        graph = DependencyGraph()
        node1 = graph.add_node("心内科")
        node2 = graph.add_node("心内科")
        assert node1 == node2
        assert graph.node_count() == 1

    def test_add_edge(self):
        graph = DependencyGraph()
        edge = graph.add_edge(
            source_dept="心内科",
            target_dept="呼吸科",
            mention_text="待呼吸科意见",
            raw_mention="等呼吸科确认"
        )
        assert edge.source_dept == "心内科"
        assert edge.target_dept == "呼吸科"
        assert graph.edge_count() == 1
        assert graph.node_count() == 2

    def test_get_node(self):
        graph = DependencyGraph()
        graph.add_node("心内科")
        node = graph.get_node("心内科")
        assert node is not None
        assert node.dept_name == "心内科"

    def test_get_nonexistent_node(self):
        graph = DependencyGraph()
        node = graph.get_node("不存在的科室")
        assert node is None

    def test_get_outgoing_depts(self):
        graph = DependencyGraph()
        graph.add_edge("心内科", "呼吸科")
        graph.add_edge("心内科", "消化科")
        outgoing = graph.get_outgoing_depts("心内科")
        assert set(outgoing) == {"呼吸科", "消化科"}

    def test_get_incoming_depts(self):
        graph = DependencyGraph()
        graph.add_edge("心内科", "呼吸科")
        graph.add_edge("消化科", "呼吸科")
        incoming = graph.get_incoming_depts("呼吸科")
        assert set(incoming) == {"心内科", "消化科"}

    def test_get_all_nodes(self):
        graph = DependencyGraph()
        graph.add_node("心内科")
        graph.add_node("呼吸科")
        nodes = graph.get_all_nodes()
        assert set(nodes) == {"心内科", "呼吸科"}

    def test_get_all_edges(self):
        graph = DependencyGraph()
        graph.add_edge("心内科", "呼吸科")
        graph.add_edge("心内科", "消化科")
        edges = graph.get_all_edges()
        assert len(edges) == 2


class TestBuildGraphFromRecords:
    """测试从记录构建图"""

    def test_build_empty(self):
        graph = build_graph_from_records([])
        assert graph.node_count() == 0
        assert graph.edge_count() == 0

    def test_build_with_nodes_only(self):
        records = [
            {"dept_name": "心内科", "doctor_name": "张三"},
            {"dept_name": "呼吸科", "doctor_name": "李四"}
        ]
        graph = build_graph_from_records(records)
        assert graph.node_count() == 2
        assert graph.edge_count() == 0

    def test_build_with_dependency(self):
        records = [
            {
                "dept_name": "心内科",
                "dependency_mention": {
                    "source_dept": "心内科",
                    "target_dept": "呼吸科",
                    "mention_text": "待呼吸科意见",
                    "raw_mention": "等呼吸科确认"
                }
            }
        ]
        graph = build_graph_from_records(records)
        assert graph.node_count() == 2
        assert graph.edge_count() == 1
        assert "呼吸科" in graph.get_outgoing_depts("心内科")

    def test_build_with_multiple_edges(self):
        records = [
            {"dept_name": "A科"},
            {"dept_name": "B科"},
            {"dept_name": "C科"},
            {
                "dept_name": "A科",
                "dependency_mention": {
                    "source_dept": "A科",
                    "target_dept": "B科",
                    "mention_text": "待B科意见",
                    "raw_mention": "等B科确认"
                }
            },
            {
                "dept_name": "B科",
                "dependency_mention": {
                    "source_dept": "B科",
                    "target_dept": "C科",
                    "mention_text": "待C科意见",
                    "raw_mention": "等C确认"
                }
            }
        ]
        graph = build_graph_from_records(records)
        assert graph.node_count() == 3
        assert graph.edge_count() == 2


class TestBuildGraphWithExtractor:
    """测试带科室提取器的构建"""

    def test_extract_dept_from_text(self):
        def dept_extractor(text):
            # 简单的科室提取模拟
            if "呼吸" in text:
                return "呼吸科"
            return None

        records = [
            {"dept_name": "心内科", "dependency_mention": "等呼吸科确认"}
        ]
        graph = build_graph_from_dependency_mentions(records, dept_extractor)
        assert graph.edge_count() == 1
        assert "呼吸科" in graph.get_outgoing_depts("心内科")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])