#!/usr/bin/env python3
"""Render one broad-impact daily briefing as a standalone HTML file.

The briefing is not an industry card: it has no three-dimension scores and no
profit-transmission gate. It lists events whose reach is wide enough that the
direction may be unknown, but the user still needs to know them in advance.
"""

import argparse
from datetime import date, datetime, timedelta, timezone
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

TZ = timezone(timedelta(hours=8))
STATUS_CLASS = {"已发生": "done", "进行中": "live", "已排期": "plan"}
DIRECTIONS = {"利多": "up", "利空": "down", "不确定": "unk", "分化": "split"}
BANNED = ("免责", "仅供参考", "不构成投资建议")
EMPTY_WORDS = ("值得关注", "或迎", "市场聚焦", "拭目以待", "引发关注")


def plain_check(value, field):
    for word in EMPTY_WORDS:
        if word in value:
            raise ValueError(f"{field} 不写空话「{word}」")


def h(value):
    return escape(str(value), quote=True)


def refs(ids=()):
    if not ids:
        return ""
    links = "".join(
        f'<a href="#source-{h(key)}" aria-label="来源 {h(key)}">{h(key)}</a>' for key in ids
    )
    return f'<span class="refs">{links}</span>'


def parse_time(value):
    try:
        moment = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(f"时间须为 ISO 格式: {value}")
    if moment.tzinfo is None:
        raise ValueError(f"时间须带时区偏移，例如 2026-11-20T08:30:00+08:00: {value}")
    return moment.astimezone(TZ)


def window_of(data):
    report = date.fromisoformat(data["date"])
    if report.isoformat() != data["date"]:
        raise ValueError("date 使用 YYYY-MM-DD")
    settings = data.get("window", {})
    past = settings.get("past_days", 3)
    future = settings.get("future_days", 30)
    if type(past) is not int or past < 1 or type(future) is not int or future < 1:
        raise ValueError("window.past_days / future_days 须为正整数")
    return report, past, future, report - timedelta(days=past), report + timedelta(days=future)


def validate(data):
    report, _, _, low, high = window_of(data)
    for key in ("headline", "summary"):
        if not str(data.get(key, "")).strip():
            raise ValueError(f"{key} 不能为空")
        plain_check(data[key], key)

    source_ids = set()
    for source in data["sources"]:
        key = source["id"]
        if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9-]*", key) or key in source_ids:
            raise ValueError(f"来源 ID 无效或重复: {key}")
        source_ids.add(key)
        for field in ("title", "publisher", "date"):
            if not str(source.get(field, "")).strip():
                raise ValueError(f"来源 {key} 缺少 {field}")
        date.fromisoformat(source["date"])
        if url := source.get("url"):
            parsed = urlsplit(url)
            if parsed.scheme not in {"http", "https"} or not parsed.hostname:
                raise ValueError(f"来源 URL 无效: {url}")

    if not data["events"]:
        raise ValueError("时间轴至少要有一条事件")

    require = []
    for entry in data["events"]:
        moment = parse_time(entry["time"])
        day = moment.date()
        if not low <= day <= high:
            raise ValueError(f"事件超出覆盖窗口（{low} 至 {high}）: {entry['event']}")
        if entry["status"] not in STATUS_CLASS:
            raise ValueError(f"status 只能是 已发生／进行中／已排期: {entry['status']}")
        if entry["status"] == "已发生" and day > report:
            raise ValueError(f"标注已发生但日期在未来: {entry['event']}")
        if entry["status"] == "已排期" and day < report:
            raise ValueError(f"标注已排期但日期已过: {entry['event']}")
        plain = entry["plain"].strip()
        if not 8 <= len(plain) <= 90:
            raise ValueError(f"plain 用一句大白话讲清，8–90 字: {entry['event']}")
        plain_check(plain, "plain")
        if not entry["event"].strip():
            raise ValueError("event 不能为空")
        if not isinstance(entry["scope"], list) or not entry["scope"] or not all(
            str(item).strip() for item in entry["scope"]
        ):
            raise ValueError(f"scope 至少写一项影响面: {entry['event']}")
        if entry["direction"] not in DIRECTIONS:
            raise ValueError(f"direction 只能是 利多／利空／不确定／分化: {entry['direction']}")
        if not entry["nextCheck"].strip():
            raise ValueError(f"nextCheck 不能为空: {entry['event']}")
        plain_check(entry["nextCheck"], "nextCheck")
        plain_check(entry.get("directionNote", ""), "directionNote")
        if not entry.get("refs"):
            raise ValueError(f"事件必须附证据出处: {entry['event']}")
        require.extend(entry["refs"])

    for entry in data.get("watch", []):
        if not entry["event"].strip() or not entry["why"].strip():
            raise ValueError("待观察须写清事件与为什么要盯")
        plain_check(entry["why"], "watch.why")
        if not entry.get("refs"):
            raise ValueError(f"待观察必须附证据出处: {entry['event']}")
        require.extend(entry["refs"])

    for entry in data.get("excluded", []):
        if not entry["event"].strip() or not entry["reason"].strip():
            raise ValueError("已排除须写清事件与排除理由")
        plain_check(entry["reason"], "excluded.reason")
        require.extend(entry.get("refs", []))

    missing = set(require) - source_ids
    if missing:
        raise ValueError(f"存在未登记的来源: {', '.join(sorted(missing))}")

    blob = json.dumps(data, ensure_ascii=False)
    for word in BANNED:
        if word in blob:
            raise ValueError(f"卡片不写「{word}」")


