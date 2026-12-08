from datetime import UTC, datetime


def utc_now():
    # SQLite stores existing timestamps as naive UTC.
    return datetime.now(UTC).replace(tzinfo=None)
