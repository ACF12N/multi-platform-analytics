"""汇总三份结果生成评测报告（论文第 6 章数据）。

输入: eval_set.json / results.json / walkthrough_results.json / perf_sql_results.json
输出: 评测报告.md
用法: python report.py
"""
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent


def load(name):
    p = BASE / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def pct(n, d):
    return f"{100 * n / d:.1f}%" if d else "-"


def main():
    eset = load("eval_set.json")
    res = load("results.json")
    walk = load("walkthrough_results.json")
    perf = load("perf_sql_results.json")
    if not eset or not res:
        raise SystemExit("eval_set.json / results.json 缺失")

    t = res["summary"]["total"]
    lat = res["summary"]["latency_ms"]
    items = res["records"]
    by_id = {it["id"]: it for it in eset["items"]}
    fails = [r for r in items if not r.get("lenient")]
    lats = sorted(r["latency_ms"] for r in items if r.get("latency_ms"))
    p95 = lats[int(len(lats) * 0.95)] if lats else 0

    L = []
    L.append("# 问句评测与系统测试报告\n")
    L.append(f"生成时间: {datetime.now():%Y-%m-%d %H:%M}；"
             f"评测样本: {t['n']} 条真实业务问句（标准 SQL 由开发编写并经库端校验）。\n")

    # 1 构成
    L.append("## 1. 评测集构成\n")
    fam = Counter(r["family"] for r in items)
    dif = Counter(r["difficulty"] for r in items)
    L.append("| 维度 | 分布 |")
    L.append("|---|---|")
    L.append("| 按主题族 | " + "；".join(f"{k} {v}条" for k, v in fam.items()) + " |")
    L.append("| 按难度 | " + "；".join(f"{k} {v}条" for k, v in dif.items()) + " |")
    L.append(f"| 业务口径 | {eset['meta']['gmv_rule']}；时间范围 "
             f"{eset['meta']['period']}；数据库 {eset['meta']['db']} |\n")

    # 2 总体指标
    L.append("## 2. 总体评测结果\n")
    L.append("| 指标 | 数值 | 说明 |")
    L.append("|---|---|---|")
    L.append(f"| 有效应答率 | {pct(t['responded'], t['n'])} "
             f"({t['responded']}/{t['n']}) | 拿到流式回答 |")
    L.append(f"| 执行成功率 | {pct(t['executed'], t['n'])} "
             f"({t['executed']}/{t['n']}) | 生成 SQL 并被守卫放行执行 |")
    L.append(f"| SQL 执行正确率 | {pct(t['sql_exec_ok'], t['executed'])} "
             f"({t['sql_exec_ok']}/{t['executed']}) | 语法执行无错 |")
    L.append(f"| 结果完全一致率 (strict) | {pct(t['strict'], t['n'])} "
             f"({t['strict']}/{t['n']}) | 与标准结果逐值完全一致 |")
    L.append(f"| 结果正确率 (lenient) | {pct(t['lenient'], t['n'])} "
             f"({t['lenient']}/{t['n']}) | 关键数值正确（允许多返回列、比率×100） |")
    L.append(f"| 平均响应时间 | {lat['avg']} ms | p50 {lat['p50']} ms，"
             f"p95 {p95} ms，最大 {lat['max']} ms（承诺 ≤15 s） |\n")

    # 3 按族/按难度
    L.append("## 3. 分主题族与分难度结果\n")
    fam_t = defaultdict(lambda: Counter())
    dif_t = defaultdict(lambda: Counter())
    for r in items:
        for k in ("responded", "executed", "sql_exec_ok", "strict", "lenient"):
            if r.get(k):
                fam_t[r["family"]][k] += 1
                dif_t[r["difficulty"]][k] += 1
    L.append("| 主题族 | 条数 | 执行率 | SQL正确 | strict | **lenient** | 平均延迟 |")
    L.append("|---|---|---|---|---|---|---|")
    for f, n in fam.items():
        c = fam_t[f]
        avg = int(sum(r["latency_ms"] for r in items
                      if r["family"] == f and r.get("latency_ms")) / max(
                          1, sum(1 for r in items if r["family"] == f
                                 and r.get("latency_ms"))))
        L.append(f"| {f} | {n} | {pct(c['executed'], n)} | {pct(c['sql_exec_ok'], n)} "
                 f"| {pct(c['strict'], n)} | **{pct(c['lenient'], n)}** | {avg} ms |")
    L.append("")
    L.append("| 难度 | 条数 | strict | lenient | 平均延迟 |")
    L.append("|---|---|---|---|---|")
    for d, n in dif.items():
        c = dif_t[d]
        avg = int(sum(r["latency_ms"] for r in items
                      if r["difficulty"] == d and r.get("latency_ms")) / max(
                          1, sum(1 for r in items if r["difficulty"] == d
                                 and r.get("latency_ms"))))
        L.append(f"| {d} | {n} | {pct(c['strict'], n)} | {pct(c['lenient'], n)} | {avg} ms |")
    L.append("")

    # 4 失败样本
    L.append("## 4. 未通过样本（lenient 失败）\n")
    if not fails:
        L.append("无。\n")
    else:
        L.append("| ID | 族 | 问题 | 错误类型 |")
        L.append("|---|---|---|---|")
        for r in fails:
            q = by_id.get(r["id"], {}).get("question", "")[:30]
            err = r.get("error") or r.get("fatal") or \
                (r.get("model_err") if not r.get("sql_exec_ok") else None) or \
                (r.get("gold_err") if r.get("gold_err") else None) or "-"
            L.append(f"| {r['id']} | {r['family']} | {q}… | {str(err)[:50]} |")
        L.append("")

    # 5 SQL 性能
    if perf:
        ps = perf["summary"]
        L.append("## 5. SQL 执行性能（200 条标准 SQL × 3 轮，纯数据库计时）\n")
        L.append(f"成功 {ps['ok']}/{ps['total']}；平均 **{ps['avg_ms']} ms**，"
                 f"p50 {ps['p50_ms']} ms，p95 {ps['p95_ms']} ms，"
                 f"最大 {ps['max_ms']} ms，最小 {ps['min_ms']} ms。\n")

    # 6 走查
    if walk:
        w = walk["summary"]
        L.append("## 6. 单人可用性走查（10 任务）\n")
        L.append("| 任务 | 轮数 | 成功 | 各轮延迟(ms) | 图表 |")
        L.append("|---|---|---|---|---|")
        for r in walk["records"]:
            ok = "✓" if r["ok"] else "✗"
            lats_s = " / ".join(str(t2["latency_ms"]) for t2 in r["turns"])
            ch = sum(t2["charts"] for t2 in r["turns"])
            L.append(f"| {r['id']} {r['name']} | {len(r['turns'])} | {ok} "
                     f"| {lats_s} | {ch} |")
        L.append("")
        L.append(f"**完成率 {w['completion_rate']}%**"
                 f"（目标 100%）；平均交互轮数 **{w['avg_turns_per_task']}**"
                 f"（目标 ≤{w['targets']['avg_turns_max']}）；"
                 f"总图表 {w['charts_total']} 张；轮延迟 avg {w['latency_ms']['avg']} ms / "
                 f"p50 {w['latency_ms']['p50']} / p95 {w['latency_ms']['p95']} / "
                 f"max {w['latency_ms']['max']}。\n")

    # 7 论文可用结论
    L.append("## 7. 可直接引用的结论句\n")
    L.append(f"- {t['n']} 条问句评测中，系统有效应答率 {pct(t['responded'], t['n'])}，"
             f"SQL 执行正确率 {pct(t['sql_exec_ok'], t['executed'])}，"
             f"结果正确率（lenient）**{pct(t['lenient'], t['n'])}**。")
    L.append(f"- 端到端平均响应 {lat['avg']} ms（p95 {p95} ms），"
             f"满足开题承诺的 ≤15 s。")
    if perf:
        L.append(f"- 200 条标准 SQL 平均执行 {ps['avg_ms']} ms，"
                 f"最慢 {ps['max_ms']} ms，远低于 10 s 超时上限。")
    if walk:
        L.append(f"- 10 项走查任务完成率 {w['completion_rate']}%，"
                 f"平均交互 {w['avg_turns_per_task']} 轮（目标 ≤3）。")

    out = BASE / "评测报告.md"
    out.write_text("\n".join(L), encoding="utf-8")
    print(f"SAVED {out}")


if __name__ == "__main__":
    main()
