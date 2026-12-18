"""deploy/nginx.conf (Stage 17 Step 8b, Stage 18 PR 2): routing, error pass-through, sign-in rate limit, no client
address, the web app's routes and the security headers.

CI has no nginx, so the file is read with a small parser (directives, blocks, quotes, comments) and the
directives are checked against docs/api_design.md and configs/api.yaml. Includes of files that deploy/web.Dockerfile
copies into the image are expanded. `nginx -t` is part of the manual run (docs/setup.md).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

from api.config import load_api_config
from api.intake import body_limit

REPO = Path(__file__).resolve().parents[2]
TEXT = (REPO / "deploy" / "nginx.conf").read_text(encoding="utf-8")
WEB_DOCKERFILE = (REPO / "deploy" / "web.Dockerfile").read_text(encoding="utf-8")
# Container path -> repo file, from the image's COPY lines: an include nginx.conf names must be installed there.
INSTALLED = {dest: REPO / src for src, dest in re.findall(r"^COPY (deploy/\S+) (\S+)$", WEB_DOCKERFILE, re.M)}
(WEB_ROOT,) = re.findall(r"^COPY --from=build /web/dist (\S+)$", WEB_DOCKERFILE, re.M)
SECURITY_HEADERS = {  # team decision A13
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'self'; media-src 'self' blob:; base-uri 'self'; form-action 'self'; "
                               "frame-ancestors 'none'; object-src 'none'",
}
APP_ROUTE = '~ ^/(signin|analyze|live|history|history/req_[0-9a-f]{32}|overview|reviews|status)$'
ESCAPES = {"n": "\n", "t": "\t", "r": "\r"}
UNITS = {"": 1, "k": 1024, "m": 1024 ** 2, "g": 1024 ** 3}


class Node:
    def __init__(self, name: str, args: list[str], children: list[Node] | None):
        self.name, self.args, self.children = name, args, children

    def find(self, name: str) -> list[Node]:
        return [c for c in self.children or [] if c.name == name]

    def walk(self):
        for child in self.children or []:
            yield child
            yield from child.walk()


def tokenize(text: str) -> list[str]:
    tokens, i = [], 0
    while i < len(text):
        ch = text[i]
        if ch.isspace():
            i += 1
        elif ch == "#":
            i = text.find("\n", i) if "\n" in text[i:] else len(text)
        elif ch in "{};":
            tokens.append(ch)
            i += 1
        elif ch in "'\"":
            out, i = [], i + 1
            while text[i] != ch:
                if text[i] == "\\":
                    i += 1
                    out.append(ESCAPES.get(text[i], text[i]))
                else:
                    out.append(text[i])
                i += 1
            tokens.append("".join(out))
            i += 1
        else:
            match = re.compile(r"[^\s{};'\"]+").match(text, i)
            tokens.append(match.group())
            i = match.end()
    return tokens


def parse(tokens: list[str]) -> Node:
    """Nested Nodes; a block directive has children, a simple one has None."""
    stack = [Node("", [], [])]
    words: list[str] = []
    for token in tokens:
        if token == ";":
            stack[-1].children.append(Node(words[0], words[1:], None))
            words = []
        elif token == "{":
            node = Node(words[0], words[1:], [])
            stack[-1].children.append(node)
            stack.append(node)
            words = []
        elif token == "}":
            assert not words, f"unterminated directive {words}"
            stack.pop()
        else:
            words.append(token)
    assert len(stack) == 1 and not words, "unbalanced braces"
    return stack[0]


def expand(node: Node) -> Node:
    """A copy of node with each include of an installed repo file replaced by that file's directives."""
    children = []
    for child in node.children:
        if child.name == "include" and child.args[0] in INSTALLED:
            children.extend(parse(tokenize(INSTALLED[child.args[0]].read_text(encoding="utf-8"))).children)
        else:
            children.append(child if child.children is None else expand(child))
    return Node(node.name, node.args, children)


def load(text: str) -> Node:
    return expand(parse(tokenize(text)))


ROOT = load(TEXT)
(HTTP,) = ROOT.find("http")
(SERVER,) = HTTP.find("server")
LOCATIONS = {" ".join(n.args): n for n in SERVER.find("location")}


