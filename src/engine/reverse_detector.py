"""逆序检测器模块

检测依赖关系中的时间戳违背（逆序）问题
当某个科室的记录时间早于其依赖的科室记录时间时，发生逆序冲突
"""
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass

from .graph_builder import DependencyGraph, GraphEdge


@dataclass
class ReversePair:
    """逆序对"""
    source_dept: str  # 发起依赖的科室（等待方）
    target_dept: str  # 被依赖的科室（被等待方）
    source_time: str  # 源科室记录时间 (ISO8601)
    target_time: str  # 目标科室记录时间 (ISO8601)
    source_record_content: str  # 源记录内容（用于描述）
    target_record_content: str  # 目标记录内容（用于描述）
    time_diff_hours: float  # 时间差（小时）
    raw_mention: str  # 原始依赖表述

    def to_dict(self) -> dict:
        return {
            "source_dept": self.source_dept,
            "target_dept": self.target_dept,
            "source_time": self.source_time,
            "target_time": self.target_time,
            "time_diff_hours": self.time_diff_hours,
            "raw_mention": self.raw_mention
        }


class ReverseDetector:
    """逆序检测器

    检测依赖图中各节点的时间顺序违背问题
    规则：如果 A 依赖 B，则 B 的记录时间应该早于 A（否则 A 在等待一个尚未发生的事件）
    """

    def __init__(self, graph: DependencyGraph, records: List[dict]):
        """初始化逆序检测器

        Args:
            graph: 依赖关系图
            records: 会诊记录列表（包含 input_time 字段）
        """
        self.graph = graph
        self.records = records
        # 建立科室名称到记录时间的映射
        self._dept_time_map: Dict[str, dict] = {}
        self._build_time_map()

    def _get_field(self, record, field_name: str, default=''):
        """Extract field from dict or object with attribute"""
        value = getattr(record, field_name, None) if hasattr(record, field_name) else None
        if value is None:
            value = record.get(field_name, default) if isinstance(record, dict) else default
        return value if value else default

    def _build_time_map(self) -> None:
        """构建科室到记录时间的映射"""
        for record in self.records:
            dept_name = self._get_field(record, 'dept_name')
            if not dept_name:
                continue
            # 如果同一科室有多条记录，取最早的时间
            if dept_name in self._dept_time_map:
                existing_record = self._dept_time_map[dept_name]
                existing_time = self._get_field(existing_record, 'input_time')
                new_time = self._get_field(record, 'input_time')
                if new_time and new_time < existing_time:
                    self._dept_time_map[dept_name] = record
            else:
                self._dept_time_map[dept_name] = record

    def _parse_time(self, time_str) -> Optional[float]:
        """解析时间字符串或 datetime 对象为 Unix 时间戳（小时）

        Args:
            time_str: ISO8601 格式时间字符串 或 datetime 对象

        Returns:
            小时为单位的时间戳，解析失败返回 None
        """
        if not time_str:
            return None
        try:
            from datetime import datetime
            # 如果已经是 datetime 对象，直接使用
            if isinstance(time_str, datetime):
                return time_str.timestamp() / 3600
            # 支持多种 ISO8601 格式
            for fmt in (
                "%Y-%m-%dT%H:%M:%S.%fZ",
                "%Y-%m-%dT%H:%M:%SZ",
                "%Y-%m-%dT%H:%M:%S.%f",
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d"
            ):
                try:
                    dt = datetime.strptime(time_str, fmt)
                    return dt.timestamp() / 3600  # 转换为小时
                except ValueError:
                    continue
            return None
        except Exception:
            return None

    def detect_reverse(self) -> List[ReversePair]:
        """检测所有逆序对

        规则：对于依赖边 A → B（表示 A 依赖 B，等待 B 的意见）
             如果 A 的记录时间早于 B 的记录时间（A 在 B 还未发言时就在等 B）
             则为逆序

        Returns:
            逆序对列表
        """
        reverse_pairs = []

        for edge in self.graph.get_all_edges():
            source_dept = edge.source_dept
            target_dept = edge.target_dept

            source_record = self._dept_time_map.get(source_dept)
            target_record = self._dept_time_map.get(target_dept)

            if not source_record or not target_record:
                continue

            source_time = self._get_field(source_record, 'input_time')
            target_time = self._get_field(target_record, 'input_time')

            if not source_time or not target_time:
                continue

            source_timestamp = self._parse_time(source_time)
            target_timestamp = self._parse_time(target_time)

            if source_timestamp is None or target_timestamp is None:
                continue

            # 逆序检测：source.time < target.time 表示等待方（source）比被等待方（target）更早发言
            # 但被等待方尚未发言，形成时序矛盾
            # A(08:00) 说等 B(12:00)，B 还没发，A 在前瞻性等待 → 正常（不算逆序）
            # 真正的逆序是：A(14:00) 说等 B(10:00)，B 已经发了，A 却还在等 → source > target
            # 即：source.timestamp > target.timestamp 时为逆序
            if source_timestamp > target_timestamp:
                time_diff = abs(source_timestamp - target_timestamp)
                reverse_pair = ReversePair(
                    source_dept=source_dept,
                    target_dept=target_dept,
                    source_time=source_time,
                    target_time=target_time,
                    source_record_content=getattr(source_record, 'record_content', '') or '',
                    target_record_content=getattr(target_record, 'record_content', '') or '',
                    time_diff_hours=time_diff,
                    raw_mention=edge.raw_mention or edge.mention_text
                )
                reverse_pairs.append(reverse_pair)

        return reverse_pairs

    def has_reverse(self) -> bool:
        """快速检测是否存在逆序

        Returns:
            是否存在逆序
        """
        return len(self.detect_reverse()) > 0


def detect_reverse_pairs(
    graph: DependencyGraph,
    records: List[dict]
) -> List[ReversePair]:
    """检测依赖图中的逆序对

    Args:
        graph: 依赖关系图
        records: 会诊记录列表

    Returns:
        逆序对列表
    """
    detector = ReverseDetector(graph, records)
    return detector.detect_reverse()


def has_reverse_violation(graph: DependencyGraph, records: List[dict]) -> bool:
    """快速检测是否存在逆序违背

    Args:
        graph: 依赖关系图
        records: 会诊记录列表

    Returns:
        是否存在逆序违背
    """
    detector = ReverseDetector(graph, records)
    return detector.has_reverse()