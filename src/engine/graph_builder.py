"""依赖关系图构建模块

将 dependency_mention 转换为有向图结构（节点=科室，边=依赖关系）
"""
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field


@dataclass
class GraphNode:
    """图节点：代表一个科室"""
    dept_name: str
    # 入边（依赖该节点的节点）
    incoming: List[str] = field(default_factory=list)
    # 出边（该节点依赖的节点）
    outgoing: List[str] = field(default_factory=list)

    def __hash__(self):
        return hash(self.dept_name)

    def __eq__(self, other):
        if not isinstance(other, GraphNode):
            return False
        return self.dept_name == other.dept_name


@dataclass
class GraphEdge:
    """图边：代表依赖关系"""
    source_dept: str  # 发起依赖的科室
    target_dept: str  # 被依赖的科室
    mention_text: str  # 依赖表述原文
    raw_mention: str  # 原始依赖表述


class DependencyGraph:
    """依赖关系有向图"""

    def __init__(self):
        self.nodes: Dict[str, GraphNode] = {}
        self.edges: List[GraphEdge] = []

    def add_node(self, dept_name: str) -> GraphNode:
        """添加一个节点（科室）

        Args:
            dept_name: 科室名称

        Returns:
            创建或已有的节点
        """
        if dept_name not in self.nodes:
            self.nodes[dept_name] = GraphNode(dept_name=dept_name)
        return self.nodes[dept_name]

    def add_edge(self, source_dept: str, target_dept: str,
                 mention_text: str = "", raw_mention: str = "") -> GraphEdge:
        """添加一条边（依赖关系）

        Args:
            source_dept: 发起依赖的科室
            target_dept: 被依赖的科室
            mention_text: 依赖描述
            raw_mention: 原始依赖表述

        Returns:
            创建的边
        """
        # 确保节点存在
        self.add_node(source_dept)
        self.add_node(target_dept)

        edge = GraphEdge(
            source_dept=source_dept,
            target_dept=target_dept,
            mention_text=mention_text,
            raw_mention=raw_mention
        )
        self.edges.append(edge)

        # 更新节点的入边和出边
        self.nodes[source_dept].outgoing.append(target_dept)
        self.nodes[target_dept].incoming.append(source_dept)

        return edge

    def get_node(self, dept_name: str) -> Optional[GraphNode]:
        """获取节点

        Args:
            dept_name: 科室名称

        Returns:
            节点或 None
        """
        return self.nodes.get(dept_name)

    def has_node(self, dept_name: str) -> bool:
        """检查节点是否存在"""
        return dept_name in self.nodes

    def get_all_nodes(self) -> List[str]:
        """获取所有节点名称"""
        return list(self.nodes.keys())

    def get_all_edges(self) -> List[GraphEdge]:
        """获取所有边"""
        return self.edges

    def get_outgoing_edges(self, dept_name: str) -> List[GraphEdge]:
        """获取从指定节点出发的所有边"""
        return [e for e in self.edges if e.source_dept == dept_name]

    def get_incoming_edges(self, dept_name: str) -> List[GraphEdge]:
        """获取指向指定节点的所有边"""
        return [e for e in self.edges if e.target_dept == dept_name]

    def get_outgoing_depts(self, dept_name: str) -> List[str]:
        """获取指定节点依赖的所有科室"""
        node = self.nodes.get(dept_name)
        return node.outgoing if node else []

    def get_incoming_depts(self, dept_name: str) -> List[str]:
        """获取依赖指定节点的所有科室"""
        node = self.nodes.get(dept_name)
        return node.incoming if node else []

    def node_count(self) -> int:
        """节点数量"""
        return len(self.nodes)

    def edge_count(self) -> int:
        """边数量"""
        return len(self.edges)

    def __repr__(self):
        return f"DependencyGraph(nodes={self.node_count()}, edges={self.edge_count()})"


def build_graph_from_records(records: List[dict]) -> DependencyGraph:
    """从会诊记录列表构建依赖关系图

    Args:
        records: 会诊记录列表，每条记录包含 dept_name 和可选的 dependency_mention

    Returns:
        DependencyGraph 实例
    """
    graph = DependencyGraph()

    for record in records:
        dept_name = record.get("dept_name", "")
        if not dept_name:
            continue

        # 添加节点
        graph.add_node(dept_name)

        # 处理依赖关系
        dependency_mention = record.get("dependency_mention")
        if dependency_mention:
            if isinstance(dependency_mention, dict):
                source_dept = dependency_mention.get("source_dept", dept_name)
                target_dept = dependency_mention.get("target_dept", "")
                mention_text = dependency_mention.get("mention_text", "")
                raw_mention = dependency_mention.get("raw_mention", "")

                if target_dept:
                    graph.add_edge(
                        source_dept=source_dept,
                        target_dept=target_dept,
                        mention_text=mention_text,
                        raw_mention=raw_mention
                    )
            elif isinstance(dependency_mention, str) and dependency_mention:
                # 如果 dependency_mention 是字符串，需要进一步解析
                # 这里仅为兼容，实际解析应在调用前完成
                pass

    return graph


def build_graph_from_dependency_mentions(
    records: List[dict],
    dept_extractor=None
) -> DependencyGraph:
    """从会诊记录列表和依赖关系抽取器构建依赖关系图

    Args:
        records: 会诊记录列表
        dept_extractor: 可选的科室提取器函数，用于从 dependency_mention 文本中提取目标科室

    Returns:
        DependencyGraph 实例
    """
    graph = DependencyGraph()

    for record in records:
        dept_name = record.get("dept_name", "")
        if not dept_name:
            continue

        graph.add_node(dept_name)

        dependency_mention = record.get("dependency_mention")
        if not dependency_mention:
            continue

        if isinstance(dependency_mention, dict):
            target_dept = dependency_mention.get("target_dept", "")
            if target_dept:
                graph.add_edge(
                    source_dept=dept_name,
                    target_dept=target_dept,
                    mention_text=dependency_mention.get("mention_text", ""),
                    raw_mention=dependency_mention.get("raw_mention", "")
                )
        elif isinstance(dependency_mention, str) and dept_extractor:
            # 使用提取器从字符串中解析目标科室
            target_dept = dept_extractor(dependency_mention)
            if target_dept:
                graph.add_edge(
                    source_dept=dept_name,
                    target_dept=target_dept,
                    mention_text=dependency_mention,
                    raw_mention=dependency_mention
                )

    return graph