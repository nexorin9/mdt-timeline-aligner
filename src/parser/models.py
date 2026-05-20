"""数据模型定义 - MDT 会诊记录与依赖关系"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator


class DependencyMention(BaseModel):
    """依赖关系提及"""
    source_dept: str = Field(..., description="发起依赖的科室")
    target_dept: str = Field(..., description="被依赖的科室")
    mention_text: str = Field(..., description="原文表述，如「待B科意见」")
    raw_mention: str = Field(..., description="原始依赖表述（含「等」「待」等关键词）")


class ConsultRecord(BaseModel):
    """单条 MDT 会诊记录"""
    consult_id: str = Field(..., description="会诊 ID，非空")
    dept_name: str = Field(..., description="科室名称")
    doctor_name: str = Field(..., description="医生姓名")
    input_time: datetime = Field(..., description="录入时间，ISO8601 格式")
    record_content: str = Field(..., description="会诊记录正文")
    dependency_mention: Optional[DependencyMention] = Field(None, description="依赖关系提及（可选）")

    @field_validator("consult_id")
    @classmethod
    def consult_id_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("consult_id 不能为空")
        return v.strip()

    @field_validator("input_time", mode="before")
    @classmethod
    def parse_input_time(cls, v):
        if isinstance(v, str):
            # 支持多种时间格式
            for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
                try:
                    return datetime.strptime(v, fmt)
                except ValueError:
                    continue
            raise ValueError(f"无法解析时间格式: {v}")
        return v

    def to_normalized_dict(self) -> dict:
        """输出标准化字典"""
        data = self.model_dump()
        data["input_time"] = self.input_time.isoformat()
        if self.dependency_mention:
            data["dependency_mention"] = self.dependency_mention.model_dump()
        return data