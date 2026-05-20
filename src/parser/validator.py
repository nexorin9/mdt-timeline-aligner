"""字段校验与数据标准化模块"""
from datetime import datetime
from typing import List, Tuple, Optional
import re

from .models import ConsultRecord, DependencyMention


class ValidationError(Exception):
    """校验失败异常"""
    pass


def validate_consult_record(record: ConsultRecord) -> List[ValidationError]:
    """
    校验单条会诊记录

    Args:
        record: ConsultRecord 实例

    Returns:
        List[ValidationError]: 错误列表，为空表示校验通过
    """
    errors = []

    # consult_id 已在模型中校验非空，此处检查长度
    if len(record.consult_id) > 100:
        errors.append(ValidationError("consult_id 长度不能超过 100"))

    # dept_name 校验
    if not record.dept_name or not record.dept_name.strip():
        errors.append(ValidationError("dept_name 不能为空"))
    elif len(record.dept_name) > 50:
        errors.append(ValidationError("dept_name 长度不能超过 50"))

    # doctor_name 校验
    if not record.doctor_name or not record.doctor_name.strip():
        errors.append(ValidationError("doctor_name 不能为空"))
    elif len(record.doctor_name) > 50:
        errors.append(ValidationError("doctor_name 长度不能超过 50"))

    # record_content 校验
    if not record.record_content or not record.record_content.strip():
        errors.append(ValidationError("record_content 不能为空"))
    elif len(record.record_content) > 5000:
        errors.append(ValidationError("record_content 长度不能超过 5000"))

    return errors


def validate_dependency_mention(dep: DependencyMention) -> List[ValidationError]:
    """
    校验依赖关系提及

    Args:
        dep: DependencyMention 实例

    Returns:
        List[ValidationError]: 错误列表
    """
    errors = []

    if not dep.source_dept or not dep.source_dept.strip():
        errors.append(ValidationError("source_dept 不能为空"))

    if not dep.target_dept or not dep.target_dept.strip():
        errors.append(ValidationError("target_dept 不能为空"))

    if dep.source_dept == dep.target_dept:
        errors.append(ValidationError("source_dept 和 target_dept 不能相同"))

    if not dep.mention_text or not dep.mention_text.strip():
        errors.append(ValidationError("mention_text 不能为空"))

    return errors


def validate_records_batch(records: List[ConsultRecord]) -> Tuple[List[ConsultRecord], List[dict]]:
    """
    批量校验会诊记录，返回通过和失败的记录

    Args:
        records: 会诊记录列表

    Returns:
        Tuple[List[ConsultRecord], List[dict]]: (通过校验的记录, 失败记录及错误信息)
    """
    valid_records = []
    invalid_records = []

    for record in records:
        errors = validate_consult_record(record)
        if errors:
            invalid_records.append({
                "consult_id": record.consult_id,
                "errors": [str(e) for e in errors]
            })
        else:
            valid_records.append(record)

    return valid_records, invalid_records


def standardize_time_format(dt: datetime) -> str:
    """
    统一时间格式为 ISO8601

    Args:
        dt: datetime 对象

    Returns:
        str: ISO8601 格式字符串
    """
    return dt.strftime("%Y-%m-%dT%H:%M:%S")


def standardize_text(text: str) -> str:
    """
    文本标准化：去除多余空白、统一编码

    Args:
        text: 原始文本

    Returns:
        str: 标准化后的文本
    """
    if not text:
        return ""

    # 去除首尾空白
    text = text.strip()

    # 将多个空白字符替换为单个空格（保留换行符）
    text = re.sub(r"[ \t]+", " ", text)

    # 将换行符统一为 \n
    text = re.sub(r"\r\n|\r", "\n", text)

    # 去除连续超过两个换行符的情况
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text


def standardize_record(record: ConsultRecord) -> ConsultRecord:
    """
    标准化单条记录

    Args:
        record: 原始记录

    Returns:
        ConsultRecord: 标准化后的记录
    """
    # 创建副本
    data = record.model_dump()

    # 标准化文本字段
    data["dept_name"] = standardize_text(data["dept_name"])
    data["doctor_name"] = standardize_text(data["doctor_name"])
    data["record_content"] = standardize_text(data["record_content"])

    # 标准化依赖关系
    if data.get("dependency_mention"):
        dep_data = data["dependency_mention"]
        dep_data["mention_text"] = standardize_text(dep_data.get("mention_text", ""))
        dep_data["raw_mention"] = standardize_text(dep_data.get("raw_mention", ""))
        data["dependency_mention"] = dep_data

    return ConsultRecord(**data)