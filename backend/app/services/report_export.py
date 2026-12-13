"""Turns a saved report into a Markdown or PDF file."""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from fpdf import FPDF
from fpdf.enums import TableBordersLayout, XPos, YPos

from app.schemas.reports import ReportRead
from app.schemas.trends import Trend

FONT_DIR = Path(__file__).resolve().parents[1] / "assets" / "fonts"


@dataclass
class Heading:
    text: str


@dataclass
class Paragraph:
    text: str


@dataclass
class Bullets:
    # Each item is a bold lead, which may be empty, and the text after it.
    items: list[tuple[str, str]]


@dataclass
class Table:
    rows: list[tuple[str, ...]]


Block = Heading | Paragraph | Bullets | Table


def describe_trend(trend: Trend) -> str:
    if trend.value is None:
        subject = "All requests"
    elif trend.kind == "category":
        subject = readable(trend.value)
    else:
        subject = f"{readable(trend.value)} {trend.kind}"
    change = "" if trend.change_percent is None else f" ({trend.change_percent:+d}%)"
    return f"{subject}: {trend.previous} → {trend.recent}{change}"


def readable(value: str) -> str:
    return value.replace("_", " ").capitalize()


def to_markdown(report: ReportRead) -> str:
    parts = [f"# {_escape(report.title)}", _escape(_subtitle(report))]
    for block in _blocks(report):
        match block:
            case Heading(text):
                parts.append(f"## {_escape(text)}")
            case Paragraph(text):
                parts.append(_escape(text))
            case Bullets(items):
                parts.append(
                    "\n".join(
                        f"- **{_escape(lead)}:** {_escape(text)}" if lead else f"- {_escape(text)}"
                        for lead, text in items
                    )
                )
            case Table([header, *rows]):
                lines = [header, ("---",) * len(header), *rows]
                parts.append(
                    "\n".join(
                        "| "
                        + " | ".join(cell if cell == "---" else _escape(cell) for cell in row)
                        + " |"
                        for row in lines
                    )
                )
    return "\n\n".join(parts) + "\n"


def to_pdf(report: ReportRead) -> bytes:
    pdf = _ReportPdf()
    pdf.set_title(report.title)
    pdf.add_font("DejaVu", "", FONT_DIR / "DejaVuSans.ttf")
    pdf.add_font("DejaVu", "B", FONT_DIR / "DejaVuSans-Bold.ttf")
    pdf.set_margin(20)
    pdf.set_auto_page_break(True, margin=20)
    pdf.add_page()
    pdf.write_text(report.title, size=17, bold=True, after=2)
    pdf.write_text(_subtitle(report), size=9, gray=True, after=4)
    for block in _blocks(report):
        match block:
            case Heading(text):
                # Keep a heading together with the start of its section.
                if pdf.will_page_break(30):
                    pdf.add_page()
                pdf.ln(3)
                pdf.write_text(text, size=13, bold=True, after=2)
            case Paragraph(text):
                pdf.write_text(text, after=3)
            case Bullets(items):
                for lead, text in items:
                    pdf.write_bullet(lead, text)
                pdf.ln(1)
            case Table(rows):
                pdf.write_table(rows)
    return bytes(pdf.output())


class _ReportPdf(FPDF):
    def footer(self) -> None:
        self.set_y(-15)
        self.set_font("DejaVu", size=8)
        self.set_text_color(110)
        self.cell(0, 8, f"Page {self.page_no()}", align="C")
        self.set_text_color(0)

    def write_text(
        self, text: str, size: float = 10, bold: bool = False, gray: bool = False, after: float = 0
    ) -> None:
        self.set_font("DejaVu", "B" if bold else "", size)
        self.set_text_color(110 if gray else 0)
        self.multi_cell(0, size * 0.55, text, align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(0)
        self.ln(after)

    def write_bullet(self, lead: str, text: str) -> None:
        margin = self.l_margin
        self.set_font("DejaVu", size=10)
        self.cell(5, 5.5, "•")
        self.set_left_margin(margin + 5)
        if lead:
            self.set_font("DejaVu", "B", 10)
            self.write(5.5, f"{lead}: ")
            self.set_font("DejaVu", size=10)
        self.write(5.5, text)
        self.set_left_margin(margin)
        self.ln(7)

    def write_table(self, rows: list[tuple[str, ...]]) -> None:
        self.set_font("DejaVu", size=9)
        with self.table(
            rows,
            col_widths=(3, *(1,) * (len(rows[0]) - 1)),
            text_align=("LEFT", *("RIGHT",) * (len(rows[0]) - 1)),
            borders_layout=TableBordersLayout.HORIZONTAL_LINES,
            line_height=6,
        ):
            pass
        self.ln(4)


def _blocks(report: ReportRead) -> Iterator[Block]:
    content, statistics = report.content, report.statistics
    yield Heading("Executive summary")
    yield Paragraph(report.executive_summary)
    if statistics.unverified_numbers:
        yield Paragraph(
            "Check before sharing: these numbers in the text aren't among the calculated figures: "
            + ", ".join(statistics.unverified_numbers)
            + "."
        )
    yield Heading("Figures")
    yield Table(
        [
            ("Measure", "Requests"),
            ("Total", str(statistics.total_requests)),
            ("Analyzed", str(statistics.analyzed_requests)),
            ("Open", str(statistics.open_requests)),
            ("Waiting for human review", str(statistics.needs_review)),
        ]
    )
    for name, shares in (
        ("Category", statistics.by_category),
        ("Priority", statistics.by_priority),
        ("Sentiment", statistics.by_sentiment),
    ):
        yield Table(
            [
                (name, "Requests", "Share"),
                *((readable(item.value), str(item.count), f"{item.percent}%") for item in shares),
            ]
        )
    yield Heading("Key problems")
    yield Bullets([(problem.title, problem.detail) for problem in content.key_problems])
    yield Heading("Customer sentiment")
    yield Paragraph(content.sentiment_overview)
    yield Heading("Trends")
    yield Paragraph(content.trend_overview)
    if statistics.trends:
        weeks = _weeks(statistics.period_weeks)
        yield Paragraph(f"Last {weeks} compared with the {weeks} before:")
        yield Bullets([("", describe_trend(trend)) for trend in statistics.trends])
    yield Heading("Risks")
    yield Bullets([("", risk) for risk in content.risks])
    yield Heading("Recommendations")
    yield Bullets([("", recommendation) for recommendation in content.recommendations])
    yield Heading("Suggested actions")
    yield Bullets(
        [
            (
                action.title,
                f"{action.description} Next step: {action.suggested_next_step} "
                f"({readable(action.priority)} priority, {action.approval_status.value})",
            )
            for action in report.actions
        ]
    )


def _subtitle(report: ReportRead) -> str:
    statistics = report.statistics
    period = ""
    if statistics.first_date and statistics.last_date:
        period = f"Requests from {statistics.first_date} to {statistics.last_date}. "
    return (
        f"{period}Created {report.created_at:%Y-%m-%d}. Text written by AI from calculated figures."
    )


def _weeks(count: int) -> str:
    return f"{count} week" if count == 1 else f"{count} weeks"


def _escape(text: str) -> str:
    """Show text exactly as written: it may contain Markdown or HTML copied from a customer."""
    return re.sub(r"([\\`*_{}\[\]<>|#!~])", r"\\\1", " ".join(text.split()))
