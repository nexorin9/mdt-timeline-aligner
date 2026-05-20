"""
MDT Timeline Aligner - CLI Entry Point
"""
import argparse
import sys
from pathlib import Path


def create_parser() -> argparse.ArgumentParser:
    """Create and configure argument parser."""
    parser = argparse.ArgumentParser(
        prog="mdt-timeline-aligner",
        description="MDT 会诊记录时序冲突检测工具 - 检测多专科会诊中的逻辑时序矛盾",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 标准模式（使用 LLM 抽取依赖关系）
  python -m src.main --input data/sample_mdt_4dept.json --output ./output

  # 正则降级模式（无 LLM）
  python -m src.main --input data/sample_mdt_4dept.json --output ./output --no-llm

  # 详细输出
  python -m src.main --input data/sample_mdt_4dept.json --output ./output --verbose

  # 指定 API 密钥
  MDT_LLM_API_KEY=your_key python -m src.main --input data/sample_mdt_4dept.json
        """
    )

    parser.add_argument(
        "--input", "-i",
        required=True,
        type=str,
        help="输入 JSON 文件路径（必填），包含 MDT 会诊记录"
    )

    parser.add_argument(
        "--output", "-o",
        default="./output",
        type=str,
        help="输出目录路径（默认: ./output）"
    )

    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="禁用 LLM 抽取，使用正则降级方案"
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="启用详细输出模式"
    )

    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 0.1.0"
    )

    return parser


def validate_args(args: argparse.Namespace) -> bool:
    """Validate parsed arguments."""
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"错误: 输入文件不存在: {args.input}", file=sys.stderr)
        return False
    if not input_path.suffix.lower() == '.json':
        print(f"错误: 输入文件必须是 JSON 格式: {args.input}", file=sys.stderr)
        return False
    return True


def main(argv: list[str] | None = None) -> int:
    """
    Main entry point for CLI.

    Returns:
        0 on success, non-zero on error
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    if not validate_args(args):
        return 1

    if args.verbose:
        print(f"[VERBOSE] 输入文件: {args.input}")
        print(f"[VERBOSE] 输出目录: {args.output}")
        print(f"[VERBOSE] LLM 模式: {'禁用' if args.no_llm else '启用'}")

    output_path = Path(args.output)
    output_path.mkdir(parents=True, exist_ok=True)

    if args.verbose:
        print(f"[VERBOSE] 输出目录已创建/验证: {output_path.resolve()}")

    try:
        from src.engine.pipeline import run_pipeline

        if args.verbose:
            print("[VERBOSE] 正在运行冲突检测流水线...")

        use_llm = not args.no_llm
        conflict_report = run_pipeline(
            args.input,
            use_llm=use_llm,
            use_mock=False
        )

        if args.verbose:
            print(f"[VERBOSE] 检测到 {len(conflict_report.conflicts)} 处冲突")

        if args.verbose:
            print("[VERBOSE] 正在生成报告...")

        from src.output.report_builder import generate_report
        result = generate_report(
            conflict_report,
            str(output_path)
        )

        pdf_path = result.get('pdf_path', 'unknown')
        png_path = result.get('timeline_path')

        print(f"✓ 冲突报告已生成: {pdf_path}")
        if png_path:
            print(f"✓ 时间轴图片已生成: {png_path}")

        if conflict_report.conflicts:
            print(f"\n摘要: 检测到 {len(conflict_report.conflicts)} 处时序冲突")
            for idx, conflict in enumerate(conflict_report.conflicts, 1):
                print(f"  [{idx}] {conflict.conflict_type.value}: {conflict.description}")
        else:
            print("\n摘要: 未发现时序冲突")

        return 0

    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())