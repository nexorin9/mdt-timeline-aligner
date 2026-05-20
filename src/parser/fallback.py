"""手动输入降级路径模块"""
from typing import List, Optional
from datetime import datetime
import re

from .models import ConsultRecord, DependencyMention
from .validator import standardize_text, standardize_record


class ManualInputError(Exception):
    """手动输入异常"""
    pass


def prompt_consult_id() -> str:
    """提示输入会诊 ID"""
    while True:
        value = input("请输入会诊 ID（consult_id）: ").strip()
        if value:
            return value
        print("错误: consult_id 不能为空")


def prompt_dept_name() -> str:
    """提示输入科室名称"""
    while True:
        value = input("请输入科室名称（dept_name）: ").strip()
        if value:
            return value
        print("错误: dept_name 不能为空")


def prompt_doctor_name() -> str:
    """提示输入医生姓名"""
    while True:
        value = input("请输入医生姓名（doctor_name）: ").strip()
        if value:
            return value
        print("错误: doctor_name 不能为空")


def prompt_input_time() -> datetime:
    """提示输入录入时间"""
    while True:
        value = input("请输入录入时间（input_time，格式如 2024-01-15 10:30:00）: ").strip()
        try:
            for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
                try:
                    return datetime.strptime(value, fmt)
                except ValueError:
                    continue
            print("错误: 无法解析时间格式，请使用 2024-01-15 10:30:00 格式")
        except Exception:
            print("错误: 无法解析时间格式，请使用 2024-01-15 10:30:00 格式")


def prompt_record_content() -> str:
    """提示输入会诊记录正文"""
    print("请输入会诊记录正文（record_content，输入空行结束）:")
    lines = []
    while True:
        line = input()
        if line == "":
            if lines:
                break
            print("错误: record_content 不能为空")
            continue
        lines.append(line)
    return "\n".join(lines)


def prompt_dependency_mention() -> Optional[DependencyMention]:
    """提示输入依赖关系（可选）"""
    print("是否有依赖关系？（y/n）: ", end="")
    choice = input().strip().lower()
    if choice != "y" and choice != "yes":
        return None

    while True:
        source = input("请输入发起依赖的科室（source_dept）: ").strip()
        if source:
            break
        print("错误: source_dept 不能为空")

    while True:
        target = input("请输入被依赖的科室（target_dept）: ").strip()
        if target:
            if target == source:
                print("错误: source_dept 和 target_dept 不能相同")
                continue
            break
        print("错误: target_dept 不能为空")

    mention = input("请输入依赖表述（mention_text，如 待XX意见）: ").strip()
    raw = input("请输入原始依赖表述（raw_mention，如 等XX确认）: ").strip()

    return DependencyMention(
        source_dept=source,
        target_dept=target,
        mention_text=mention or raw,
        raw_mention=raw or mention,
    )


def input_single_record() -> ConsultRecord:
    """
    交互式输入单条会诊记录

    Returns:
        ConsultRecord: 会诊记录对象
    """
    print("\n=== 手动输入会诊记录 ===\n")

    consult_id = prompt_consult_id()
    dept_name = prompt_dept_name()
    doctor_name = prompt_doctor_name()
    input_time = prompt_input_time()
    record_content = prompt_record_content()
    dependency_mention = prompt_dependency_mention()

    record = ConsultRecord(
        consult_id=consult_id,
        dept_name=dept_name,
        doctor_name=doctor_name,
        input_time=input_time,
        record_content=record_content,
        dependency_mention=dependency_mention,
    )

    # 标准化
    record = standardize_record(record)

    return record


def input_multiple_records() -> List[ConsultRecord]:
    """
    交互式输入多条会诊记录

    Returns:
        List[ConsultRecord]: 会诊记录列表
    """
    print("\n=== 手动输入 MDT 会诊记录（多条）===\n")
    print("提示: 输入空会诊 ID 结束输入\n")

    records = []
    while True:
        print(f"\n--- 记录 #{len(records) + 1} ---")
        consult_id = input("请输入会诊 ID（留空结束）: ").strip()
        if not consult_id:
            break

        try:
            dept_name = prompt_dept_name()
            doctor_name = prompt_doctor_name()
            input_time = prompt_input_time()
            record_content = prompt_record_content()
            dependency_mention = prompt_dependency_mention()

            record = ConsultRecord(
                consult_id=consult_id,
                dept_name=dept_name,
                doctor_name=doctor_name,
                input_time=input_time,
                record_content=record_content,
                dependency_mention=dependency_mention,
            )
            record = standardize_record(record)
            records.append(record)
            print(f"✓ 记录已添加: {consult_id}")
        except KeyboardInterrupt:
            print("\n操作已取消")
            break
        except Exception as e:
            print(f"错误: {e}")
            print("请重新输入此记录")

    return records


def load_from_fallback() -> List[ConsultRecord]:
    """
    降级路径：交互式输入会诊记录

    当 JSON 文件读取失败时调用此函数

    Returns:
        List[ConsultRecord]: 会诊记录列表
    """
    print("\n⚠️ JSON 文件加载失败，进入手动输入模式")
    return input_multiple_records()