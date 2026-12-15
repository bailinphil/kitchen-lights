# Source - https://stackoverflow.com/a

# Posted by hewi, modified by community. See post 'Timeline' for change history

# Retrieved 2025-12-25, License - CC BY-SA 4.0

# Receives air quality readings from the kitchen-lights ESP32 and stores them.
#
# Each request must be signed. The device sends
#     ?t41=..&t55=..&co2=..&h41=..&h55=..&p1p0=..&p2p5=..&p4p0=..&p10=..&voc=..&nox=..&ts=<unix seconds>&sig=<hex>
# where sig is HMAC-SHA256, keyed with the shared secret air_hmac_key, over
# everything in the query string before "&sig=". ts is the device's idea of
# this server's clock (it reads it from the Date header of our responses).
# A request is accepted only if the signature matches, ts is within
# MAX_CLOCK_SKEW_SECONDS of now, and ts is newer than every reading already
# stored, so a captured request can't be altered or replayed.
#
# Needs, in /home/plight/air/privateMysqlConfig.py: write_user, write_pass and
# air_hmac_key (the same string as AIR_HMAC_KEY in the firmware's
# network_credentials.h). Needs the device_ts column; see add_device_ts.sql.

import hashlib
import hmac
import math
import sys
import time
from urllib.parse import parse_qs

import MySQLdb

sys.path.append("/home/plight/air/")
from privateMysqlConfig import write_user, write_pass, air_hmac_key

MAX_CLOCK_SKEW_SECONDS = 300

# query parameter -> readings column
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


def signed_portion(query_string):
    """Return the part of the query string the signature covers, or None if
    the signature is missing or wrong."""
    message, separator, signature = query_string.rpartition("&sig=")
    if not separator:
        return None
    expected = hmac.new(air_hmac_key.encode("utf-8"), message.encode("utf-8"),
                        hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature.lower()):
        return None
    return message


def parse_reading(message):
    """Return (device_ts, {column: value}) from the signed query string, or
    None if any field is missing, repeated or not a finite number."""
    params = parse_qs(message, keep_blank_values=True)
    if set(params) != set(FIELDS) | {"ts"}:
        return None
    if any(len(values) != 1 for values in params.values()):
        return None
    try:
        device_ts = int(params["ts"][0])
        values = {column: float(params[name][0]) for name, column in FIELDS.items()}
    except ValueError:
        return None
    if not all(math.isfinite(value) for value in values.values()):
        return None
    return device_ts, values


def respond(start_response, status, text):
    output = text.encode("utf-8")
    start_response(status, [("Content-type", "text/plain"),
                            ("Content-Length", str(len(output)))])
    return [output]


def application(environ, start_response):
    message = signed_portion(environ.get("QUERY_STRING", ""))
    if message is None:
        return respond(start_response, "403 Forbidden", "bad signature")

    reading = parse_reading(message)
    if reading is None:
        return respond(start_response, "400 Bad Request", "malformed reading")
    device_ts, values = reading

    if abs(time.time() - device_ts) > MAX_CLOCK_SKEW_SECONDS:
        return respond(start_response, "403 Forbidden", "stale timestamp")

    db = MySQLdb.connect(host="localhost", user=write_user, passwd=write_pass, db="air")
    try:
        cursor = db.cursor()
        cursor.execute("select max(device_ts) from readings")
        (latest_ts,) = cursor.fetchone()
        if latest_ts is not None and device_ts <= latest_ts:
            return respond(start_response, "403 Forbidden", "replayed timestamp")

        columns = list(values) + ["device_ts"]
        parameters = list(values.values()) + [device_ts]
        # Column names come from FIELDS above, never from the request.
        sql = "insert into readings ({}) values ({})".format(
            ", ".join(columns), ", ".join(["%s"] * len(columns)))
        try:
            cursor.execute(sql, parameters)
        except MySQLdb.IntegrityError:
            # A concurrent request with the same ts got in first (the unique
            # index on device_ts catches the race the max() check can't).
            return respond(start_response, "403 Forbidden", "replayed timestamp")
        db.commit()
    finally:
        db.close()

    return respond(start_response, "200 OK", "success")
