"""SQL 安全守卫：智能体生成的 SQL 在执行前必须通过校验与包装。

三道防线中的第二道（第一道是提示词约束，第三道是数据库只读账号）：
1. 只允许单条语句；
2. 必须以 SELECT 开头（当前数据库为 MySQL 5.7，不支持 CTE，WITH 一并拒绝并提示改写）；
3. 危险关键字黑名单（写操作 / DDL / 文件读写 / 锁与耗时函数一律拒绝）；
4. 强制行数上限与查询超时（包子查询 + Optimizer Hint）。

黑名单先剥离字符串字面量与注释，再做整词匹配：
- SELECT 'DROP TABLE x'、注释里提到 UPDATE 都不会误报；
- REPLACE() 是合法字符串函数，黑名单刻意不含 REPLACE
  （REPLACE INTO 这类写语句会被首关键字校验拦下）。
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import sqlparse

# 危险关键字（整词匹配，大小写不敏感）
_FORBIDDEN_PATTERN = re.compile(
    r"\b("
    r"INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|GRANT|REVOKE|CREATE|"
    r"MERGE|CALL|EXEC|EXECUTE|HANDLER|PREPARE|SET|LOCK|UNLOCK|RENAME|"
    r"OUTFILE|DUMPFILE|LOAD_FILE|INTO|BENCHMARK|SLEEP|GET_LOCK"
    r")\b",
    re.IGNORECASE,
)

# 末尾 LIMIT 行数：LIMIT n / LIMIT offset, n / LIMIT n OFFSET m
_LIMIT_TAIL_RE = re.compile(
    r"\bLIMIT\s+(\d+)(?:\s*,\s*(\d+))?(?:\s+OFFSET\s+\d+)?\s*$",
    re.IGNORECASE,
)


@dataclass
class GuardResult:
    ok: bool
    sql: str = ""
    error: str = ""


def check_and_wrap(sql: str, row_limit: int, timeout_ms: int) -> GuardResult:
    """校验并生成最终执行 SQL。"""
    if not sql or not sql.strip():
        return GuardResult(ok=False, error="SQL 为空")

    raw = sql.strip().rstrip(";").strip()

    # 1. 禁止多语句（去掉结尾分号后，内部不应再出现分号）
    if ";" in raw:
        return GuardResult(ok=False, error="只允许执行单条 SELECT 语句，检测到多条语句")

    statements = [s for s in sqlparse.parse(raw) if s.value.strip()]
    if len(statements) != 1:
        return GuardResult(ok=False, error="只允许执行单条 SELECT 语句")

    # 2. 首关键字必须是 SELECT；CTE 在 MySQL 5.7 不支持，给出可执行的改写提示
    first_keyword = statements[0].token_first(skip_ws=True, skip_cm=True)
    first_word = first_keyword.value.upper() if first_keyword is not None else ""
    if first_word == "WITH":
        return GuardResult(
            ok=False, error="当前数据库为 MySQL 5.7，不支持 WITH/CTE，请改写为子查询后重试"
        )
    if first_word != "SELECT":
        return GuardResult(
            ok=False, error=f"只允许 SELECT 查询，检测到以 {first_word} 开头的语句"
        )

    # 3. 危险关键字黑名单（先剥离字符串与注释，避免误报）
    check_text = _strip_strings_and_comments(raw)
    hit = _FORBIDDEN_PATTERN.search(check_text)
    if hit:
        return GuardResult(
            ok=False,
            error=f"SQL 中包含被禁止的关键字: {hit.group(1).upper()}，本系统只允许只读查询",
        )

    # 4. 行数上限 + 超时 Hint：统一包子查询；内层已有且可信的 LIMIT 原样保留
    hint = f"/*+ MAX_EXECUTION_TIME({int(timeout_ms)}) */"
    if _trusted_limit(raw, row_limit):
        safe_sql = f"SELECT {hint} * FROM ({raw}) AS _guard_sub"
    else:
        safe_sql = f"SELECT {hint} * FROM ({raw}) AS _guard_sub LIMIT {int(row_limit)}"
    return GuardResult(ok=True, sql=safe_sql)


def _trusted_limit(raw: str, row_limit: int) -> bool:
    """末尾 LIMIT 是否存在且行数不超过上限；超限视为不可信，外层再包一层 LIMIT。"""
    m = _LIMIT_TAIL_RE.search(raw)
    if not m:
        return False
    rows = int(m.group(2)) if m.group(2) else int(m.group(1))
    return rows <= int(row_limit)


def _strip_strings_and_comments(sql: str) -> str:
    """去掉字符串字面量与注释，仅保留 SQL 结构文本用于关键字检测。"""
    pieces = []
    for stmt in sqlparse.parse(sql):
        for token in stmt.flatten():
            if token.ttype in sqlparse.tokens.Literal.String:
                continue
            if token.ttype in sqlparse.tokens.Comment:
                continue
            pieces.append(token.value)
    return " ".join(pieces)
