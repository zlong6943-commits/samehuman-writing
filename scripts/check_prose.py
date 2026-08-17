#!/usr/bin/env python3
"""Lightweight style check for the AI-product opinion-writing skill."""

from __future__ import annotations

import re
import sys
from pathlib import Path


HARD_PATTERNS = [
    ("万能时代开场", re.compile(r"在当今.{0,16}(?:时代|背景下)")),
    (
        "万能发展开场",
        re.compile(
            r"随着(?:人工智能|AI|大模型|科技|技术).{0,20}"
            r"(?:快速|迅速|不断|飞速).{0,8}(?:发展|演进|进步)"
        ),
    ),
    ("目录式预告", re.compile(r"本文将从.{0,40}(?:方面|维度).{0,20}(?:分析|探讨|展开)")),
    ("标准总结", re.compile(r"综上所述")),
    ("空泛未来收尾", re.compile(r"(?:未来已来|让我们(?:共同)?(?:期待|拭目以待))")),
]


SOFT_PATTERNS = [
    ("洞察路标", re.compile(r"值得注意的是|需要指出的是|从某种意义上说")),
    ("汇报黑话", re.compile(r"赋能|抓手|顶层设计|底层逻辑|认知跃迁|价值释放|能力建设")),
    ("泛商业词", re.compile(r"降本增效|全链路|组合拳|打开想象空间|结构性机会")),
]


def chinese_count(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def find_matches(text: str, patterns):
    hits = []
    for label, pattern in patterns:
        for match in pattern.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            snippet = match.group(0).replace("\n", " ")
            hits.append((label, line, snippet[:80]))
    return hits


def paragraph_warnings(text: str):
    warnings = []
    paragraphs = [
        p.strip()
        for p in re.split(r"\n\s*\n", text)
        if p.strip() and not p.lstrip().startswith(("#", "|", "-", "*", ">"))
    ]

    short_runs = 0
    current = 0
    for paragraph in paragraphs:
        length = chinese_count(paragraph)
        if 0 < length <= 22:
            current += 1
            short_runs = max(short_runs, current)
        else:
            current = 0
    if short_runs >= 4:
        warnings.append(f"连续短段较多，最长 {short_runs} 段；确认是否在用短句制造固定鼓点")

    if len(paragraphs) >= 6:
        starters = {}
        for paragraph in paragraphs:
            clean = re.sub(r"^[“\"'（(]+", "", paragraph)
            starter = clean[:4]
            if len(starter) == 4:
                starters[starter] = starters.get(starter, 0) + 1
        repeated = sorted(
            ((starter, count) for starter, count in starters.items() if count >= 3),
            key=lambda item: item[1],
            reverse=True,
        )
        for starter, count in repeated[:3]:
            warnings.append(f"段落开头“{starter}”重复 {count} 次；确认是否形成模板")

    return warnings


def main() -> int:
    if len(sys.argv) != 2:
        print("用法: python3 scripts/check_prose.py 稿件.md")
        return 2

    path = Path(sys.argv[1])
    if not path.is_file():
        print(f"文件不存在: {path}")
        return 2

    text = path.read_text(encoding="utf-8")
    hard_hits = find_matches(text, HARD_PATTERNS)
    soft_hits = find_matches(text, SOFT_PATTERNS)
    shape_warnings = paragraph_warnings(text)

    print(f"汉字数 {chinese_count(text)}")
    print(f"硬套话 {len(hard_hits)}，需人工判断 {len(soft_hits)}，结构提醒 {len(shape_warnings)}")

    if hard_hits:
        print("\n需要清理")
        for label, line, snippet in hard_hits:
            print(f"- 第 {line} 行 [{label}] {snippet}")

    if soft_hits or shape_warnings:
        print("\n需要人工判断")
        for label, line, snippet in soft_hits:
            print(f"- 第 {line} 行 [{label}] {snippet}")
        for warning in shape_warnings:
            print(f"- {warning}")

    if not hard_hits:
        print("\n未发现检查器覆盖的硬性模型套话。")

    return 1 if hard_hits else 0


if __name__ == "__main__":
    raise SystemExit(main())
