"""拓扑排序器模块

使用 Kahn 算法进行拓扑排序，用于检测依赖关系图中的环
"""
from typing import List, Optional, Tuple, Set
from collections import deque
from dataclasses import dataclass

from .graph_builder import DependencyGraph


@dataclass
class TopoSortResult:
    """拓扑排序结果"""
    sorted_depts: List[str]  # 排好序的科室列表
    has_cycle: bool  # 是否有环
    cycle_nodes: List[str]  # 环中的节点列表
    in_degree: dict  # 入度字典


class TopologySorter:
    """拓扑排序器（Kahn 算法）"""

    def __init__(self, graph: DependencyGraph):
        self.graph = graph
        self.in_degree: dict = {}  # 节点入度
        self._compute_in_degree()

    def _compute_in_degree(self) -> None:
        """计算所有节点的入度"""
        self.in_degree = {dept: 0 for dept in self.graph.get_all_nodes()}
        for edge in self.graph.get_all_edges():
            self.in_degree[edge.target_dept] = self.in_degree.get(edge.target_dept, 0) + 1

    def topological_sort(self) -> TopoSortResult:
        """执行 Kahn 算法进行拓扑排序

        Returns:
            TopoSortResult：包含排序结果、是否有环、环节点列表、入度字典
        """
        in_degree = dict(self.in_degree)
        queue = deque()
        sorted_list = []

        # 将所有入度为 0 的节点加入队列
        for dept in self.graph.get_all_nodes():
            if in_degree.get(dept, 0) == 0:
                queue.append(dept)

        while queue:
            # 取出队首节点
            current = queue.popleft()
            sorted_list.append(current)

            # 减少相邻节点的入度
            for neighbor in self.graph.get_outgoing_depts(current):
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        # 检查是否有环（所有节点都已排序则无环）
        has_cycle = len(sorted_list) != self.graph.node_count()
        cycle_nodes = []

        if has_cycle:
            # 找出在环中的节点
            cycle_nodes = self._find_cycle_nodes(in_degree)

        return TopoSortResult(
            sorted_depts=sorted_list,
            has_cycle=has_cycle,
            cycle_nodes=cycle_nodes,
            in_degree=self.in_degree
        )

    def _find_cycle_nodes(self, in_degree: dict) -> List[str]:
        """找出在环中的节点

        Args:
            in_degree: 当前入度字典

        Returns:
            环中的节点列表
        """
        # 节点入度 > 0 表示该节点在环中（因为未完成排序）
        cycle_nodes = []
        for dept in self.graph.get_all_nodes():
            if in_degree.get(dept, 0) > 0:
                cycle_nodes.append(dept)
        return cycle_nodes

    def get_linear_order(self) -> List[str]:
        """获取线性顺序（如果有环则返回空列表）

        Returns:
            排好序的科室列表，如果有环则返回空列表
        """
        result = self.topological_sort()
        if result.has_cycle:
            return []
        return result.sorted_depts

    def detect_cycle(self) -> Tuple[bool, List[str]]:
        """检测是否存在环

        Returns:
            (是否有环, 环中节点列表)
        """
        result = self.topological_sort()
        return result.has_cycle, result.cycle_nodes


def topological_sort_graph(graph: DependencyGraph) -> TopoSortResult:
    """对依赖关系图进行拓扑排序

    Args:
        graph: 依赖关系图

    Returns:
        TopoSortResult：包含排序结果和环检测信息
    """
    sorter = TopologySorter(graph)
    return sorter.topological_sort()


def has_cycle(graph: DependencyGraph) -> bool:
    """快速检测图是否有环

    Args:
        graph: 依赖关系图

    Returns:
        是否有环
    """
    sorter = TopologySorter(graph)
    return sorter.topological_sort().has_cycle