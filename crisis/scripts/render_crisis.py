#!/usr/bin/env python3
"""Render one crisis-assessment card as a standalone HTML file.

A crisis card starts from the biggest bearish news, classifies it
(杀逻辑 / 杀业绩 / 杀估值 / 混合), gauges how much pessimism is already
digested, maps affected exposures, and asks whether an opportunity exists.
It is exposure-first, not stock-first.
"""

import argparse
from datetime import date
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

CRISIS_TYPES = {"杀逻辑", "杀业绩", "杀估值", "混合"}
KILL_TYPES = {"杀逻辑", "杀业绩", "杀估值"}
VERDICTS = {"机会", "观察", "回避"}
READINGS = {"消化中", "已消化", "未消化", "与悲观无关", "未取得"}
EXPOSURE_TYPES = {"直接受影响", "间接受益", "间接受损", "无关"}
DIRECTIONS = {"利多", "利空", "不确定", "分化"}
VERDICT_CLASS = {"机会": "pass", "观察": "watch", "回避": "avoid"}
DIRECTION_CLASS = {"利多": "up", "利空": "down", "不确定": "unk", "分化": "split"}
BANNED = ("免责", "仅供参考", "不构成投资建议")
EMPTY_WORDS = (
    "值得关注", "或迎", "市场聚焦", "拭目以待", "引发关注",
    "有望反转", "即将起飞", "抄底良机", "确定性强", "必然", "肯定",
)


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


def parse_date(value, field):
    try:
        parsed = date.fromisoformat(str(value))
    except (TypeError, ValueError):
        raise ValueError(f"{field} 使用 YYYY-MM-DD: {value}")
    if parsed.isoformat() != value:
        raise ValueError(f"{field} 使用 YYYY-MM-DD: {value}")
    return parsed


def is_logic_killing(crisis):
    primary = crisis.get("primary")
    secondary = crisis.get("secondary")
    return primary == "杀逻辑" or (primary == "混合" and secondary == "杀逻辑")


