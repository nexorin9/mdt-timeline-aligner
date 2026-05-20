"""冲突检测完整流水线

整合 parser → extractor → graph → sorter → classifier，形成完整冲突检测流水线
"""
from typing import Optional, Tuple
import sys
import os

# 添加 src 目录到路径以支持导入
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ..parser.json_loader import load_json_file, load_consult_records, JSONLoadError
from ..parser.validator import validate_records_batch, ValidationError
from ..parser.models import ConsultRecord
from .llm_client import LLMClient
from .regex_extractor import extract_dependency_mention_regex, extract_department_name, extract_all_dependencies, get_dependency_target
from .llm_extractor import extract_dependency_mention_with_fallback
from .graph_builder import DependencyGraph, build_graph_from_records
from .topology_sorter import topological_sort_graph, has_cycle, TopologySorter
from .reverse_detector import detect_reverse_pairs, has_reverse_violation
from .conflict_classifier import ConflictClassifier, classify_conflicts, has_any_conflict
from .report_types import ConflictReport, ConsultInfo, create_report_from_conflicts


class PipelineError(Exception):
    """流水线执行错误"""
    pass


class Pipeline:
    """冲突检测流水线

    整合数据加载、依赖抽取、图构建、冲突检测全流程
    """

    def __init__(self, use_llm: bool = True, use_mock: bool = False):
        """初始化流水线

        Args:
            use_llm: 是否使用 LLM（False 则只用正则降级）
            use_mock: 是否使用 mock 模式（不调用真实 API）
        """
        self.use_llm = use_llm
        self.use_mock = use_mock
        self.llm_client: Optional[LLMClient] = None

        if use_llm:
            self.llm_client = LLMClient()

    def _extract_dependency(self, record: ConsultRecord) -> Optional[str]:
        """从单条记录中抽取依赖关系

        Args:
            record: 会诊记录

        Returns:
            dependency_mention 字符串或 None
        """
        content = record.record_content or ""

        if not content.strip():
            return None

        if self.use_llm:
            # 优先尝试 LLM，带正则降级
            result = extract_dependency_mention_with_fallback(
                content,
                client=self.llm_client,
                use_regex_fallback=True
            )
            return result
        else:
            # 纯正则模式
            return extract_dependency_mention_regex(content)

    def _build_graph_with_extracted_dependencies(
        self,
        records: list
    ) -> Tuple[DependencyGraph, list]:
        """构建依赖图，同时从记录内容中抽取依赖关系

        Args:
            records: 会诊记录列表

        Returns:
            (依赖图, 抽取结果列表)
        """
        graph = DependencyGraph()
        extraction_results = []

        for record in records:
            dept_name = record.dept_name or ""
            if not dept_name:
                continue

            # 添加节点
            graph.add_node(dept_name)

            # 抽取依赖关系
            dependency_mention = self._extract_dependency(record)

            if dependency_mention:
                # 直接从文本中抽取目标科室名称（更准确）
                target_dept = extract_department_name(record.record_content or "")

                if target_dept:
                    graph.add_edge(
                        source_dept=dept_name,
                        target_dept=target_dept,
                        mention_text=dependency_mention,
                        raw_mention=dependency_mention
                    )

                extraction_results.append({
                    "dept": dept_name,
                    "dependency": dependency_mention,
                    "target": target_dept
                })

        return graph, extraction_results

    def run(self, input_path: str) -> ConflictReport:
        """运行完整流水线

        Args:
            input_path: JSON 文件路径

        Returns:
            ConflictReport 冲突报告

        Raises:
            PipelineError: 流水线执行错误
        """
        try:
            # Step 1: 加载 JSON 数据
            raw_records = load_json_file(input_path)

            # Step 2: 解析为 ConsultRecord 对象
            consult_records = load_consult_records(raw_records)

            if not consult_records:
                raise PipelineError(f"未找到有效的会诊记录: {input_path}")

            # Step 3: 字段校验与标准化
            valid_records, error_records = validate_records_batch(consult_records)

            # Step 4: 抽取依赖关系并构建图
            graph, extraction_results = self._build_graph_with_extracted_dependencies(valid_records)

            # Step 5: 拓扑排序（检测环）
            topo_result = topological_sort_graph(graph)

            # Step 6: 逆序检测
            reverse_pairs = detect_reverse_pairs(graph, valid_records)

            # Step 7: 冲突分类
            conflicts = classify_conflicts(topo_result, reverse_pairs)

            # Step 8: 构建会诊信息
            times = [r.input_time for r in valid_records if r.input_time]
            consult_info = ConsultInfo(
                consult_id=valid_records[0].consult_id if valid_records else "unknown",
                dept_count=graph.node_count(),
                record_count=len(valid_records),
                time_range=f"{min(times)} ~ {max(times)}" if times else "unknown"
            )

            # Step 9: 构建冲突报告
            report = create_report_from_conflicts(
                consult_id=consult_info.consult_id,
                dept_count=consult_info.dept_count,
                record_count=consult_info.record_count,
                time_range=consult_info.time_range,
                conflicts=conflicts
            )

            return report

        except JSONLoadError as e:
            raise PipelineError(f"JSON 加载失败: {e}")
        except ValidationError as e:
            raise PipelineError(f"字段校验失败: {e}")
        except Exception as e:
            raise PipelineError(f"流水线执行失败: {e}")


def run_pipeline(
    input_path: str,
    use_llm: bool = True,
    use_mock: bool = False
) -> ConflictReport:
    """运行冲突检测流水线的便捷函数

    Args:
        input_path: JSON 文件路径
        use_llm: 是否使用 LLM
        use_mock: 是否使用 mock 模式

    Returns:
        ConflictReport 冲突报告
    """
    pipeline = Pipeline(use_llm=use_llm, use_mock=use_mock)
    return pipeline.run(input_path)