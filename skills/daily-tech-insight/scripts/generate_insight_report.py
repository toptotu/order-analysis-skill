#!/usr/bin/env python3
"""Generate daily markdown reports from collected insight JSON."""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Dict, List, Tuple


ATTACK_HINTS = [
    "attack",
    "threat",
    "exploit",
    "malware",
    "ransomware",
    "phishing",
    "breach",
    "wiper",
    "botnet",
    "zero-day",
    "漏洞",
    "攻击",
    "威胁",
    "入侵",
    "勒索",
]

DEFENSE_HINTS = [
    "defense",
    "detection",
    "mitigation",
    "resilience",
    "security-by-design",
    "zero trust",
    "hardening",
    "防御",
    "检测",
    "缓解",
    "韧性",
]

GOVERNANCE_HINTS = [
    "guideline",
    "principle",
    "standard",
    "regulation",
    "policy",
    "framework",
    "指南",
    "原则",
    "标准",
    "监管",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate markdown insight reports from raw JSON.")
    parser.add_argument("--input", required=True, help="Path to insight_raw.json.")
    parser.add_argument("--report", required=True, help="Path to daily_insight_report.md.")
    parser.add_argument("--brief", required=True, help="Path to executive_brief.md.")
    parser.add_argument("--trend-log", required=True, help="Path to trend_log.md.")
    return parser.parse_args()


def load_payload(path: Path) -> Dict[str, object]:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def to_day(generated_at: str) -> str:
    if not generated_at:
        return dt.datetime.utcnow().strftime("%Y-%m-%d")
    # Handle `...Z` and `...+00:00`.
    cleaned = generated_at.replace("Z", "+00:00")
    try:
        return dt.datetime.fromisoformat(cleaned).date().isoformat()
    except ValueError:
        return dt.datetime.utcnow().strftime("%Y-%m-%d")


def corpus(item: Dict[str, str]) -> str:
    return f"{item.get('title', '')} {item.get('summary', '')}".lower()


def pick_top(items: List[Dict[str, str]], limit: int) -> List[Dict[str, str]]:
    return items[: max(0, limit)]


def pick_by_hints(items: List[Dict[str, str]], hints: List[str], limit: int) -> List[Dict[str, str]]:
    result: List[Dict[str, str]] = []
    for item in items:
        c = corpus(item)
        if any(h in c for h in hints):
            result.append(item)
        if len(result) >= limit:
            break
    return result


def item_line(item: Dict[str, str]) -> str:
    title = item.get("title", "Untitled")
    source = item.get("source", "unknown")
    published = item.get("published_at", "")[:10]
    url = item.get("url", "")
    return f"- [{title}]({url})（来源: {source}, 时间: {published}）"


def infer_topic_summary(topic: Dict[str, object]) -> Tuple[List[str], List[str], List[str], List[str], List[str], List[str]]:
    merged = topic.get("merged_timeline", [])
    if not isinstance(merged, list):
        merged = []

    top_items = pick_top(merged, 5)
    attack_items = pick_by_hints(merged, ATTACK_HINTS, 3)
    defense_items = pick_by_hints(merged, DEFENSE_HINTS, 3)
    governance_items = pick_by_hints(merged, GOVERNANCE_HINTS, 2)
    research_items = [item for item in merged if item.get("source") == "arxiv"][:3]

    fact_lines = [item_line(item) for item in top_items]
    if not fact_lines:
        fact_lines = ["- 当日暂无足够公开信号（证据不足，建议扩大时间窗到 3 天）。"]

    progress_lines: List[str] = []
    if research_items:
        progress_lines.extend(item_line(item) for item in research_items)
    if defense_items:
        progress_lines.extend(item_line(item) for item in defense_items[:2])
    if not progress_lines:
        progress_lines = ["- 未观察到明确的新技术/新方法信号（证据不足）。"]

    risk_lines: List[str] = []
    if attack_items:
        risk_lines.extend(item_line(item) for item in attack_items)
    elif governance_items:
        risk_lines.extend(item_line(item) for item in governance_items)
    else:
        risk_lines = ["- 未发现清晰的攻击模式变化信号（证据不足）。"]

    impact_lines: List[str] = []
    if attack_items:
        impact_lines.append("- **对安全运营**：建议提高对应威胁场景的监控优先级，并做针对性告警压测。")
    if governance_items:
        impact_lines.append("- **对研发/架构**：政策与标准侧信号增强，需提前做安全内生化能力对齐。")
    if defense_items or research_items:
        impact_lines.append("- **对技术路线**：可评估将新方法纳入 PoC，验证性能收益与落地成本。")
    if not impact_lines:
        impact_lines.append("- 当前证据有限，建议先执行低成本监测，避免过度资源投入。")

    action_lines = [
        "- 24h 内：确认本主题相关资产清单，补齐关键监控与日志留存。",
        "- 48h 内：针对高相关信号做一次威胁建模/差距评估，形成可追踪任务。",
        "- 72h 内：输出一页决策简报，明确“继续观察 / 立即投入 / 暂缓”结论。",
    ]
    return fact_lines, progress_lines, risk_lines, impact_lines, action_lines, [i.get("title", "") for i in top_items[:2]]


def build_report(payload: Dict[str, object]) -> Tuple[str, str, str]:
    generated_at = str(payload.get("generated_at", ""))
    day = to_day(generated_at)
    lookback_days = payload.get("lookback_days", 1)
    results = payload.get("results", [])
    if not isinstance(results, list):
        results = []

    report_lines = [
        f"# 每日技术洞察报告（{day}）",
        "",
        "## 运行概览",
        f"- 生成时间（UTC）: {generated_at or 'N/A'}",
        f"- 回看窗口: {lookback_days} 天",
        f"- 主题数量: {len(results)}",
        "",
        "> 说明：以下内容按“**事实**（有来源证据）”与“**推断**（基于事实的分析）”分开陈述。",
        "",
    ]

    brief_lines = [
        f"# Executive Brief（{day}）",
        "",
        "- 今日重点：",
    ]
    brief_count = 0

    trend_lines = [
        f"## {day}",
    ]

    for topic in results:
        if not isinstance(topic, dict):
            continue
        topic_name = str(topic.get("topic", "未命名主题"))
        stats = topic.get("stats", {})
        if not isinstance(stats, dict):
            stats = {}
        total_signals = int(stats.get("merged_timeline", 0) or 0)
        errors = topic.get("errors", [])
        if not isinstance(errors, list):
            errors = []

        facts, progress, risks, impacts, actions, brief_titles = infer_topic_summary(topic)

        report_lines.extend(
            [
                f"## 主题：{topic_name}",
                "",
                "### 事实",
                f"- 信号总量: {total_signals}",
                *facts,
                "",
                "### 推断",
                "#### 技术进展/新方法",
                *progress,
                "",
                "#### 攻击模式或风险变化",
                *risks,
                "",
                "#### 影响评估（业务/研发/安全运营）",
                *impacts,
                "",
                "### 72 小时行动建议",
                *actions,
                "",
            ]
        )

        if errors:
            report_lines.extend(["### 数据采集告警", *[f"- {e}" for e in errors], ""])

        # Keep executive brief <= 12 bullets.
        if brief_count < 12:
            brief_lines.append(f"- [{topic_name}] 信号量 {total_signals}，建议关注：{'；'.join(t for t in brief_titles if t) or '证据不足，扩窗观察'}。")
            brief_count += 1
        if brief_count < 12 and total_signals == 0:
            brief_lines.append(f"- [{topic_name}] 今日公开信号不足，建议将时间窗扩至 3 天并补充行业报告源。")
            brief_count += 1

        trend_lines.extend(
            [
                f"- 主题: {topic_name}",
                f"- 新信号: {total_signals} 条",
                f"- 与昨日相比变化: 待结合上一日记录复核（当前脚本不做跨日量化对比）",
                f"- 需跟踪事项: {'；'.join(t for t in brief_titles if t) or '无高置信度新增事项'}",
            ]
        )

    if brief_count == 0:
        brief_lines.append("- 今日无有效信号，建议扩大时间窗或调整关键词。")

    report_text = "\n".join(report_lines).strip() + "\n"
    brief_text = "\n".join(brief_lines).strip() + "\n"
    trend_text = "\n".join(trend_lines).strip() + "\n\n"
    return report_text, brief_text, trend_text


def append_trend(path: Path, text: str) -> None:
    if not path.exists():
        path.write_text("# 趋势连续观察记录\n\n", encoding="utf-8")
    with path.open("a", encoding="utf-8") as file:
        file.write(text)


def main() -> int:
    args = parse_args()
    input_path = Path(args.input)
    report_path = Path(args.report)
    brief_path = Path(args.brief)
    trend_path = Path(args.trend_log)

    payload = load_payload(input_path)
    report_text, brief_text, trend_text = build_report(payload)

    report_path.write_text(report_text, encoding="utf-8")
    brief_path.write_text(brief_text, encoding="utf-8")
    append_trend(trend_path, trend_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
