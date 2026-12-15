# The old temperature graph. air_out now draws every chart, so this sends
# old links and bookmarks there, opened on the temperature chart. A 302
# rather than a 301, so browsers don't cache it forever in case this URL
# is ever reused.


def application(environ, start_response):
    # Sibling URL of this one, wherever it's mounted and whether the server
    # maps extensionless names (/air_graph) or files (/air_graph.py).
    base, _, name = environ.get("SCRIPT_NAME", "").rpartition("/")
    target = "air_out.py" if name.endswith(".py") else "air_out"
    location = base + "/" + target + "?metric=temperature"
    body = ('<a href="' + location + '">Moved to air_out</a>').encode("utf-8")
    start_response("302 Found", [
        ("Location", location),
        ("Content-Type", "text/html; charset=utf-8"),
        ("Content-Length", str(len(body))),
    ])
    return [body]