def resolve(path: str) -> str:
    """The location nginx picks: an exact match, else the longest prefix if it is ^~, else the first matching
    regex in file order, else that longest prefix."""
    if f"= {path}" in LOCATIONS:
        return f"= {path}"
    prefixes = [loc for loc in LOCATIONS if loc.startswith(("/", "^~ ")) and path.startswith(loc.split()[-1])]
    longest = max(prefixes, key=lambda loc: len(loc.split()[-1]))
    if longest.startswith("^~ "):
        return longest
    regexes = [loc for loc in LOCATIONS if loc.startswith("~ ") and re.search(loc[2:], path)]
    return regexes[0] if regexes else longest


def headers(location: Node, server: Node = SERVER, http: Node = HTTP) -> dict[str, list[str]]:
    """name -> value (and `always`) of the add_header lines nginx applies in a location: its own if it has any,
    else the server's, else the http block's."""
    for level in (location, server, http):
        if level.find("add_header"):
            return {n.args[0]: n.args[1:] for n in level.find("add_header")}
    return {}


def without_security_headers(root: Node) -> list[str]:
    """Locations that lack any of the three security headers with `always`."""
    (http,) = root.find("http")
    (server,) = http.find("server")
    return [" ".join(loc.args) for loc in server.find("location")
            if any(headers(loc, server, http).get(name) != [value, "always"] for name, value in SECURITY_HEADERS.items())]


def size_bytes(value: str) -> int:
    match = re.fullmatch(r"(\d+)([kmg]?)", value.lower())
    return int(match.group(1)) * UNITS[match.group(2)]


def seconds(value: str) -> int:
    match = re.fullmatch(r"(\d+)s", value)
    return int(match.group(1))


def section6_codes() -> set[tuple[str, int]]:
    """(code, HTTP status) rows of the docs/api_design.md §6 table."""
    doc = (REPO / "docs" / "api_design.md").read_text(encoding="utf-8")
    section = doc.split("## 6. Errors", 1)[1].split("\n## ", 1)[0]
    return {(c, int(s)) for c, s in re.findall(r"^\| `([a-z_]+)` \| (\d{3}) \|", section, re.M)}


# Error pass-through (§6)

def test_api_errors_are_not_intercepted():
    assert not any(n.name == "proxy_intercept_errors" for n in ROOT.walk())


def test_error_pages_cover_only_nginx_own_answers():
    codes = {int(a) for n in SERVER.find("error_page") for a in n.args if a.isdigit()}
    # Never 500: it comes from the API unchanged. 503 is nginx's own upload-slot refusal only: with
    # proxy_intercept_errors off, the API's own 503 (with its request ID) still passes unchanged.
    assert codes == {404, 413, 429, 502, 503, 504}
    assert [n.args for n in ROOT.walk() if n.name == "error_page" and n not in SERVER.find("error_page")] == [["404", "/__app_not_found"]]
    (gateway,) = [n for n in SERVER.find("error_page") if "502" in n.args]
    assert gateway.args == ["502", "504", "=503", "@unavailable"]
    (slots,) = [n for n in SERVER.find("error_page") if n.args[0] == "503"]
    assert slots.args == ["503", "@unavailable"]


def test_nginx_answers_use_the_section6_shape_and_codes():
    rows = section6_codes()
    targets = {n.args[-1] for n in SERVER.find("error_page")}
    assert targets == {"@not_found", "@too_large", "@too_many", "@unavailable"}
    expected = {"@not_found": "not_found", "@too_large": "file_too_large", "@too_many": "too_many_requests",
                "@unavailable": "analysis_unavailable"}
    for target in targets:
        location = LOCATIONS[target]
        assert location.find("default_type")[0].args == ["application/json"]
        (types,) = location.find("types")  # empty, so /assets/missing.js is not answered as JavaScript
        assert types.children == []
        (ret,) = location.find("return")
        status, body = int(ret.args[0]), json.loads(ret.args[1])
        assert set(body) == {"error"} and set(body["error"]) == {"code", "message", "request_id"}
        assert body["error"]["request_id"] is None
        assert body["error"]["code"] == expected[target]
        assert (body["error"]["code"], status) in rows