def fmt_time(moment):
    if moment.hour == 0 and moment.minute == 0:
        return f"{moment:%m-%d}"
    return f"{moment:%m-%d %H:%M}"


def timeline_html(entries):
    rows = []
    for entry in sorted(entries, key=lambda item: parse_time(item["time"])):
        moment = parse_time(entry["time"])
        scope = "".join(f'<span class="scope-chip">{h(item)}</span>' for item in entry["scope"])
        note = entry.get("directionNote", "").strip()
        note = f"<small>{h(note)}</small>" if note else ""
        rows.append(
            '<tr>'
            f'<td class="when" data-label="时间"><time>{h(fmt_time(moment))}</time>'
            f'<span class="status {STATUS_CLASS[entry["status"]]}">{h(entry["status"])}</span></td>'
            f'<td class="ev" data-label="事件"><span class="plain">{h(entry["plain"])}</span>'
            f'<span class="fact">{h(entry["event"])}</span>{refs(entry["refs"])}</td>'
            f'<td data-label="影响面">{scope}</td>'
            f'<td class="dir" data-label="方向"><span class="chip {DIRECTIONS[entry["direction"]]}">'
            f'{h(entry["direction"])}</span>{note}</td>'
            f'<td class="next" data-label="下一个确认点">{h(entry["nextCheck"])}</td>'
            "</tr>"
        )
    return (
        '<table class="timeline"><thead><tr>'
        '<th scope="col">时间</th><th scope="col">事件</th><th scope="col">影响面</th>'
        '<th scope="col">方向</th><th scope="col">下一个确认点</th>'
        f'</tr></thead><tbody>{"".join(rows)}</tbody></table>'
    )


def watch_html(entries):
    if not entries:
        return '<p class="empty">本轮没有尚未定死、但需要提前知道的事项。</p>'
    rows = "".join(
        f'<li><b>{h(entry["event"])}</b>{refs(entry["refs"])}'
        f'<p class="why">{h(entry["why"])}</p></li>'
        for entry in entries
    )
    return f'<ul class="list">{"".join(rows)}</ul>'


def excluded_html(entries):
    if not entries:
        return '<p class="empty">本轮没有扫到但被排除的候选。</p>'
    rows = "".join(
        f'<li><b>{h(entry["event"])}</b>{refs(entry.get("refs", []))}'
        f'<p>{h(entry["reason"])}</p></li>'
        for entry in entries
    )
    return f'<ul class="list excluded">{"".join(rows)}</ul>'


def sources_html(sources):
    if not sources:
        return ""
    items = []
    for source in sources:
        title = h(source["title"])
        if source.get("url"):
            title = f'<a href="{h(source["url"])}">{title}</a>'
        detail = f'{h(source["publisher"])} · {h(source["date"])}'
        if source.get("detail"):
            detail = f'{detail} · {h(source["detail"])}'
        items.append(
            f'<li id="source-{h(source["id"])}"><b>{h(source["id"])}</b>{title}'
            f"<p>{detail}</p></li>"
        )
    return f'<details class="sources"><summary>证据出处</summary><ol>{"".join(items)}</ol></details>'


def render(data):
    validate(data)
    _, past, future, low, high = window_of(data)
    meta = "".join(
        f"<span>{text}</span>"
        for text in (
            f"{len(data['events'])} 条事件",
            f"{len(data.get('watch', []))} 条待观察",
            f"{len(data.get('excluded', []))} 条已排除",
            f"覆盖 {low} 至 {high}",
        )
    )
    template = Path(__file__).resolve().parents[1] / "assets" / "briefing-template.html"
    tokens = {
        "DATE": h(data["date"]),
        "SUMMARY_TITLE": h(data["headline"]),
        "SUMMARY": h(data["summary"]),
        "DESCRIPTION": h(data["summary"]),
        "META": meta,
        "PAST_DAYS": str(past),
        "FUTURE_DAYS": str(future),
        "TIMELINE": timeline_html(data["events"]),
        "WATCH": watch_html(data.get("watch", [])),
        "EXCLUDED": excluded_html(data.get("excluded", [])),
        "SOURCES": sources_html(data["sources"]),
    }
    page = template.read_text(encoding="utf-8")
    return re.sub(r"\{\{([A-Z_]+)\}\}", lambda match: tokens[match[1]], page)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        page = render(data)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(page, encoding="utf-8")
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.exit(1, f"生成失败：{exc}\n")


if __name__ == "__main__":
    main()
