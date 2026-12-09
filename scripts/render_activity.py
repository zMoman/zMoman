"""Render the profile's rolling-year contribution summary from GitHub's calendar."""

import json
import sys
from datetime import date
from html import escape
from pathlib import Path


def longest_streak(day_counts):
    current = longest = 0
    for count in day_counts:
        current = current + 1 if count else 0
        longest = max(longest, current)
    return longest


def render(login, calendar):
    weeks = calendar["weeks"]
    counts = [day["contributionCount"] for week in weeks for day in week["contributionDays"]]
    total = calendar["totalContributions"]
    active = sum(count > 0 for count in counts)
    streak = longest_streak(counts)
    if not weeks or sum(counts) != total:
        raise ValueError("GitHub returned an incomplete contribution calendar")

    weekly = [sum(day["contributionCount"] for day in week["contributionDays"]) for week in weeks]
    peak = max(max(weekly), 1)
    first = date.fromisoformat(weeks[0]["contributionDays"][0]["date"])
    last = date.fromisoformat(weeks[-1]["contributionDays"][-1]["date"])
    period = f"{first:%b %Y} – {last:%b %Y}"
    title = f"{login} · GitHub activity"
    summary = f"{total:,} contributions, {active} active days, and a longest streak of {streak} days over the past year."
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="360" viewBox="0 0 960 360" role="img" aria-labelledby="title description">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="description">{summary} Each bar represents a week.</desc>',
        """<defs>
          <linearGradient id="panel" x1="0" x2="1" y1="0" y2="1">
            <stop stop-color="#101b2c"/>
            <stop offset="1" stop-color="#111f31"/>
          </linearGradient>
          <linearGradient id="bar" x1="0" x2="0" y1="1" y2="0">
            <stop stop-color="#216b84"/>
            <stop offset="1" stop-color="#76e6e8"/>
          </linearGradient>
        </defs>
        <rect x=".5" y=".5" width="959" height="359" rx="24" fill="url(#panel)" stroke="#34475c"/>
        <path d="M44 81H916M44 196H916M44 272H916M44 314H916" stroke="#2d4257"/>
        <g fill="#a9bdcf" font-family="system-ui, -apple-system, sans-serif" font-size="17">
          <text x="44" y="223" font-size="15" letter-spacing="1.5">WEEKLY CONTRIBUTIONS</text>
          <path d="M44 51H62" stroke="#76e6e8" stroke-width="4" stroke-linecap="round"/>
        """,
        f'<text x="916" y="57" text-anchor="end">{period}</text>',
        f'<text x="78" y="61" fill="#f0f6ff" font-size="35" font-weight="700">{escape(login)}</text>',
    ]

    for x, value, label in [
        (44, f"{total:,}", "Contributions"),
        (350, str(active), "Active days"),
        (654, f"{streak} days", "Longest streak"),
    ]:
        svg.extend([
            f'<text x="{x}" y="143" fill="#f0f6ff" font-size="48" font-weight="700">{value}</text>',
            f'<text x="{x}" y="171" font-size="18">{label}</text>',
        ])

    step = 872 / len(weeks)
    label_month = None
    for index, (week, count) in enumerate(zip(weeks, weekly)):
        x = 44 + index * step
        height = 2 if count == 0 else max(3, count * 76 / peak)
        color = "#2d4257" if count == 0 else "url(#bar)"
        svg.append(
            f'<rect x="{x:.2f}" y="{314 - height:.2f}" width="{max(1, step - 4):.2f}" '
            f'height="{height:.2f}" rx="2" fill="{color}"/>'
        )
        week_date = date.fromisoformat(week["contributionDays"][0]["date"])
        if week_date.month != label_month and x < 875:
            label_month = week_date.month
            svg.append(f'<text x="{x:.2f}" y="337" font-size="14">{week_date:%b}</text>')

    svg.append("</g></svg>")
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    response = json.load(sys.stdin)
    user = response["data"]["user"]
    calendar = user["contributionsCollection"]["contributionCalendar"]
    Path(sys.argv[1]).write_text(render(user["login"], calendar), encoding="utf-8")
