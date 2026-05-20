"""冲突报告数据类型模块

定义冲突报告数据结构，用于整合冲突检测结果并生成最终报告
"""
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime

from .conflict_classifier import Conflict, ConflictType


@dataclass
class ConsultInfo:
    """会诊基本信息"""
    consult_id: str
    dept_count: int
    record_count: int
    time_range: str  # 例如 "2024-01-01 08:00 至 2024-01-01 18:00"

    def to_dict(self) -> dict:
        return {
            "consult_id": self.consult_id,
            "dept_count": self.dept_count,
            "record_count": self.record_count,
            "time_range": self.time_range
        }


@dataclass
class ConflictReport:
    """冲突报告

    整合所有冲突检测结果，包含会诊信息、冲突列表和统计摘要
    """
    consult_info: ConsultInfo
    conflicts: List[Conflict] = field(default_factory=list)
    generated_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    tool_version: str = "1.0.0"

    def add_conflict(self, conflict: Conflict) -> None:
        """添加冲突到报告"""
        self.conflicts.append(conflict)

    def get_conflicts_by_type(self, conflict_type: ConflictType) -> List[Conflict]:
        """按类型获取冲突列表"""
        return [c for c in self.conflicts if c.conflict_type == conflict_type]

    def get_summary(self) -> Dict[str, Any]:
        """获取冲突统计摘要

        Returns:
            包含统计信息的字典
        """
        cycle_conflicts = self.get_conflicts_by_type(ConflictType.CYCLE)
        reverse_conflicts = self.get_conflicts_by_type(ConflictType.REVERSE)

        all_depts = set()
        for conflict in self.conflicts:
            all_depts.update(conflict.involved_depts)

        return {
            "total_conflicts": len(self.conflicts),
            "cycle_conflict_count": len(cycle_conflicts),
            "reverse_conflict_count": len(reverse_conflicts),
            "involved_depts": sorted(list(all_depts)),
            "has_conflicts": len(self.conflicts) > 0
        }

    def to_dict(self) -> dict:
        """转换为字典格式

        Returns:
            可序列化的字典
        """
        return {
            "consult_info": self.consult_info.to_dict(),
            "conflicts": [c.to_dict() for c in self.conflicts],
            "summary": self.get_summary(),
            "generated_at": self.generated_at,
            "tool_version": self.tool_version
        }

    def __str__(self) -> str:
        """友好的字符串表示"""
        summary = self.get_summary()
        conflict_count = summary["total_conflicts"]
        if conflict_count == 0:
            return f"冲突报告 [会诊ID: {self.consult_info.consult_id}] - 未发现时序冲突"
        return (
            f"冲突报告 [会诊ID: {self.consult_info.consult_id}] - "
            f"发现 {conflict_count} 处冲突 "
            f"（循环依赖 {summary['cycle_conflict_count']} 处，"
            f"时间逆序 {summary['reverse_conflict_count']} 处）"
        )


def create_report_from_conflicts(
    consult_id: str,
    dept_count: int,
    record_count: int,
    time_range: str,
    conflicts: List[Conflict]
) -> ConflictReport:
    """从冲突列表创建报告的便捷函数

    Args:
        consult_id: 会诊 ID
        dept_count: 科室数量
        record_count: 记录数量
        time_range: 时间范围字符串
        conflicts: 冲突列表

    Returns:
        冲突报告实例
    """
    consult_info = ConsultInfo(
        consult_id=consult_id,
        dept_count=dept_count,
        record_count=record_count,
        time_range=time_range
    )
    report = ConflictReport(consult_info=consult_info)
    for conflict in conflicts:
        report.add_conflict(conflict)
    return report