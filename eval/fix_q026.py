"""单点修复 Q026 破损块: body = old + old + chr(10) (多一个空行导致奇数)."""
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

P = Path(__file__).resolve().parent / "qfam_platform_time.py"
text = P.read_text(encoding="utf-8")
Q = "各平台配置的核心下单时段"
m = re.search(r'add\(\s*"(?P<fam>[^"]+)",\s*"(?P<diff>[^"]+)",\s*"' + re.escape(Q) + r'",\s*"""', text)
assert m, "locate fail"
body_end = text.find("\n    add(", m.end())
assert body_end != -1
body = text[m.end():body_end]
if body.endswith("\n"):
    body = body[:-1]
assert len(body) % 2 == 0, f"still odd {len(body)}"
half = len(body) // 2
old = body[:half]
assert body[half:] == old, "not doubled"
assert old.startswith("\n") and "SELECT" in old
rebuilt = f'add("{m.group("fam")}", "{m.group("diff")}", "{Q}", """' + old + '""")'
text = text[: m.start()] + rebuilt + text[body_end:]
P.write_text(text, encoding="utf-8")

import py_compile

py_compile.compile(str(P), doraise=True)
print("Q026_FIXED SYNTAX_OK")
