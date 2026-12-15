# Serves the kitchen air quality readings that air_in.py stores.
#
#     air_out                         the interactive page (air_out.html)
#     air_out?format=json&window=7d   readings in time buckets, for the page's charts
#     air_out?format=csv&window=7d    every raw reading in the window, as a download
#     air_out?format=latest           the newest reading, for the e-ink home dashboard
#
# window is one of WINDOWS below. Buckets of an hour or more follow the
# database's local wall clock (at_time is a local DATETIME), so a daily bucket
# runs midnight to midnight across DST changes. That assumes the server's
# time zone is the kitchen's.
#
# Needs read_user and read_pass in /home/plight/air/privateMysqlConfig.py.
# Range queries on at_time want an index; see add_at_time_index.sql.

import csv
import io
import json
import math
import os
import sys
import time
from datetime import datetime
from urllib.parse import parse_qs

import MySQLdb

sys.path.append("/home/plight/air/")
from privateMysqlConfig import read_user, read_pass

# The page is a static file that sits next to this script.
PAGE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "air_out.html")

# query-string name (as air_in receives them) -> readings column
FIELDS = {
    "t41": "temp41",
    "t55": "temp55",
    "co2": "co2",
    "h41": "humidity41",
    "h55": "humidity55",
    "p1p0": "particulate1p0",
    "p2p5": "particulate2p5",
    "p4p0": "particulate4p0",
    "p10": "particulate10",
    "voc": "voc",
    "nox": "nox",
}

HOUR = 3600
DAY = 24 * HOUR
WINDOWS = {
    "6h": 6 * HOUR,
    "24h": DAY,
    "7d": 7 * DAY,
    "30d": 30 * DAY,
    "90d": 90 * DAY,
    "1y": 365 * DAY,
    "all": None,  # from the first reading
}
DEFAULT_WINDOW = "24h"

# Bucket widths to choose from. The device reports every 5 minutes (every 2
# in older data), so nothing finer than 5 minutes is worth drawing.
BUCKETS = [300, 600, 900, 1800, HOUR, 2 * HOUR, 3 * HOUR, 6 * HOUR, 12 * HOUR, DAY,
           2 * DAY, 7 * DAY]
TARGET_POINTS = 400


def connect():
    return MySQLdb.connect(host="localhost", user=read_user, passwd=read_pass, db="air")


def pick_bucket(span_seconds):
    """The smallest bucket that keeps the window to about TARGET_POINTS points."""
    for bucket in BUCKETS:
        if span_seconds / bucket <= TARGET_POINTS:
            return bucket
    return BUCKETS[-1]


def window_start(cursor, window, now):
    """Unix time the window starts at, or None if the table is empty."""
    span = WINDOWS[window]
    if span is not None:
        return now - span
    cursor.execute("select unix_timestamp(min(at_time)) from readings")
    (first,) = cursor.fetchone()
    return None if first is None else int(first)


def round_or_none(value):
    if value is None:
        return None
    value = float(value)
    return round(value, 2) if math.isfinite(value) else None


def bucket_expression(bucket):
    """SQL for the Unix time of the start of at_time's bucket. bucket is one
    of BUCKETS, never request input, so it is safe to put in the SQL."""
    if bucket < HOUR:
        return "floor(unix_timestamp(at_time) / {0}) * {0}".format(bucket)
    if bucket < DAY:
        hours = bucket // HOUR
        return ("unix_timestamp(timestamp(date(at_time)) + interval "
                "floor(hour(at_time) / {0}) * {0} hour)".format(hours))
    days = bucket // DAY
    return ("unix_timestamp(from_days(to_days(at_time) - "
            "mod(to_days(at_time), {0})))".format(days))