def validate(data):
    report = parse_date(data["date"], "date")

    headline = str(data.get("headline", "")).strip()
    if not headline or "?" in headline or "？" in headline:
        raise ValueError("headline 用陈述句，不要问号")
    plain_check(headline, "headline")

    summary = str(data.get("summary", "")).strip()
    if not summary:
        raise ValueError("summary 不能为空")
    plain_check(summary, "summary")

    trigger = data["triggerEvent"]
    trigger_text = str(trigger.get("text", "")).strip()
    if not trigger_text:
        raise ValueError("triggerEvent.text 不能为空")
    plain_check(trigger_text, "triggerEvent.text")
    trigger_date = parse_date(trigger.get("date"), "triggerEvent.date")
    lookback = data.get("lookbackDays", 7)
    if type(lookback) is not int or lookback < 1:
        raise ValueError("lookbackDays 须为正整数")
    if trigger_date > report:
        raise ValueError("triggerEvent.date 不能晚于报告日")
    if (report - trigger_date).days > lookback:
        raise ValueError(f"triggerEvent.date 超出回看窗口（{lookback} 天）")

    crisis = data["crisisType"]
    primary = crisis.get("primary")
    secondary = crisis.get("secondary")
    if primary not in CRISIS_TYPES:
        raise ValueError("crisisType.primary 只能是 杀逻辑／杀业绩／杀估值／混合")
    if primary == "混合" and secondary not in KILL_TYPES:
        raise ValueError("混合型必须填写 secondary（杀逻辑／杀业绩／杀估值）")
    note = str(crisis.get("note", "")).strip()
    if not note:
        raise ValueError("crisisType.note 不能为空")
    plain_check(note, "crisisType.note")

    verdict = data.get("verdict")
    if verdict not in VERDICTS:
        raise ValueError("verdict 只能是 机会／观察／回避")

    if is_logic_killing(crisis) and verdict == "机会":
        raise ValueError("杀逻辑不能判机会：verdict 只能是 观察／回避")

    opportunity = data["opportunity"]
    logic_intact = opportunity.get("logicIntact")
    view_can_change = opportunity.get("viewCanChange")
    if type(logic_intact) is not bool:
        raise ValueError("opportunity.logicIntact 必须是布尔值")
    if type(view_can_change) is not bool:
        raise ValueError("opportunity.viewCanChange 必须是布尔值")

    imagination = opportunity.get("imagination", [])
    catalysts = opportunity.get("catalysts", [])
    falsifiers = opportunity.get("falsifiers", [])
    window = str(opportunity.get("unfalsifiableWindow", "")).strip()

    if verdict == "机会":
        if logic_intact is not True:
            raise ValueError("判机会必须 logicIntact=true")
        if not imagination:
            raise ValueError("判机会必须写 imagination（想象空间）")
        if not catalysts:
            raise ValueError("判机会必须写 catalysts（催化剂）")
        if not falsifiers:
            raise ValueError("判机会必须写 falsifiers（证伪条件）")
        if not window:
            raise ValueError("判机会必须写 unfalsifiableWindow（不可证伪窗口）")

    review = parse_date(data.get("reviewDate"), "reviewDate")
    if review < report:
        raise ValueError("reviewDate 不能早于报告日")

    pessimism = data["pessimism"]
    level = pessimism.get("level")
    if type(level) is not int or not 0 <= level <= 5:
        raise ValueError("pessimism.level 须为 0–5 的整数")
    label = str(pessimism.get("label", "")).strip()
    if not label:
        raise ValueError("pessimism.label 不能为空")
    pessimism_note = str(pessimism.get("note", "")).strip()
    plain_check(pessimism_note, "pessimism.note")
    signals = pessimism.get("signals")
    if not isinstance(signals, list) or not signals:
        raise ValueError("pessimism.signals 至少写一条")

    require = []

    for signal in signals:
        for field in ("name", "value", "reading"):
            if not str(signal.get(field, "")).strip():
                raise ValueError(f"pessimism.signals 缺少 {field}")
        if signal["reading"] not in READINGS:
            raise ValueError(f"signals.reading 只能是 消化中／已消化／未消化／与悲观无关／未取得: {signal['reading']}")
        if not signal.get("refs"):
            raise ValueError(f"信号必须附出处: {signal['name']}")
        require.extend(signal["refs"])

    exposures = data.get("exposures")
    if not isinstance(exposures, list) or not exposures:
        raise ValueError("exposures 至少写一条")
    exposure_ids = set()
    for exposure in exposures:
        key = exposure.get("id")
        if not re.fullmatch(r"E\d+", str(key or "")):
            raise ValueError(f"exposures.id 须为 E1、E2 这样的编号: {key}")
        if key in exposure_ids:
            raise ValueError(f"exposures.id 重复: {key}")
        exposure_ids.add(key)
        if not str(exposure.get("chain", "")).strip():
            raise ValueError(f"敞口 {key} 的 chain 不能为空")
        if exposure.get("direction") not in DIRECTIONS:
            raise ValueError(f"敞口 {key} 的 direction 无效: {exposure.get('direction')}")
        if exposure.get("type") not in EXPOSURE_TYPES:
            raise ValueError(f"敞口 {key} 的 type 无效: {exposure.get('type')}")
        if not exposure.get("refs"):
            raise ValueError(f"敞口 {key} 必须附出处")
        require.extend(exposure["refs"])

    for entry in imagination:
        if not str(entry.get("point", "")).strip():
            raise ValueError("imagination.point 不能为空")
        plain_check(entry["point"], "imagination.point")
        require.extend(entry.get("refs", []))

    for entry in catalysts:
        if not str(entry.get("text", "")).strip():
            raise ValueError("catalysts.text 不能为空")
        plain_check(entry["text"], "catalysts.text")
        require.extend(entry.get("refs", []))

    for entry in falsifiers:
        if not str(entry.get("text", "")).strip():
            raise ValueError("falsifiers.text 不能为空")
        plain_check(entry["text"], "falsifiers.text")
        require.extend(entry.get("refs", []))

    stocks = data.get("stocks")
    if not isinstance(stocks, list) or not stocks:
        raise ValueError("stocks 至少写一家公司")
    covered = set()
    for stock in stocks:
        for field in ("name", "code", "business", "position", "resonant", "parallel", "pitch", "risk"):
            if not str(stock.get(field, "")).strip():
                raise ValueError(f"{stock.get('name', '公司')} 缺少 {field}")
        plain_check(stock["pitch"], "pitch")
        plain_check(stock["risk"], "risk")
        if not stock.get("refs"):
            raise ValueError(f"{stock['name']} 缺少出处")
        stock_exposures = stock.get("exposureIds")
        if not isinstance(stock_exposures, list) or not stock_exposures:
            raise ValueError(f"{stock['name']} 缺少 exposureIds（对应哪些敞口）")
        for key in stock_exposures:
            if key not in exposure_ids:
                raise ValueError(f"{stock['name']} 的 exposureIds 未登记: {key}")
            covered.add(key)
        require.extend(stock["refs"])

    missing_cover = exposure_ids - covered
    if missing_cover:
        raise ValueError(f"敞口没有对应个股: {', '.join(sorted(missing_cover))}")

    position_note = str(data.get("positionNote", "")).strip()
    if not position_note:
        raise ValueError("positionNote 不能为空")
    plain_check(position_note, "positionNote")

    source_ids = set()
    for source in data["sources"]:
        key = source["id"]
        if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9-]*", key) or key in source_ids:
            raise ValueError(f"来源 ID 无效或重复: {key}")
        source_ids.add(key)
        for field in ("title", "publisher", "date"):
            if not str(source.get(field, "")).strip():
                raise ValueError(f"来源 {key} 缺少 {field}")
        parse_date(source["date"], f"来源 {key}.date")
        if url := source.get("url"):
            parsed = urlsplit(url)
            if parsed.scheme not in {"http", "https"} or not parsed.hostname:
                raise ValueError(f"来源 URL 无效: {url}")

    note_text = str(data.get("note", "")).strip()
    if note_text:
        plain_check(note_text, "note")
    require.extend(data.get("noteRefs", []))

    missing = set(require) - source_ids
    if missing:
        raise ValueError(f"存在未登记的来源: {', '.join(sorted(missing))}")

    blob = json.dumps(data, ensure_ascii=False)
    for word in BANNED:
        if word in blob:
            raise ValueError(f"卡片不写「{word}」")