def test_nginx_own_503_carries_retry_after_equal_to_the_config():
    retry = [n.args for n in LOCATIONS["@unavailable"].find("add_header") if n.args[0] == "Retry-After"]
    assert retry == [["Retry-After", str(load_api_config().analysis_retry_after_s), "always"]]


def test_only_the_unavailable_answer_sets_retry_after():
    setters = [n for n in ROOT.walk() if n.name == "add_header" and n.args[0] == "Retry-After"]
    assert len(setters) == 1 and setters[0] in LOCATIONS["@unavailable"].find("add_header")


def test_body_limit_and_timeouts_sit_above_the_api_limits():
    config = load_api_config()
    (limit,) = SERVER.find("client_max_body_size")
    assert size_bytes(limit.args[0]) > body_limit(config)  # the API's own 413 answers first
    for name in ("proxy_read_timeout", "proxy_send_timeout"):
        (timeout,) = SERVER.find(name)
        assert seconds(timeout.args[0]) > config.analysis_timeout_s  # the API's own 504 answers first


# Sign-in rate limit (§4.8, §9)

MAPS = {n.args[1]: n for n in HTTP.find("map")}


def test_rate_limit_keys_only_post_by_client_address():
    assert set(MAPS) == {"$signin_limit_key", "$signin_all_key", "$upload_slot_key"}
    mapping = MAPS["$signin_limit_key"]
    assert mapping.args == ["$request_method", "$signin_limit_key"]
    assert {n.name: n.args for n in mapping.children} == {"POST": ["$binary_remote_addr"], "default": [""]}
    zones = {n.args[1].split(":")[0]: n.args for n in HTTP.find("limit_req_zone")}
    assert zones["zone=signin"] == ["$signin_limit_key", "zone=signin:1m", "rate=10r/m"]
    assert HTTP.find("limit_req_status")[0].args == ["429"]


def test_sign_in_backstop_is_one_constant_key_for_post_only():
    # ADR 0020 points 7 and 12: a limit that does not depend on the address.
    mapping = MAPS["$signin_all_key"]
    assert mapping.args == ["$request_method", "$signin_all_key"]
    assert {n.name: n.args for n in mapping.children} == {"POST": ["signin"], "default": [""]}
    zones = {n.args[1].split(":")[0]: n.args for n in HTTP.find("limit_req_zone")}
    assert set(zones) == {"zone=signin", "zone=signin_all"}
    assert zones["zone=signin_all"] == ["$signin_all_key", "zone=signin_all:1m", "rate=30r/m"]


def test_rate_limit_applies_only_to_the_session_route_with_burst_and_nodelay():
    limited = [loc for loc, node in LOCATIONS.items() if node.find("limit_req")]
    assert limited == ["= /api/session"]
    assert [n.args for n in LOCATIONS["= /api/session"].find("limit_req")] == [
        ["zone=signin", "burst=5", "nodelay"], ["zone=signin_all", "burst=10", "nodelay"]]
    assert [n for n in ROOT.walk() if n.name == "limit_req"] == LOCATIONS["= /api/session"].find("limit_req")


# Upload slots (ADR 0020 point 12)

def test_upload_slots_count_post_only_with_a_constant_key():
    mapping = MAPS["$upload_slot_key"]
    assert mapping.args == ["$request_method", "$upload_slot_key"]
    assert {n.name: n.args for n in mapping.children} == {"POST": ["uploads"], "default": [""]}
    (zone,) = HTTP.find("limit_conn_zone")
    assert zone.args == ["$upload_slot_key", "zone=uploads:1m"]
    assert resolve("/api/analyses") == "= /api/analyses"
    assert resolve("/api/analyses/req_" + "0" * 32) == "/api/"  # a saved result is not an upload
    limited = [loc for loc, node in LOCATIONS.items() if node.find("limit_conn")]
    assert limited == ["= /api/analyses"]
    assert [n for n in ROOT.walk() if n.name == "limit_conn"] == LOCATIONS["= /api/analyses"].find("limit_conn")


def test_a_full_upload_slot_set_answers_nginx_own_503_with_retry_after():
    uploads = LOCATIONS["= /api/analyses"]
    assert uploads.find("limit_conn_status")[0].args == ["503"]
    targets = {n.args[-1] for n in SERVER.find("error_page") if "503" in n.args}
    assert targets == {"@unavailable"}  # the one Retry-After (test_only_the_unavailable_answer_sets_retry_after)


