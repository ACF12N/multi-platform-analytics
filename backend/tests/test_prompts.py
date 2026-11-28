"""提示词与配置测试（S4）：口径、8 表文档化、MySQL 5.7 规则、few-shot 合规。"""
import re

from app.agent.prompts import CHART_PROMPT, SYSTEM_PROMPT
from app.config import settings


def test_all_eight_tables_documented():
    for t in [
        "dim_platform",
        "dim_store",
        "dim_category",
        "dim_product",
        "dim_customer",
        "fact_orders",
        "fact_order_items",
        "fact_settlement",
    ]:
        assert t in SYSTEM_PROMPT, t


def test_gmv口径含退款单状态5():
    assert "IN (1, 2, 3, 5)" in SYSTEM_PROMPT
    assert "order_status = 5" in SYSTEM_PROMPT  # 退款率分子


def test_mysql57_restrictions():
    assert "MySQL 5.7" in SYSTEM_PROMPT
    assert "multi_platform_dw" in SYSTEM_PROMPT
    assert "WITH/CTE" in SYSTEM_PROMPT
    assert "窗口函数" in SYSTEM_PROMPT


def test_fewshot_sql_is_57_safe_and_new口径():
    sqls = re.findall(r"```sql\n(.*?)```", SYSTEM_PROMPT, re.S)
    assert len(sqls) == 3
    for s in sqls:
        assert not re.search(r"\bWITH\b", s, re.I), s[:60]
        assert not re.search(r"\b(ROW_NUMBER|RANK|DENSE_RANK|OVER)\b", s, re.I), s[:60]
        assert "IN (1, 2, 3, 5)" in s
        # 别名必须英文 snake_case（图表用）
        assert not re.search(r"AS\s+[一-鿿]", s), s[:60]


def test_chart_prompt_rules():
    for key in ["bar", "line", "pie", "table", "x_field", "y_fields", "y_names", "title"]:
        assert key in CHART_PROMPT


def test_settings_load_from_env():
    assert settings.llm_key_configured is True
    assert settings.DW_DB_URL.startswith("mysql+pymysql://")
    assert settings.APP_DB_URL.startswith("mysql+pymysql://")
    assert settings.SQL_ROW_LIMIT > 0
    assert settings.SQL_TIMEOUT_MS > 0
    assert 4 <= len(settings.SUGGESTIONS) <= 6
    assert all(isinstance(s, str) and s for s in settings.SUGGESTIONS)
