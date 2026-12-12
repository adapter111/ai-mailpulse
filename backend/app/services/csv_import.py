"""Reading and checking CSV files. Nothing here touches the database."""

import csv
import hashlib
import io
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from datetime import datetime

import pandas as pd

from app.schemas.imports import ColumnMapping

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_ROWS = 5_000
MAX_COLUMNS = 100
MAX_MESSAGE_LENGTH = 10_000
MAX_EXTERNAL_ID_LENGTH = 255
DELIMITERS = ",;\t|"

# Column names recognized automatically, compared in lowercase without punctuation.
COLUMN_ALIASES = {
    "customer_message": (
        "customermessage", "message", "messagetext", "body", "text", "content",
        "description", "complaint", "comment", "feedback", "request",
    ),
    "external_id": ("externalid", "ticketid", "requestid", "caseid", "messageid", "id"),
    "submitted_at": (
        "submittedat", "createdat", "receivedat", "submitteddate", "createddate",
        "date", "datetime", "timestamp",
    ),
}  # fmt: skip


class CsvError(ValueError):
    """The file can't be used. The message is shown to the user."""


@dataclass
class ParsedCsv:
    # Cell values by column name, with surrounding whitespace removed.
    data: pd.DataFrame
    # The line in the file where each row ends.
    lines: list[int]


@dataclass(frozen=True)
class Row:
    line: int
    customer_message: str
    content_hash: str
    external_id: str | None
    submitted_at: datetime | None

    @property
    def duplicate_key(self) -> tuple:
        """Rows with equal keys are the same request.

        Two customers can send identical text, so the text alone isn't enough: the ID must match
        too, or the date when there is no ID.
        """
        if self.external_id:
            return ("id", self.external_id, self.content_hash)
        return ("date", self.submitted_at, self.content_hash)


@dataclass
class CheckedRows:
    valid: list[Row]
    failures: list[tuple[int, str]]
    unreadable_dates: list[int]


def parse_csv(content: bytes) -> ParsedCsv:
    if len(content) > MAX_FILE_BYTES:
        raise CsvError(f"The file is larger than {MAX_FILE_BYTES // 1024 // 1024} MB.")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise CsvError(
            "The file isn't saved as UTF-8. In Excel, choose “CSV UTF-8” when saving."
        ) from None
    if "\0" in text:
        raise CsvError("This doesn't look like a CSV file.")
    if not text.strip():
        raise CsvError("The file is empty.")

    reader = csv.reader(
        io.StringIO(text, newline=""), delimiter=_detect_delimiter(text), strict=True
    )
    header: list[str] = []
    rows: list[list[str]] = []
    lines: list[int] = []
    try:
        for raw in reader:
            values = [value.strip() for value in raw]
            if not any(values):
                continue
            if not header:
                header = values
                _check_header(header)
                continue
            if len(values) != len(header):
                raise CsvError(
                    f"Line {reader.line_num} has {len(values)} values, but there are "
                    f"{len(header)} columns. Text containing the separator must be in quotes."
                )
            if len(rows) == MAX_ROWS:
                raise CsvError(f"The file has more than {MAX_ROWS:,} rows.")
            rows.append(values)
            lines.append(reader.line_num)
    except csv.Error as error:
        raise CsvError(f"Line {reader.line_num} can't be read: {error}.") from None

    if not rows:
        raise CsvError("The file has column names but no rows.")
    return ParsedCsv(data=pd.DataFrame(rows, columns=header, dtype="str"), lines=lines)


def suggest_mapping(columns: list[str]) -> ColumnMapping:
    by_name = {re.sub(r"[\W_]+", "", column.casefold()): column for column in reversed(columns)}
    return ColumnMapping(
        **{
            field: next((by_name[alias] for alias in aliases if alias in by_name), None)
            for field, aliases in COLUMN_ALIASES.items()
        }
    )


def check_rows(parsed: ParsedCsv, mapping: ColumnMapping) -> CheckedRows:
    _check_mapping(parsed, mapping)
    data = parsed.data
    empty = [""] * len(data)
    messages = data[mapping.customer_message].tolist()
    external_ids = data[mapping.external_id].tolist() if mapping.external_id else empty
    raw_dates = data[mapping.submitted_at] if mapping.submitted_at else pd.Series(empty)

    result = CheckedRows(valid=[], failures=[], unreadable_dates=[])
    for line, message, external_id, raw_date, date in zip(
        parsed.lines, messages, external_ids, raw_dates, parse_dates(raw_dates), strict=True
    ):
        if not message:
            result.failures.append((line, "The message is empty."))
        elif len(message) > MAX_MESSAGE_LENGTH:
            reason = f"The message is longer than {MAX_MESSAGE_LENGTH:,} characters."
            result.failures.append((line, reason))
        elif len(external_id) > MAX_EXTERNAL_ID_LENGTH:
            reason = f"The ID is longer than {MAX_EXTERNAL_ID_LENGTH} characters."
            result.failures.append((line, reason))
        else:
            if raw_date and date is None:
                result.unreadable_dates.append(line)
            result.valid.append(
                Row(
                    line=line,
                    customer_message=message,
                    content_hash=hash_message(message),
                    external_id=external_id or None,
                    submitted_at=date,
                )
            )
    return result


def parse_dates(values: pd.Series) -> list[datetime | None]:
    """Read ISO dates (2026-12-31, optionally with a time) and 31.12.2026 [14:30[:00]].

    Formats like 03/04/2026 are refused because the day and month can't be told apart.
    Dates without a time zone are taken as UTC.
    """
    iso = values.where(values.str.match(r"\d{4}-\d{2}-\d{2}(?:[T ]|$)"))
    dates = pd.to_datetime(iso, format="ISO8601", utc=True, errors="coerce")
    for date_format in ("%d.%m.%Y", "%d.%m.%Y %H:%M", "%d.%m.%Y %H:%M:%S"):
        dates = dates.fillna(pd.to_datetime(values, format=date_format, utc=True, errors="coerce"))
    return [None if pd.isna(date) else date.to_pydatetime() for date in dates]


def hash_message(message: str) -> str:
    """Hash that ignores differences in letter case and spacing."""
    normalized = " ".join(unicodedata.normalize("NFKC", message).casefold().split())
    return hashlib.sha256(normalized.encode()).hexdigest()


def _detect_delimiter(text: str) -> str:
    first_line = next(line for line in text.splitlines() if line.strip())
    # Separators inside quoted names don't count.
    unquoted = re.sub(r'"[^"]*"', "", first_line)
    return max(DELIMITERS, key=unquoted.count)


def _check_header(header: list[str]) -> None:
    if len(header) > MAX_COLUMNS:
        raise CsvError(f"The file has more than {MAX_COLUMNS} columns.")
    if "" in header:
        raise CsvError(f"Column {header.index('') + 1} has no name.")
    name, count = Counter(header).most_common(1)[0]
    if count > 1:
        raise CsvError(f"More than one column is named “{name}”.")


def _check_mapping(parsed: ParsedCsv, mapping: ColumnMapping) -> None:
    if not mapping.customer_message:
        raise CsvError("Choose the column that contains the customer message.")
    chosen = [column for column in mapping.model_dump().values() if column]
    for column in chosen:
        if column not in parsed.data.columns:
            raise CsvError(f"The file has no column named “{column}”.")
    if len(set(chosen)) != len(chosen):
        raise CsvError("Choose a different column for each field.")