def test_upload_slots_times_body_limit_fit_the_nginx_tmpfs():
    (slots,) = LOCATIONS["= /api/analyses"].find("limit_conn")
    (limit,) = SERVER.find("client_max_body_size")
    compose = yaml.safe_load((REPO / "docker-compose.yml").read_text(encoding="utf-8"))
    (entry,) = [t for t in compose["services"]["web"]["tmpfs"] if t.split(":", 1)[0] == "/var/cache/nginx"]
    match = re.search(r"size=(\d+)([kmg]?)(?:,|$)", entry)
    tmpfs = int(match.group(1)) * UNITS[match.group(2)]
    assert slots.args[0] == "uploads"
    assert int(slots.args[1]) * size_bytes(limit.args[0]) <= tmpfs


# Visitor address from the sidecar (ADR 0020 point 7, check C1)

def test_real_ip_comes_only_from_x_forwarded_for_on_the_sidecar_address():
    assert [n.args for n in SERVER.find("real_ip_header")] == [["X-Forwarded-For"]]
    assert [n.args for n in SERVER.find("real_ip_recursive")] == [["off"]]
    (trusted,) = SERVER.find("set_real_ip_from")
    assert re.fullmatch(r"\d+\.\d+\.\d+\.\d+", trusted.args[0])  # one address, never a network
    everywhere = [n for n in ROOT.walk() if n.name.startswith(("real_ip", "set_real_ip"))]
    assert everywhere == [n for n in SERVER.children if n.name.startswith(("real_ip", "set_real_ip"))]
    prod = yaml.load((REPO / "docker-compose.prod.yml").read_text(encoding="utf-8"),  # noqa: S506
                     Loader=_ResetLoader)
    sidecar = prod["services"]["ts-vsd"]["networks"]["default"]["ipv4_address"]
    assert trusted.args[0] == sidecar
    (subnet,) = prod["networks"]["default"]["ipam"]["config"]
    network, bits = subnet["subnet"].split("/")
    assert network.rsplit(".", 1)[0] == sidecar.rsplit(".", 1)[0] and bits == "24"


class _ResetLoader(yaml.SafeLoader):
    """Compose's !reset tag, read as its plain value (tests/deploy/test_deploy_prod.py has the full loader)."""


_ResetLoader.add_constructor("!reset", lambda loader, node: None)


# No client address (§1, §7)

def test_no_client_address_or_request_header_variable_outside_the_rate_limit_map():
    for banned in ("$remote_addr", "$http_", "$proxy_add_x_forwarded_for", "$realip", "$proxy_protocol_addr",
                   "$request ", "$request_uri", "$args", "$query_string"):
        assert banned not in TEXT.replace("$binary_remote_addr", ""), banned
    uses = [n for n in ROOT.walk() if "$binary_remote_addr" in n.args]
    assert len(uses) == 1 and uses[0].name == "POST"


def test_logs_use_the_address_free_format_and_errors_only_at_crit():
    (fmt,) = HTTP.find("log_format")
    assert fmt.args[0] == "vsd"
    access = [n for n in ROOT.walk() if n.name == "access_log"]
    assert access and all(n.args[-1] == "vsd" for n in access)
    errors = [n for n in ROOT.walk() if n.name == "error_log"]
    assert errors and all(n.args[-1] == "crit" for n in errors)
    assert not ROOT.find("include") and HTTP.find("include")[0].args == ["/etc/nginx/mime.types"]
    assert all("conf.d" not in a for n in ROOT.walk() if n.name == "include" for a in n.args)
    assert HTTP.find("server_tokens")[0].args == ["off"]


def proxy_headers(location: Node) -> dict[str, str]:
    """The proxy_set_header lines nginx applies in a location: its own if it has any, else the server's."""
    level = location if location.find("proxy_set_header") else SERVER
    return {n.args[0]: n.args[1] for n in level.find("proxy_set_header")}


