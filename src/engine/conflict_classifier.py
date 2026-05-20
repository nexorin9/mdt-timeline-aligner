"""冲突分类器模块

对检测出的冲突进行分类（环冲突/逆序冲突），生成人类可读描述
"""
from typing import List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from .topology_sorter import TopoSortResult
from .reverse_detector import ReversePair


class ConflictType(Enum):
    """冲突类型"""
    CYCLE = "cycle"           # 循环依赖冲突
    REVERSE = "reverse"       # 时间逆序冲突


@dataclass
class Conflict:
    """冲突数据基类"""
    conflict_type: ConflictType
    description: str  # 人类可读描述
    involved_depts: List[str]  # 涉及的科室列表

    def to_dict(self) -> dict:
        return {
            "type": self.conflict_type.value,
            "description": self.description,
            "involved_depts": self.involved_depts
        }


@dataclass
class CycleConflict(Conflict):
    """循环依赖冲突

    当依赖关系图中存在环时触发
    例如：A 依赖 B，B 依赖 C，C 依赖 A
    """
    cycle_nodes: List[str]  # 环中的节点列表
    cycle_path: List[str]    # 环的路径（用于描述）

    def __init__(self, cycle_nodes: List[str], cycle_path: List[str]):
        self.cycle_nodes = cycle_nodes
        self.cycle_path = cycle_path
        self.conflict_type = ConflictType.CYCLE
        self.involved_depts = cycle_nodes
        self.description = self._generate_description()

    def _generate_description(self) -> str:
        if not self.cycle_path:
            return f"检测到循环依赖，涉及科室：{', '.join(self.cycle_nodes)}"
        path_str = " → ".join(self.cycle_path)
        return f"检测到循环依赖：{path_str}，形成闭环"


@dataclass
class ReverseConflict(Conflict):
    """时间逆序冲突

    当依赖节点的时间戳在被依赖节点之后时触发
    例如：A 依赖 B，但 A 的记录时间早于 B
    """
    source_dept: str       # 发起依赖的科室
    target_dept: str       # 被依赖的科室
    source_time: str       # 源科室记录时间
    target_time: str      # 目标科室记录时间
    time_diff_hours: float # 时间差（小时）
    raw_mention: str       # 原始依赖表述

    def __init__(self, reverse_pair: ReversePair):
        self.source_dept = reverse_pair.source_dept
        self.target_dept = reverse_pair.target_dept
        self.source_time = reverse_pair.source_time
        self.target_time = reverse_pair.target_time
        self.time_diff_hours = reverse_pair.time_diff_hours
        self.raw_mention = reverse_pair.raw_mention
        self.conflict_type = ConflictType.REVERSE
        self.involved_depts = [self.source_dept, self.target_dept]
        self.description = self._generate_description()

    def _generate_description(self) -> str:
        return (
            f"时间顺序冲突：「{self.source_dept}」在 {self.source_time} 表示"
            f"「{self.raw_mention}」，"
            f"但「{self.target_dept}」的记录时间为 {self.target_time}，"
            f"早于「{self.source_dept}」{self.time_diff_hours:.1f} 小时"
        )


class ConflictClassifier:
    """冲突分类器

    对冲突检测结果进行分类和描述生成
    """

    def __init__(self, topo_result: TopoSortResult, reverse_pairs: List[ReversePair]):
        """初始化冲突分类器

        Args:
            topo_result: 拓扑排序结果（包含环检测信息）
            reverse_pairs: 逆序对列表
        """
        self.topo_result = topo_result
        self.reverse_pairs = reverse_pairs

    def classify(self) -> List[Conflict]:
        """对所有冲突进行分类

        Returns:
            冲突列表
        """
        conflicts = []

        # 处理循环依赖冲突
        if self.topo_result.has_cycle:
            cycle_conflict = CycleConflict(
                cycle_nodes=self.topo_result.cycle_nodes,
                cycle_path=self._build_cycle_path()
            )
            conflicts.append(cycle_conflict)

        # 处理逆序冲突
        for reverse_pair in self.reverse_pairs:
            reverse_conflict = ReverseConflict(reverse_pair)
            conflicts.append(reverse_conflict)

        return conflicts

    def _build_cycle_path(self) -> List[str]:
        """构建环路径

        Returns:
            环路径列表
        """
        if not self.topo_result.has_cycle:
            return []

        cycle_nodes = set(self.topo_result.cycle_nodes)
        # 由于环路径需要更复杂的图遍历算法，
        # 这里简化为返回环节点列表
        return list(cycle_nodes)

    def has_conflicts(self) -> bool:
        """快速检测是否存在冲突

        Returns:
            是否存在冲突
        """
        return self.topo_result.has_cycle or len(self.reverse_pairs) > 0

    def get_conflict_summary(self) -> dict:
        """获取冲突摘要

        Returns:
            冲突摘要字典
        """
        conflicts = self.classify()
        return {
            "total_count": len(conflicts),
            "cycle_conflict_count": sum(1 for c in conflicts if c.conflict_type == ConflictType.CYCLE),
            "reverse_conflict_count": sum(1 for c in conflicts if c.conflict_type == ConflictType.REVERSE),
            "involved_depts": list(set(
                dept for conflict in conflicts
                for dept in conflict.involved_depts
            ))
        }


def classify_conflicts(
    topo_result: TopoSortResult,
    reverse_pairs: List[ReversePair]
) -> List[Conflict]:
    """对冲突进行分类

    Args:
        topo_result: 拓扑排序结果
        reverse_pairs: 逆序对列表

    Returns:
        冲突列表
    """
    classifier = ConflictClassifier(topo_result, reverse_pairs)
    return classifier.classify()


def has_any_conflict(topo_result: TopoSortResult, reverse_pairs: List[ReversePair]) -> bool:
    """快速检测是否存在任何冲突

    Args:
        topo_result: 拓扑排序结果
        reverse_pairs: 逆序对列表

    Returns:
        是否存在冲突
    """
    classifier = ConflictClassifier(topo_result, reverse_pairs)
    return classifier.has_conflicts()