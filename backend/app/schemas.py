"""请求/响应 Pydantic 模型。"""
from typing import List, Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(..., description="用户提问")

    def validated_question(self) -> str:
        q = (self.question or "").strip()
        if not q:
            raise ValueError("问题不能为空")
        if len(q) > 500:
            raise ValueError("问题长度不能超过500字")
        return q


class SendResult(BaseModel):
    message_id: int


class ErrorResult(BaseModel):
    msg: str


__all__ = ["ChatRequest", "SendResult", "ErrorResult", "BaseModel", "List", "Optional"]