def test_forwarded_headers_are_cleared_towards_the_api():
    cleared = {n.args[0]: n.args[1] for n in SERVER.find("proxy_set_header")}
    assert cleared == {"X-Forwarded-For": "", "X-Real-IP": "", "Forwarded": ""}
    # A location with its own proxy_set_header does not inherit these: only /api/live has its own, and it
    # repeats them (test_live_location_sets_the_server_headers_plus_upgrade_only).
    assert [loc for loc, node in LOCATIONS.items() if node.find("proxy_set_header")] == ["= /api/live"]
    for loc, node in LOCATIONS.items():
        if node.find("proxy_pass"):
            assert {name: proxy_headers(node).get(name) for name in cleared} == cleared, loc


# WebSocket /api/live (§4.9, L1)

def test_live_location_upgrades_with_http_1_1_and_constant_headers():
    assert resolve("/api/live") == "= /api/live"
    live = LOCATIONS["= /api/live"]
    assert live.find("proxy_http_version")[0].args == ["1.1"]
    headers_set = proxy_headers(live)
    assert (headers_set["Upgrade"], headers_set["Connection"]) == ("websocket", "upgrade")
    assert not [n for n in live.walk() for a in n.args if "$" in a]  # never a request-header variable


def test_live_location_sets_the_server_headers_plus_upgrade_only():
    live = [(n.args[0], n.args[1]) for n in LOCATIONS["= /api/live"].find("proxy_set_header")]
    server = [(n.args[0], n.args[1]) for n in SERVER.find("proxy_set_header")]
    assert live == server + [("Upgrade", "websocket"), ("Connection", "upgrade")]


def test_live_idle_timeout_is_below_the_proxy_read_timeout():
    # The location sets no timeout of its own, so the server's proxy_read_timeout closes a silent socket; the
    # API's own live_idle_timeout_s must end the session first, in every shipped config.
    live = LOCATIONS["= /api/live"]
    assert not live.find("proxy_read_timeout") and not live.find("proxy_send_timeout")
    (timeout,) = SERVER.find("proxy_read_timeout")
    for name in ("api.yaml", "api.bundle.yaml"):
        config = load_api_config(REPO / "configs" / name)
        assert seconds(timeout.args[0]) > config.live_idle_timeout_s, name


# Routing (§2)

def test_only_api_paths_are_proxied_and_root_redirects_to_analyze():
    proxied = {loc: node.find("proxy_pass")[0].args for loc, node in LOCATIONS.items() if node.find("proxy_pass")}
    assert proxied == {"= /api/session": ["http://api:8000"], "= /api/live": ["http://api:8000"],
                       "= /api/analyses": ["http://api:8000"], "/api/": ["http://api:8000"]}
    assert LOCATIONS["= /"].find("return")[0].args == ["302", "/analyze"]
    assert SERVER.find("absolute_redirect")[0].args == ["off"]  # Location: /analyze, not http://localhost:80/...
    assert LOCATIONS["/"].find("return")[0].args == ["404"]


def test_api_blocks_gain_only_the_security_headers():
    def rest(loc):
        return [(n.name, n.args) for n in LOCATIONS[loc].children if n.name != "add_header"]
    assert rest("= /api/session") == [("limit_req", ["zone=signin", "burst=5", "nodelay"]),
                                      ("limit_req", ["zone=signin_all", "burst=10", "nodelay"]),
                                      ("proxy_pass", ["http://api:8000"])]
    assert rest("= /api/analyses") == [("limit_conn", ["uploads", "4"]), ("limit_conn_status", ["503"]),
                                       ("proxy_pass", ["http://api:8000"])]
    assert rest("/api/") == [("proxy_pass", ["http://api:8000"])]
    # /api/live: everything of /api/ plus the upgrade (HTTP/1.1, the repeated server headers, Upgrade, Connection).
    assert [entry for entry in rest("= /api/live") if entry[0] not in ("proxy_http_version", "proxy_set_header")] == \
        rest("/api/")


def test_app_routes_serve_index_html_without_caching():
    paths = ["/signin", "/analyze", "/live", "/history", "/history/req_" + "0" * 32, "/history/req_" + "a1" * 16,
             "/overview", "/reviews", "/status"]
    for path in paths:
        assert resolve(path) == APP_ROUTE, path
    app = LOCATIONS[APP_ROUTE]
    assert app.find("root")[0].args == [WEB_ROOT]
    assert app.find("try_files")[0].args == ["/index.html", "=404"]
    assert headers(app)["Cache-Control"] == ["no-cache"]  # no `always`: not on a 404