def verdict_html(verdict):
    return f'<span class="verdict {VERDICT_CLASS[verdict]}">{h(verdict)}</span>'


def crisis_type_html(crisis):
    primary = h(crisis["primary"])
    secondary = crisis.get("secondary")
    if crisis["primary"] == "混合" and secondary:
        return f'{primary} <small>主 + {h(secondary)}</small>'
    return primary


def trigger_html(trigger):
    return (
        f'<p class="trigger-text">{h(trigger["text"])}{refs(trigger.get("refs", []))}</p>'
        f'<p class="trigger-date"><time>{h(trigger["date"])}</time></p>'
    )


def classify_html(data):
    crisis = data["crisisType"]
    banner = ""
    if is_logic_killing(crisis):
        banner = '<p class="banner">杀逻辑：不出机会判定。本卡只记录影响与复核点。</p>'
    return (
        f'<p class="classify-line"><span class="crisis-type">{crisis_type_html(crisis)}</span></p>'
        f'<p>{h(crisis["note"])}</p>{banner}'
    )


def pessimism_html(data):
    pessimism = data["pessimism"]
    level = pessimism["level"]
    dots = "".join(
        f'<span class="dot{" on" if i < level else ""}"></span>' for i in range(5)
    )
    rows = "".join(
        f'<tr><th scope="row">{h(signal["name"])}{refs(signal.get("refs", []))}</th>'
        f'<td data-label="读数">{h(signal["value"])}</td>'
        f'<td data-label="判断"><span class="reading">{h(signal["reading"])}</span></td></tr>'
        for signal in pessimism["signals"]
    )
    table = (
        '<table class="signals"><thead><tr><th scope="col">信号</th>'
        '<th scope="col">读数</th><th scope="col">判断</th></tr></thead>'
        f'<tbody>{rows}</tbody></table>'
    )
    note = f'<p class="note">{h(pessimism["note"])}</p>' if pessimism.get("note") else ""
    return (
        f'<p class="gauge"><span class="dots">{dots}</span>'
        f'<b>{level}/5</b><span class="gauge-label">{h(pessimism["label"])}</span></p>'
        f'{table}{note}'
    )


def exposures_html(data):
    rows = "".join(
        f'<tr><td class="exposure-id" data-label="编号"><b>{h(item["id"])}</b></td>'
        f'<th scope="row">{h(item["chain"])}</th>'
        f'<td data-label="方向"><span class="chip {DIRECTION_CLASS[item["direction"]]}">{h(item["direction"])}</span></td>'
        f'<td data-label="类型">{h(item["type"])}</td>'
        f'<td data-label="出处">{refs(item.get("refs", []))}</td></tr>'
        for item in data["exposures"]
    )
    return (
        '<table class="exposures"><thead><tr><th scope="col">编号</th><th scope="col">敞口链</th>'
        '<th scope="col">方向</th><th scope="col">类型</th><th scope="col">出处</th></tr></thead>'
        f'<tbody>{rows}</tbody></table>'
    )


