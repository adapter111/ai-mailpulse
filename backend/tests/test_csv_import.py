from datetime import UTC, datetime

import pandas as pd
import pytest

from app.schemas.imports import ColumnMapping
from app.services.csv_import import (
    MAX_FILE_BYTES,
    MAX_MESSAGE_LENGTH,
    MAX_ROWS,
    CsvError,
    check_rows,
    hash_message,
    parse_csv,
    parse_dates,
    suggest_mapping,
)


@pytest.mark.parametrize("delimiter", [",", ";", "\t", "|"])
def test_detects_delimiter(delimiter: str):
    parsed = parse_csv(f'id{delimiter}message\n1{delimiter}"a{delimiter}b"\n'.encode())
    assert parsed.data.to_dict("records") == [{"id": "1", "message": f"a{delimiter}b"}]


def test_single_column_file():
    assert parse_csv(b"message\nHello there\n").data.shape == (1, 1)


def test_keeps_text_exactly_as_written():
    """IDs keep leading zeros, and words like NA or None aren't treated as missing."""
    parsed = parse_csv("﻿id,message\r\n007,NA\r\n\r\n008,None\r\n".encode())
    assert parsed.data.to_numpy().tolist() == [["007", "NA"], ["008", "None"]]
    assert parsed.lines == [2, 4]


def test_message_can_span_lines():
    parsed = parse_csv(b'id,message\n1,"first\nsecond"\n2,next\n')
    assert parsed.data["message"].tolist() == ["first\nsecond", "next"]
    assert parsed.lines == [3, 4]


@pytest.mark.parametrize(
    ("content", "error"),
    [
        (b"", "empty"),
        (b" \n\n", "empty"),
        (b"id,message\n", "no rows"),
        (b"id,message\n1,Hello, world\n", "Line 2 has 3 values"),
        (b"id,message\n1\n", "Line 2 has 1 values"),
        (b'id,message\n1,"never closed\n', "can't be read"),
        (b"id,\n1,Hello\n", "Column 2 has no name"),
        (b"id,id\n1,2\n", "More than one column"),
        (b"PK\x03\x04\x00\x00", "doesn't look like a CSV"),
        ("id,message\n1,zażółć\n".encode("cp1250"), "UTF-8"),
        (b"a" * (MAX_FILE_BYTES + 1), "larger than 5 MB"),
        (b"message\n" + b"hi\n" * (MAX_ROWS + 1), "more than 5,000 rows"),
    ],
)
def test_unusable_files(content: bytes, error: str):
    with pytest.raises(CsvError, match=error):
        parse_csv(content)


def test_suggests_mapping():
    assert suggest_mapping(["Ticket ID", "Created_At", "Channel", "Message"]) == ColumnMapping(
        customer_message="Message", external_id="Ticket ID", submitted_at="Created_At"
    )
    assert suggest_mapping(["foo", "bar"]) == ColumnMapping()


def test_parses_only_unambiguous_dates():
    values = [
        "2026-12-31",
        "2026-12-31 14:30:00",
        "2026-12-31T14:30:00+02:00",
        "31.12.2026",
        "31.12.2026 14:30",
        "03/04/2026",
        "2026-13-45",
        "yesterday",
        "",
    ]
    assert parse_dates(pd.Series(values)) == [
        datetime(2026, 12, 31, tzinfo=UTC),
        datetime(2026, 12, 31, 14, 30, tzinfo=UTC),
        datetime(2026, 12, 31, 12, 30, tzinfo=UTC),
        datetime(2026, 12, 31, tzinfo=UTC),
        datetime(2026, 12, 31, 14, 30, tzinfo=UTC),
        None,
        None,
        None,
        None,
    ]


def test_checks_each_row():
    too_long = "x" * (MAX_MESSAGE_LENGTH + 1)
    parsed = parse_csv(f"message,date\nGood,soon\n,2026-01-01\n{too_long},\n".encode())
    checked = check_rows(parsed, ColumnMapping(customer_message="message", submitted_at="date"))
    assert [row.customer_message for row in checked.valid] == ["Good"]
    assert [line for line, _ in checked.failures] == [3, 4]
    assert checked.unreadable_dates == [2]


@pytest.mark.parametrize(
    ("mapping", "error"),
    [
        (ColumnMapping(), "Choose the column"),
        (ColumnMapping(customer_message="nope"), "no column named"),
        (ColumnMapping(customer_message="message", external_id="message"), "different column"),
    ],
)
def test_unusable_mapping(mapping: ColumnMapping, error: str):
    with pytest.raises(CsvError, match=error):
        check_rows(parse_csv(b"id,message\n1,Hi\n"), mapping)


def test_hash_ignores_case_and_spacing():
    assert hash_message("Where is  my\nORDER?") == hash_message("where is my order?")
    assert hash_message("Where is my order?") != hash_message("Where is my refund?")