def test_unknown_browser_paths_render_the_app_with_404():
    paths = ["/history/foo", "/history/req_" + "0" * 31, "/history/req_" + "A" * 32, "/history/req_" + "0" * 33,
             "/signinx", "/analyze/", "/Analyze", "/live/", "/Live", "/live/extra", "/reviews/", "/Reviews", "/index.html", "/history/", "/docs", "/favicon.ico"]
    for path in paths:
        assert resolve(path) == ("= /docs" if path == "/docs" else "/"), path
    fallback = LOCATIONS["/"]
    assert fallback.find("return")[0].args == ["404"]
    assert fallback.find("error_page")[0].args == ["404", "/__app_not_found"]
    target = LOCATIONS["= /__app_not_found"]
    assert target.find("internal")
    assert target.find("root")[0].args == [WEB_ROOT]
    assert target.find("try_files")[0].args == ["/index.html", "=404"]
    assert resolve("/api/unknown") == "/api/"


def test_assets_are_files_only_and_cached_as_immutable():
    assert resolve("/assets/index-abc.js") == "^~ /assets/"
    assets = LOCATIONS["^~ /assets/"]
    assert assets.find("root")[0].args == [WEB_ROOT]
    assert assets.find("try_files")[0].args == ["$uri", "=404"]  # never index.html
    assert not assets.find("index") and not assets.find("autoindex")
    assert headers(assets)["Cache-Control"] == ["public, max-age=31536000, immutable"]
    cached = {loc for loc, node in LOCATIONS.items() if "Cache-Control" in headers(node)}
    assert cached == {APP_ROUTE, "^~ /assets/"}


def test_bundled_fonts_are_files_only_with_security_headers():
    for name in ("public-sans-400", "public-sans-600", "ibm-plex-mono-400", "ibm-plex-mono-600"):
        path = f"/fonts/{name}.woff2"
        assert (REPO / "web" / "public" / path.lstrip("/")).is_file(), path
        assert resolve(path) == "^~ /fonts/"
    fonts = LOCATIONS["^~ /fonts/"]
    assert fonts.find("root")[0].args == [WEB_ROOT]
    assert fonts.find("try_files")[0].args == ["$uri", "=404"]
    assert not fonts.find("index") and not fonts.find("autoindex")
    assert "Cache-Control" not in headers(fonts)  # names are not content-hashed
    assert all(headers(fonts)[name] == [value, "always"] for name, value in SECURITY_HEADERS.items())


# Security headers (A13)

def test_every_location_sends_the_three_security_headers_always():
    assert without_security_headers(ROOT) == []
    assert set(INSTALLED) >= {"/etc/nginx/nginx.conf", "/etc/nginx/vsd_security_headers.conf"}


def test_header_check_catches_one_header_missing_from_one_location():
    include = "            include /etc/nginx/vsd_security_headers.conf;\n"
    two = ('            add_header Referrer-Policy "strict-origin-when-cross-origin" always;\n'
           '            add_header X-Content-Type-Options "nosniff" always;\n')
    planted = TEXT.replace("location @not_found {\n" + include, "location @not_found {\n" + two, 1)
    assert planted != TEXT
    assert without_security_headers(load(planted)) == ["@not_found"]


def test_referrer_policy_is_never_no_referrer():
    assert not [n for n in ROOT.walk() for a in n.args if "no-referrer" in a.lower()]
    assert not [n for n in ROOT.walk() if n.name == "add_header" and n.args[0] == "Referrer-Policy"
                and n.args[1] != SECURITY_HEADERS["Referrer-Policy"]]


def test_fastapi_docs_routes_are_not_routed():
    for path in ("/docs", "/redoc", "/openapi.json"):
        location = LOCATIONS[resolve(path)]
        assert location.find("return")[0].args == ["404"]
        assert not location.find("proxy_pass") and not location.find("error_page")


def test_parser_reads_quotes_escapes_and_comments():
    root = parse(tokenize("a 'x;y' \"q\\\"\"; # c { ;\nb { c '' ; }\n"))
    assert [(n.name, n.args) for n in root.children] == [("a", ["x;y", 'q"']), ("b", [])]
    assert root.find("b")[0].children[0].args == [""]