def opportunity_html(data):
    opportunity = data["opportunity"]
    verdict = data["verdict"]
    yes_no = lambda value: "是" if value else "否"
    head = (
        f'<p class="bool-row"><span><b>逻辑是否完好</b> {yes_no(opportunity["logicIntact"])}</span>'
        f'<span><b>共识能否反转</b> {yes_no(opportunity["viewCanChange"])}</span></p>'
    )
    if verdict != "机会":
        head += '<p class="empty">本轮不判机会；以下保留评估记录，供下次复核。</p>'

    blocks = []

    imagination = opportunity.get("imagination", [])
    if imagination:
        items = "".join(
            f'<li>{h(entry["point"])}{refs(entry.get("refs", []))}</li>' for entry in imagination
        )
        blocks.append(f'<h3>想象空间</h3><ul class="list">{items}</ul>')

    window = str(opportunity.get("unfalsifiableWindow", "")).strip()
    if window:
        blocks.append(f'<p class="window"><b>不可证伪窗口</b> {h(window)}</p>')

    catalysts = opportunity.get("catalysts", [])
    if catalysts:
        items = "".join(
            f'<li><b>{h(entry["text"])}</b>'
            f'{f"<small>{h(entry["window"])}</small>" if entry.get("window") else ""}'
            f'{refs(entry.get("refs", []))}</li>'
            for entry in catalysts
        )
        blocks.append(f'<h3>催化剂</h3><ul class="list">{items}</ul>')

    falsifiers = opportunity.get("falsifiers", [])
    if falsifiers:
        items = "".join(
            f'<li>{h(entry["text"])}{refs(entry.get("refs", []))}</li>' for entry in falsifiers
        )
        blocks.append(f'<h3>证伪条件</h3><ul class="list falsifiers">{items}</ul>')

    if not blocks:
        blocks.append('<p class="empty">本轮没有可写的机会评估。</p>')
    return head + "".join(blocks)


def stocks_html(data):
    rows = []
    for stock in data["stocks"]:
        tags = "".join(f'<span class="tag">{h(tag)}</span>' for tag in stock.get("tags", []))
        rows.append(
            f'<article class="stock"><header><h3>{h(stock["name"])}</h3>'
            f'<span class="code">{h(stock["code"])}</span>{tags}</header>'
            f'<p class="stock-exposures"><b>对应敞口</b>{"、".join(h(key) for key in stock["exposureIds"])}</p>'
            f'<p class="field"><b>业务与位置</b>{h(stock["business"])} {h(stock["position"])}'
            f'{refs(stock.get("refs", []))}</p>'
            f'<p class="field"><b>共振敞口</b>{h(stock["resonant"])}</p>'
            f'<p class="field"><b>并行敞口</b>{h(stock["parallel"])}</p>'
            f'<p class="pitch"><b>一句话路演</b> {h(stock["pitch"])}</p>'
            f'<p class="risk"><b>一句话风险</b> {h(stock["risk"])}</p></article>'
        )
    return f'<div class="stock-list">{"".join(rows)}</div>'


def sources_html(sources):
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
            f'<p>{detail}</p></li>'
        )
    return f'<details class="sources"><summary>证据出处</summary><ol>{"".join(items)}</ol></details>'


def render(data):
    validate(data)
    meta = "".join(
        f"<span>{text}</span>"
        for text in (
            f"{data['crisisType']['primary']}",
            f"判定 {data['verdict']}",
            f"悲观 {data['pessimism']['level']}/5",
            f"{len(data['exposures'])} 条敞口",
            f"{len(data['stocks'])} 家公司",
            f"回看 {data.get('lookbackDays', 7)} 天",
        )
    )
    template = Path(__file__).resolve().parents[1] / "assets" / "crisis-template.html"
    tokens = {
        "DATE": h(data["date"]),
        "HEADLINE": h(data["headline"]),
        "SUMMARY": h(data["summary"]),
        "DESCRIPTION": h(data["summary"]),
        "META": meta,
        "VERDICT": verdict_html(data["verdict"]),
        "VERDICT_CLASS": VERDICT_CLASS[data["verdict"]],
        "CRISIS_TYPE": crisis_type_html(data["crisisType"]),
        "TRIGGER": trigger_html(data["triggerEvent"]),
        "CLASSIFY": classify_html(data),
        "PESSIMISM_LEVEL": str(data["pessimism"]["level"]),
        "PESSIMISM_LABEL": h(data["pessimism"]["label"]),
        "PESSIMISM_SIGNALS": pessimism_html(data),
        "PESSIMISM_NOTE": h(data["pessimism"].get("note", "")),
        "EXPOSURES": exposures_html(data),
        "OPPORTUNITY": opportunity_html(data),
        "STOCKS": stocks_html(data),
        "POSITION_NOTE": h(data["positionNote"]),
        "REVIEW_DATE": h(data["reviewDate"]),
        "SOURCES": sources_html(data["sources"]),
    }
    page = template.read_text(encoding="utf-8")
    page = re.sub(r"\{\{([A-Z_]+)\}\}", lambda match: tokens[match[1]], page)
    if 'content="crisis-1.0"' not in page:
        raise ValueError("模板缺少 crisis-1.0 标记")
    if 'id="evidence"' in page:
        raise ValueError("危机卡不能出现 id=evidence，否则会被误路由为 V2 卡")
    return page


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
