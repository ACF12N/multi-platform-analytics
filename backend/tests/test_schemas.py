"""请求模型校验测试。"""
import pytest

from app.schemas import ChatRequest


def test_question_empty_rejected():
    with pytest.raises(ValueError, match="不能为空"):
        ChatRequest(question="   ").validated_question()


def test_question_too_long_rejected():
    with pytest.raises(ValueError, match="500"):
        ChatRequest(question="问" * 501).validated_question()


def test_question_ok_stripped():
    assert ChatRequest(question="  各平台GMV对比  ").validated_question() == "各平台GMV对比"