def bucketed(cursor, window):
    now = int(time.time())
    start = window_start(cursor, window, now)
    result = {"window": window, "fields": list(FIELDS), "end": now}
    if start is None:
        result.update(start=now, bucket=BUCKETS[0], t=[], n=[],
                      avg={f: [] for f in FIELDS}, min={f: [] for f in FIELDS},
                      max={f: [] for f in FIELDS})
        return result

    bucket = pick_bucket(max(now - start, 1))
    aggregates = []
    for column in FIELDS.values():
        aggregates += ["avg({0})".format(column), "min({0})".format(column),
                       "max({0})".format(column)]
    sql = ("select " + bucket_expression(bucket) + " as bucket_start, "
           "count(*), " + ", ".join(aggregates) + " "
           "from readings where at_time >= from_unixtime(%s) "
           "group by bucket_start order by bucket_start")
    cursor.execute(sql, (start,))
    rows = cursor.fetchall()

    result.update(start=start, bucket=bucket,
                  t=[int(row[0]) for row in rows], n=[int(row[1]) for row in rows],
                  avg={}, min={}, max={})
    for i, field in enumerate(FIELDS):
        base = 2 + 3 * i
        result["avg"][field] = [round_or_none(row[base]) for row in rows]
        result["min"][field] = [round_or_none(row[base + 1]) for row in rows]
        result["max"][field] = [round_or_none(row[base + 2]) for row in rows]
    return result


def latest(cursor):
    """The newest reading, keyed like air_in's query string, with an ISO
    timestamp in the server's time zone. None if the table is empty."""
    cursor.execute("select unix_timestamp(at_time), " + ", ".join(FIELDS.values())
                   + " from readings order by at_time desc limit 1")
    row = cursor.fetchone()
    if row is None:
        return None
    reading = {"timestamp": datetime.fromtimestamp(int(row[0])).astimezone().isoformat()}
    for field, value in zip(FIELDS, row[1:]):
        reading[field] = round_or_none(value)
    return reading


def raw_csv(cursor, window):
    now = int(time.time())
    start = window_start(cursor, window, now)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["at_time"] + list(FIELDS.values()))
    if start is not None:
        cursor.execute("select at_time, " + ", ".join(FIELDS.values())
                       + " from readings where at_time >= from_unixtime(%s) order by at_time",
                       (start,))
        for row in cursor.fetchall():
            writer.writerow([row[0].isoformat(sep=" ")] + [round_or_none(v) for v in row[1:]])
    return out.getvalue()


def respond(start_response, status, body, content_type, extra_headers=()):
    if isinstance(body, str):
        body = body.encode("utf-8")
    headers = [("Content-Type", content_type), ("Content-Length", str(len(body)))]
    headers += list(extra_headers)
    start_response(status, headers)
    return [body]


def application(environ, start_response):
    params = parse_qs(environ.get("QUERY_STRING", ""))
    fmt = params.get("format", ["html"])[0]
    if fmt == "html":
        # The page reads its own metric/window/unit settings in the browser.
        try:
            with open(PAGE_PATH, "rb") as page:
                html = page.read()
        except OSError:
            return respond(start_response, "500 Internal Server Error",
                           "air_out.html is missing; deploy it next to air_out.py",
                           "text/plain")
        return respond(start_response, "200 OK", html, "text/html; charset=utf-8")
    if fmt not in ("json", "csv", "latest"):
        return respond(start_response, "400 Bad Request",
                       "format must be html, json, csv or latest", "text/plain")
    window = params.get("window", [DEFAULT_WINDOW])[0]
    if window not in WINDOWS:
        return respond(start_response, "400 Bad Request",
                       "window must be one of: " + ", ".join(WINDOWS), "text/plain")

    db = connect()
    try:
        cursor = db.cursor()
        if fmt == "json":
            body = json.dumps(bucketed(cursor, window), separators=(",", ":"))
            return respond(start_response, "200 OK", body, "application/json",
                           [("Cache-Control", "max-age=60")])
        if fmt == "latest":
            reading = latest(cursor)
            if reading is None:
                return respond(start_response, "404 Not Found", "no readings yet",
                               "text/plain")
            return respond(start_response, "200 OK", json.dumps(reading),
                           "application/json", [("Cache-Control", "max-age=60")])
        filename = "kitchen-air-{0}.csv".format(window)
        return respond(start_response, "200 OK", raw_csv(cursor, window),
                       "text/csv; charset=utf-8",
                       [("Content-Disposition", 'attachment; filename="' + filename + '"')])
    finally:
        db.close()
