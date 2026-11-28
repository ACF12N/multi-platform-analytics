"""多轮对话记忆：从业务库读取最近 N 轮消息，组装为 LangChain 消息列表。"""
from typing import List

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from app import dao
from app.config import settings


def load_history_messages(session_id: str) -> List[BaseMessage]:
    """加载最近 MEMORY_TURNS 轮对话作为上下文。"""
    rows = dao.recent_text_messages(session_id, settings.MEMORY_TURNS)
    messages: List[BaseMessage] = []
    for row in rows:
        if row["role"] == "user":
            messages.append(HumanMessage(content=row["content"]))
        elif row["role"] == "assistant":
            messages.append(AIMessage(content=row["content"]))
    return messages
