"""冲突检测流水线测试"""
import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.engine.pipeline import Pipeline, run_pipeline, PipelineError
from src.engine.report_types import ConflictReport


class TestPipelineInit:
    """测试流水线初始化"""

    def test_pipeline_default_init(self):
        """测试默认初始化"""
        pipeline = Pipeline()
        assert pipeline.use_llm is True
        assert pipeline.llm_client is not None

    def test_pipeline_no_llm(self):
        """测试禁用 LLM 模式"""
        pipeline = Pipeline(use_llm=False)
        assert pipeline.use_llm is False
        assert pipeline.llm_client is None

    def test_pipeline_mock_mode(self):
        """测试 mock 模式"""
        pipeline = Pipeline(use_llm=True, use_mock=True)
        assert pipeline.use_mock is True


class TestPipelineErrors:
    """测试流水线错误处理"""

    def test_pipeline_error_class(self):
        """测试 PipelineError 异常类"""
        error = PipelineError("test error")
        assert str(error) == "test error"

    def test_nonexistent_file(self):
        """测试文件不存在时的错误处理"""
        pipeline = Pipeline(use_llm=False)
        with pytest.raises(PipelineError) as exc_info:
            pipeline.run("nonexistent_file.json")
        assert "JSON 加载失败" in str(exc_info.value)


class TestPipelineMockRun:
    """测试流水线 mock 运行（无真实 API）"""

    def test_run_pipeline_function_exists(self):
        """测试 run_pipeline 函数存在"""
        assert callable(run_pipeline)

    def test_pipeline_class_exists(self):
        """测试 Pipeline 类存在"""
        assert hasattr(Pipeline, 'run')
        assert hasattr(Pipeline, '_extract_dependency')
        assert hasattr(Pipeline, '_build_graph_with_extracted_dependencies')


class TestPipelineIntegration:
    """测试流水线集成功能"""

    def test_pipeline_has_required_methods(self):
        """测试流水线有所需的方法"""
        pipeline = Pipeline(use_llm=False)
        assert hasattr(pipeline, 'run')
        assert hasattr(pipeline, '_extract_dependency')
        assert hasattr(pipeline, '_build_graph_with_extracted_dependencies')

    def test_pipeline_extract_method_signature(self):
        """测试 _extract_dependency 方法签名"""
        pipeline = Pipeline(use_llm=False)
        # 方法应该接受 ConsultRecord 参数
        import inspect
        sig = inspect.signature(pipeline._extract_dependency)
        assert 'record' in sig.parameters

    def test_pipeline_build_graph_method_signature(self):
        """测试 _build_graph_with_extracted_dependencies 方法签名"""
        pipeline = Pipeline(use_llm=False)
        import inspect
        sig = inspect.signature(pipeline._build_graph_with_extracted_dependencies)
        assert 'records' in sig.parameters


if __name__ == "__main__":
    pytest.main([__file__, "-v"])