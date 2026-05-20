"""JSON 文件读取模块"""
import json
from pathlib import Path
from typing import List, Optional
from .models import ConsultRecord


class JSONLoadError(Exception):
    """JSON 加载失败异常"""
    pass


class FileNotFoundError(JSONLoadError):
    """文件不存在"""
    pass


class JSONDecodeError(JSONLoadError):
    """JSON 解析失败"""
    pass


def load_json_file(file_path: str) -> List[dict]:
    """
    读取 JSON 文件并解析为字典列表

    Args:
        file_path: JSON 文件路径

    Returns:
        List[dict]: 解析后的字典列表

    Raises:
        FileNotFoundError: 文件不存在
        JSONDecodeError: JSON 格式错误
        JSONLoadError: 其他加载错误
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")

    if not path.is_file():
        raise JSONLoadError(f"路径不是文件: {file_path}")

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise JSONDecodeError(f"JSON 解析失败: {e}")
    except Exception as e:
        raise JSONLoadError(f"加载文件失败: {e}")

    # 处理包装格式 {"records": [...]} 或 {"consult_id": ..., "records": [...]}
    if isinstance(data, dict) and "records" in data:
        data = data["records"]

    if not isinstance(data, list):
        raise JSONLoadError(f"JSON 根节点必须是数组，实际类型: {type(data).__name__}")

    return data


def load_consult_records(file_path_or_data):
    """
    读取 JSON 文件并转换为 ConsultRecord 列表，或直接转换字典列表

    Args:
        file_path_or_data: JSON 文件路径或已经解析好的字典列表

    Returns:
        List[ConsultRecord]: 会诊记录列表

    Raises:
        FileNotFoundError: 文件不存在
        JSONDecodeError: JSON 格式错误
        JSONLoadError: 其他加载错误
    """
    if isinstance(file_path_or_data, list):
        raw_data = file_path_or_data
    else:
        raw_data = load_json_file(file_path_or_data)

    records = []

    for i, item in enumerate(raw_data):
        try:
            record = ConsultRecord(**item)
            records.append(record)
        except Exception as e:
            raise JSONLoadError(f"第 {i+1} 条记录解析失败: {e}")

    return records


def load_json_or_empty(file_path: str) -> List[dict]:
    """
    读取 JSON 文件，文件不存在时返回空列表（不抛异常）

    Args:
        file_path: JSON 文件路径

    Returns:
        List[dict]: 解析后的字典列表，文件不存在时返回空列表
    """
    try:
        return load_json_file(file_path)
    except FileNotFoundError:
        return []
    except JSONLoadError:
        return []