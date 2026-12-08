"""导入前数据清洗：确定性规则修复，修不了的原样交给校验器拒绝。

设计立场（回应"太依赖大模型"）：
- 只规范化"表示"，不发明值、不改语义：负金额、越界状态、维度外键一概不碰；
- 纯函数、无模型调用：同一份数据洗两次结果必须一致（幂等）；
- 每次修复都记账（规则 + 列 + 原值 → 新值），供清洗报告与审计；
- 修不了的行进 unknown 清单，攒给离线规则发现，不阻塞、不猜测。

清洗顺序：NFKC 全角规范化 → 去首尾空白 → 按列类型修复（数字 / 金额 / 日期 / ID）。
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, List, Tuple

# 列类型表（与 importer 的 REQUIRED/OPTIONAL 列对齐）
INT_COLS = {"customer_id", "platform_id", "store_id", "order_status", "settlement_status", "payment_method"}
DEC_COLS = {"payment_amount", "total_amount", "discount_amount"}
DATE_COLS = {"order_date", "pay_date", "finish_date"}
ID_COLS = {"order_no", "platform_order_no"}

# 规则名 → 中文说明（报告里直接用）
RULE_NAMES = {
    "nfkc": "全角转半角",
    "trim": "去首尾空白",
    "space_remove": "移除数字中混入的空白",
    "currency": "剥离货币符号",
    "quote": "剥离引号",
    "thousand_sep": "移除千分位逗号",
    "date_cn": "中文日期标准化",
    "date_us": "美式日期标准化",
    "date_dot": "点分日期标准化",
    "date_no_seconds": "补全秒位",
    "weekday": "移除星期注释",
}

_RE_WEEKDAY = re.compile(r"[（(](?:周|星期)[一二三四五六日天][）)]")
_RE_CN_DATE = re.compile(r"^(\d{4})年(\d{1,2})月(\d{1,2})日\s*(.*)$")
_RE_CN_TIME = re.compile(r"^(\d{1,2})[:：点时](\d{2})分?$")
_RE_DOT_DATE = re.compile(r"^(\d{4})\.(\d{1,2})\.(\d{1,2})$")
_RE_US_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_RE_NO_SECONDS = re.compile(r"^(\d{4}-\d{1,2}-\d{1,2}) (\d{1,2}:\d{2})$")


def _hit(rule: str, hits: List[str]) -> None:
    if rule not in hits:
        hits.append(rule)


def _clean_int(s: str, hits: List[str]) -> str:
    new = re.sub(r"\s+", "", s)
    if new != s:
        _hit("space_remove", hits)
    return new


def _clean_dec(s: str, hits: List[str]) -> str:
    new = re.sub(r"\s+", "", s)
    if new != s:
        _hit("space_remove", hits)
    stripped = new.lstrip("¥￥")
    if stripped != new:
        _hit("currency", hits)
        new = stripped
    stripped = new.strip("\"'")
    if stripped != new:
        _hit("quote", hits)
        new = stripped
    if "," in new:
        new = new.replace(",", "")
        _hit("thousand_sep", hits)
    return new


def _clean_date(s: str, hits: List[str]) -> str:
    new = _RE_WEEKDAY.sub("", s)
    if new != s:
        _hit("weekday", hits)
    new = new.strip()

    m = _RE_CN_DATE.match(new)
    if m:
        y, mo, d, rest = m.groups()
        out = f"{int(y):04d}-{int(mo):02d}-{int(d):02d}"
        rest = rest.strip()
        if rest:
            t = _RE_CN_TIME.match(rest)
            if t:
                out += f" {int(t.group(1)):02d}:{int(t.group(2)):02d}:00"
            else:
                out += " " + rest
        _hit("date_cn", hits)
        return out

    m = _RE_DOT_DATE.match(new)
    if m:
        _hit("date_dot", hits)
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"

    m = _RE_US_DATE.match(new)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if a > 12 >= b:      # 第一段 >12 → 日/月/年
            d, mo = a, b
        else:                # 默认 月/日/年（演示数据 03/08/2025 = 3月8日）
            mo, d = a, b
        _hit("date_us", hits)
        return f"{y:04d}-{mo:02d}-{d:02d}"

    m = _RE_NO_SECONDS.match(new)
    if m:
        _hit("date_no_seconds", hits)
        return f"{m.group(1)} {m.group(2)}:00"

    return new


def clean_cell(col: str, raw: Any) -> Tuple[Any, List[str]]:
    """清洗单个单元格：返回 (新值, 命中规则列表)。修不了的原样返回。"""
    if raw is None:
        return None, []
    s = str(raw)
    if s == "":
        return s, []
    hits: List[str] = []

    new = unicodedata.normalize("NFKC", s)
    if new != s:
        _hit("nfkc", hits)
    stripped = new.strip()
    if stripped != new:
        _hit("trim", hits)
        new = stripped

    if col in INT_COLS:
        new = _clean_int(new, hits)
    elif col in DEC_COLS:
        new = _clean_dec(new, hits)
    elif col in DATE_COLS:
        new = _clean_date(new, hits)
    # ID / 未知列：只做 NFKC + trim，不删内部字符

    return new, hits


def clean_rows(rows: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """清洗整批行（不删行、不改行数）。

    返回 (清洗后的行, 报告)：
    report = {
      "rules": {规则名: 命中次数},
      "rule_names": {规则名: 中文说明},
      "repaired": [{"line": CSV行号, "changes": [{col, from, to, rules}]}],
      "unknown": [],  # 由导入器在校验失败后回填
    }
    """
    cleaned: List[Dict[str, Any]] = []
    report: Dict[str, Any] = {"rules": {}, "rule_names": RULE_NAMES, "repaired": [], "unknown": []}

    for line_no, row in enumerate(rows, start=2):
        new_row: Dict[str, Any] = {}
        changes: List[Dict[str, Any]] = []
        for col, raw in row.items():
            if col is None or isinstance(raw, list):  # DictReader 的越界列
                continue
            val, hits = clean_cell(col, raw)
            new_row[col] = val
            if hits and val != raw:
                changes.append({"col": col, "from": raw, "to": val, "rules": hits})
                for r in hits:
                    report["rules"][r] = report["rules"].get(r, 0) + 1
        if changes:
            report["repaired"].append({"line": line_no, "changes": changes})
        cleaned.append(new_row)

    return cleaned, report
