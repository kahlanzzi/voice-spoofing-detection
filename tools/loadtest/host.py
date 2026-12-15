"""Host script for P4 parts 1 and 2 (brief "What the tools/loadtest PR must contain", 2). Runs on the production
host, in the WSL Ubuntu shell, from the repo folder, with the standard library only:

    python3 tools/loadtest/host.py config  --project vsd --host-label "Khalil PC" --out ~/p4/host_config.json
    python3 tools/loadtest/host.py sample  --project vsd --out ~/p4 [--tmpfs]     # during every client run
    python3 tools/loadtest/host.py u5      --project vsd --out ~/p4               # quiet host, before U1
    python3 tools/loadtest/host.py u7      --project vsd --out ~/p4 --files ...  # with the client's u7
    python3 tools/loadtest/host.py export-purge --project vsd --out ~/p4 <client result files>
    python3 tools/loadtest/host.py export-live  --project vsd --out ~/p4 <client V1-V6 files>     # part 2

It reads only container memory, CPU, tmpfs use, worker memory, start log lines and the config values below. It
never prints environment variables or .env, and never reads audio. Containers are found by their Compose labels,
so it works for `docker compose -p vsd ...` without the compose files.

Memory comes from `docker exec <container> cat /sys/fs/cgroup/memory.current memory.peak`: under Docker Desktop
the containers' cgroups live in Docker's own VM, not in the WSL Ubuntu distribution.
"""
from __future__ import annotations

import argparse
import json
import re
import secrets
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path

SCHEMA_VERSION = 1
GIB = 1024 ** 3
STOP_GIB = 3.3  # brief "Safety rules": summed memory above this ends the run
REQUEST_ID = re.compile(r"req_[0-9a-f]{32}")
CONFIG_KEYS = ("analysis_workers", "analysis_timeout_s", "analysis_retry_after_s",
               "analysis_worker_start_timeout_s", "max_size_bytes", "max_duration_s", "formats", "analyzer",
               "bundle_manifest_sha256")
START_WAITING = "Waiting for application startup"
START_COMPLETE = "Application startup complete"

# Part 2 (L1): recorded when the deployed API has them, null otherwise. v0.2.0 (part 1) has no live_* keys, so
# they are read with a default: the same host.py works on both stacks.
LIVE_CONFIG_KEYS = ("live_sessions_max", "live_max_message_bytes", "live_window_backlog", "live_idle_timeout_s",
                    "live_max_session_s", "live_sample_rate_min", "live_sample_rate_max")
LIVE_SESSION_ID = re.compile(r"live_[0-9a-f]{32}")
# Runs inside the api container (python there): only the config values P4 records, never a secret.
_CONFIG_SNIPPET = (
    "import json; from api.config import load_api_config; c = load_api_config(); "
    f"print(json.dumps({{**{{k: getattr(c, k) for k in {CONFIG_KEYS!r}}}, "
    f"**{{k: getattr(c, k, None) for k in {LIVE_CONFIG_KEYS!r}}}}}))"
)
# Runs inside the api container: the analysis workers (spawned by multiprocessing) and their memory.
_WORKERS_SNIPPET = r"""
import json, os
out = []
for pid in os.listdir('/proc'):
    if not pid.isdigit():
        continue
    try:
        cmd = open(f'/proc/{pid}/cmdline', 'rb').read().replace(b'\0', b' ').decode()
        status = open(f'/proc/{pid}/status').read()
    except OSError:
        continue
    if 'multiprocessing.spawn' not in cmd or 'resource_tracker' in cmd:
        continue
    kb = {l.split(':')[0]: int(l.split()[1]) for l in status.splitlines() if l.startswith(('VmHWM', 'VmRSS'))}
    out.append({'pid': int(pid), 'vmhwm_kb': kb.get('VmHWM'), 'vmrss_kb': kb.get('VmRSS')})
print(json.dumps(sorted(out, key=lambda w: w['pid'])))
"""


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def docker(*args: str, timeout: float = 60) -> str:
    result = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)
    if result.returncode != 0:
        raise RuntimeError(f"docker {args[0]} failed: {result.stderr.strip()[:300]}")
    return result.stdout


def containers(project: str) -> dict[str, str]:
    """Compose service name -> running container ID, for one project."""
    out = docker("ps", "--filter", f"label=com.docker.compose.project={project}",
                 "--format", '{{.ID}} {{.Label "com.docker.compose.service"}}')
    found = {}
    for line in out.splitlines():
        if line.strip():
            cid, service = line.split(maxsplit=1)
            found[service] = cid
    if "api" not in found:
        raise SystemExit(f"no running api container in Compose project {project!r}")
    return found


class Output:
    """One JSON Lines file per host run, header first (same rules as the client's result files)."""

    def __init__(self, out_dir: Path, kind: str, header: dict):
        out_dir.mkdir(parents=True, exist_ok=True)
        self.run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "-" + secrets.token_hex(3)
        self.path = out_dir / f"{self.run_id}_host_{kind}.jsonl"
        self._fh = self.path.open("x", encoding="utf-8", newline="\n")
        self._lock = threading.Lock()
        self.write({"type": "header", "schema_version": SCHEMA_VERSION, "run_id": self.run_id,
                    "measurement": f"host_{kind}", "started_utc": utc_now(), **header})

    def write(self, record: dict) -> None:
        with self._lock:
            self._fh.write(json.dumps(record, sort_keys=True) + "\n")
            self._fh.flush()

    def close(self) -> None:
        self.write({"type": "end", "ended_utc": utc_now()})
        self._fh.close()
        print(f"host file: {self.path}")


def cgroup_memory(container: str) -> dict:
    """memory.current and memory.peak in bytes (peak is None where the kernel has no memory.peak)."""
    out = docker("exec", container, "sh", "-c",
                 "cat /sys/fs/cgroup/memory.current; cat /sys/fs/cgroup/memory.peak 2>/dev/null || echo none",
                 timeout=20).split()
    return {"current": int(out[0]), "peak": int(out[1]) if out[1:] and out[1] != "none" else None}


def tmpfs_used(container: str, path: str) -> int:
    """Bytes used on one mount (df -B1 inside the container)."""
    lines = docker("exec", container, "df", "-B1", path, timeout=10).splitlines()
    return int(lines[-1].split()[2])


def wait_healthy(container: str, timeout_s: float = 180) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        state = docker("inspect", "--format", "{{.State.Health.Status}}", container).strip()
        if state == "healthy":
            return
        time.sleep(1)
    raise SystemExit(f"api container not healthy after {timeout_s} s")


def workers(container: str) -> list[dict]:
    return json.loads(docker("exec", container, "python", "-c", _WORKERS_SNIPPET, timeout=30))


def parse_start_seconds(log: str) -> float | None:
    """Seconds from the first 'Waiting for application startup' to the next 'Application startup complete'
    in `docker logs --timestamps` output (the P1 method, Entry 217)."""
    waiting = None
    for line in log.splitlines():
        stamp, _, text = line.partition(" ")
        if START_WAITING in text and waiting is None:
            waiting = _parse_stamp(stamp)
        elif START_COMPLETE in text and waiting is not None:
            return (_parse_stamp(stamp) - waiting).total_seconds()
    return None


def _parse_stamp(stamp: str) -> datetime:
    """Docker's RFC 3339 nano timestamps, cut to microseconds."""
    main, _, frac = stamp.rstrip("Z").partition(".")
    return datetime.fromisoformat(f"{main}.{(frac + '000000')[:6]}+00:00")


# --- commands -------------------------------------------------------------------------------------------------

def cmd_config(args) -> int:
    """The values the client puts in every result header: the deployed config, tmpfs sizes and images."""
    found = containers(args.project)
    config = json.loads(docker("exec", found["api"], "python", "-c", _CONFIG_SNIPPET))
    images, tmpfs = {}, {}
    for service, cid in sorted(found.items()):
        info = json.loads(docker("inspect", cid))[0]
        images[service] = {"image": info["Config"]["Image"], "image_id": info["Image"]}
        tmpfs[service] = info["HostConfig"].get("Tmpfs") or {}
    data = {"type": "host_config", "created_utc": utc_now(), "host_label": args.host_label,
            "project": args.project, "config": config, "tmpfs": tmpfs, "images": images}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {args.out}; K = {config['analysis_workers']}, analyzer = {config['analyzer']}")
    return 0


def cmd_sample(args) -> int:
    """Memory and CPU per container every 2 s; with --tmpfs, api /tmp and web /var/cache/nginx every 0.3 s (U6).
    Ctrl+C ends it. Summed memory.current above --stop-gib restarts the api container (dropping the load, so the
    client stops after its consecutive-5xx limit) and ends the sampler: the PC must not go down."""
    found = containers(args.project)
    out = Output(args.out, "sample", {"project": args.project, "label": args.label, "stop_gib": args.stop_gib,
                                      "containers": sorted(found), "tmpfs_loop": args.tmpfs})
    stop = threading.Event()

    def memory_loop():
        while not stop.is_set():
            t = time.monotonic()
            record = {"type": "memory", "utc": utc_now(), "containers": {}}
            for service, cid in found.items():
                try:
                    record["containers"][service] = cgroup_memory(cid)
                except (RuntimeError, subprocess.TimeoutExpired, ValueError) as exc:
                    record["containers"][service] = {"error": str(exc)[:200]}
            total = sum(c.get("current", 0) for c in record["containers"].values())
            record["sum_current_bytes"] = total
            out.write(record)
            if total > args.stop_gib * GIB:
                out.write({"type": "safety_stop", "utc": utc_now(), "sum_current_bytes": total})
                print(f"SAFETY STOP: memory {total / GIB:.2f} GiB > {args.stop_gib} GiB; restarting api",
                      file=sys.stderr)
                docker("restart", found["api"], timeout=120)
                stop.set()
                return
            stop.wait(max(0.0, 2.0 - (time.monotonic() - t)))

    def cpu_loop():
        while not stop.is_set():
            try:
                lines = docker("stats", "--no-stream", "--format", "{{json .}}", *found.values(), timeout=30)
            except (RuntimeError, subprocess.TimeoutExpired) as exc:
                out.write({"type": "stats_error", "utc": utc_now(), "error": str(exc)[:200]})
                stop.wait(2)
                continue
            by_id = {cid[:12]: s for s, cid in found.items()}
            for line in lines.splitlines():
                s = json.loads(line)
                out.write({"type": "docker_stats", "utc": utc_now(), "service": by_id.get(s.get("ID", "")[:12]),
                           "cpu_perc": s.get("CPUPerc"), "mem_usage": s.get("MemUsage"),
                           "mem_perc": s.get("MemPerc")})

    def tmpfs_loop():
        mounts = (("api", "/tmp"), ("web", "/var/cache/nginx"))
        while not stop.is_set():
            t = time.monotonic()
            record = {"type": "tmpfs", "utc": utc_now()}
            for service, path in mounts:
                try:
                    record[f"{service}:{path}"] = tmpfs_used(found[service], path)
                except (RuntimeError, subprocess.TimeoutExpired, KeyError, ValueError, IndexError) as exc:
                    record[f"{service}:{path}"] = {"error": str(exc)[:200]}
            out.write(record)
            stop.wait(max(0.0, 0.3 - (time.monotonic() - t)))

    loops = [memory_loop, cpu_loop] + ([tmpfs_loop] if args.tmpfs else [])
    threads = [threading.Thread(target=f, daemon=True) for f in loops]
    for t in threads:
        t.start()
    print("sampling; Ctrl+C to stop", file=sys.stderr)
    try:
        while not stop.is_set():
            stop.wait(0.5)
    except KeyboardInterrupt:
        stop.set()
    for t in threads:
        t.join(timeout=35)
    out.close()
    return 0


def cmd_u5(args) -> int:
    """U5: restart the api container --restarts times on the quiet host; seconds from 'Waiting for application
    startup' to 'Application startup complete' each time (the P1 method, Entry 217)."""
    api = containers(args.project)["api"]
    out = Output(args.out, "u5", {"project": args.project, "restarts": args.restarts})
    for i in range(args.restarts):
        since = utc_now()
        docker("restart", api, timeout=120)
        wait_healthy(api)
        log = subprocess.run(["docker", "logs", "--timestamps", "--since", since, api],
                             capture_output=True, text=True, timeout=60)
        seconds = parse_start_seconds(log.stdout + log.stderr)
        out.write({"type": "start", "index": i, "restarted_utc": since, "start_seconds": seconds})
        print(f"restart {i + 1}: {seconds} s", file=sys.stderr)
        time.sleep(args.pause_seconds)
    out.close()
    return 0


def cmd_u7(args) -> int:
    """U7, host side: before each client upload, restart the api (fresh workers, so VmHWM is this file's peak),
    say READY, wait for the client's upload, then read every worker's VmHWM and VmRSS."""
    api = containers(args.project)["api"]
    out = Output(args.out, "u7", {"project": args.project, "files": args.files})
    for name in args.files:
        docker("restart", api, timeout=120)
        wait_healthy(api)
        before = workers(api)
        out.write({"type": "workers_before", "file": name, "utc": utc_now(), "workers": before})
        input(f"[{name}] READY: tell the client operator to upload, then press Enter when it is done... ")
        after = workers(api)
        peak = max((w["vmhwm_kb"] or 0) for w in after) if after else None
        out.write({"type": "workers_after", "file": name, "utc": utc_now(), "workers": after,
                   "max_vmhwm_kb": peak})
        print(f"[{name}] max worker VmHWM {peak} kB", file=sys.stderr)
    out.close()
    return 0


def request_ids(paths: list[Path]) -> list[str]:
    """The request IDs of every 201 the API answered in the client result files (validated before any SQL)."""
    ids = []
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("type") == "request" and r.get("status") == 201 and r.get("source") == "api":
                rid = r.get("request_id") or ""
                if not REQUEST_ID.fullmatch(rid):
                    raise SystemExit(f"{path}: malformed request_id {rid!r}")
                ids.append(rid)
    return sorted(set(ids))


def psql(db: str, sql: str) -> str:
    """psql as the postgres user over the db container's local socket (no password leaves the container)."""
    return docker("exec", "-u", "postgres", db, "psql", "-d", "vsd", "-v", "ON_ERROR_STOP=1", "-At", "-F", "|",
                  "-c", sql, timeout=120)


def cmd_export_purge(args) -> int:
    """After the backup: export processing_ms of the load test's analyses (it is stored but not returned,
    api_design §5), then delete exactly those rows after a typed confirmation (brief "Database after each part")."""
    ids = request_ids(args.files)
    if not ids:
        raise SystemExit("no 201 request IDs in the given files")
    db = containers(args.project).get("db")
    if not db:
        raise SystemExit("no running db container")
    in_list = ",".join(f"'{rid}'" for rid in ids)  # each ID matched req_[0-9a-f]{32} above
    rows = psql(db, f"SELECT request_id, processing_ms FROM analysis_record WHERE request_id IN ({in_list}) "
                    "ORDER BY request_id")
    out = Output(args.out, "processing_ms", {"project": args.project, "source_files": [p.name for p in args.files],
                                             "request_ids": len(ids)})
    found = 0
    for line in rows.splitlines():
        rid, ms = line.split("|")
        out.write({"type": "processing_ms", "request_id": rid, "processing_ms": int(ms)})
        found += 1
    out.write({"type": "export_count", "found": found, "expected": len(ids)})
    print(f"exported processing_ms for {found} of {len(ids)} analyses")
    if args.export_only:
        out.close()
        return 0
    answer = input(f"Backup done? To delete these {found} load-test analyses, type DELETE {found}: ")
    if answer.strip() != f"DELETE {found}":
        out.write({"type": "purge", "deleted": 0, "reason": "not confirmed"})
        out.close()
        print("nothing deleted")
        return 1
    deleted = psql(db, f"WITH d AS (DELETE FROM analysis_record WHERE request_id IN ({in_list}) RETURNING 1) "
                       "SELECT count(*) FROM d").strip()
    left = psql(db, f"SELECT count(*) FROM analysis_record WHERE request_id IN ({in_list})").strip()
    out.write({"type": "purge", "deleted": int(deleted), "left": int(left), "utc": utc_now()})
    out.close()
    print(f"deleted {deleted}; left {left}")
    return 0 if left == "0" else 1


LIVE_COLUMNS = ("session_id", "started_at", "ended_at", "end_reason", "sample_rate", "windows_total",
                "windows_kept", "latency_p50_ms", "latency_p95_ms", "latency_max_ms", "is_mock",
                "bundle_manifest_sha256")
LIVE_INTS = {"sample_rate", "windows_total", "windows_kept", "latency_p50_ms", "latency_p95_ms", "latency_max_ms"}


def live_session_ids(paths: list[Path]) -> list[str]:
    """The live_ session IDs of every session that reached ready in the client result files (validated before
    any SQL, like request_ids)."""
    ids = []
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("type") == "session" and r.get("session_id") is not None:
                sid = r["session_id"]
                if not isinstance(sid, str) or not LIVE_SESSION_ID.fullmatch(sid):
                    raise SystemExit(f"{path}: malformed session_id {sid!r}")
                ids.append(sid)
    return sorted(set(ids))


def cmd_export_live(args) -> int:
    """Part 2: export the server's own record of each load-test live session (schema 0003: end reason, window
    counts, latency p50/p95/max in ms), to compare with the client's window latencies (brief "Part 2"). Export
    only: rows are kept, nothing is deleted (run sheet G7)."""
    ids = live_session_ids(args.files)
    if not ids:
        raise SystemExit("no live session IDs in the given files")
    db = containers(args.project).get("db")
    if not db:
        raise SystemExit("no running db container")
    in_list = ",".join(f"'{sid}'" for sid in ids)  # each ID matched live_[0-9a-f]{32} above
    rows = psql(db, f"SELECT {', '.join(LIVE_COLUMNS)} FROM live_session WHERE session_id IN ({in_list}) "
                    "ORDER BY session_id")
    out = Output(args.out, "live_session", {"project": args.project, "source_files": [p.name for p in args.files],
                                            "session_ids": len(ids)})
    found = 0
    for line in rows.splitlines():
        values = line.split("|")
        record = {"type": "live_session"}
        for column, value in zip(LIVE_COLUMNS, values, strict=True):
            if value == "":
                record[column] = None  # psql -At prints NULL as an empty field
            elif column in LIVE_INTS:
                record[column] = int(value)
            elif column == "is_mock":
                record[column] = value == "t"
            else:
                record[column] = value
        out.write(record)
        found += 1
    out.write({"type": "export_count", "found": found, "expected": len(ids)})
    out.close()
    print(f"exported {found} of {len(ids)} live sessions")
    return 0 if found == len(ids) else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python3 tools/loadtest/host.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p):
        p.add_argument("--project", default="vsd", help="Compose project name (default %(default)s)")
        return p

    p = common(sub.add_parser("config"))
    p.add_argument("--host-label", required=True)
    p.add_argument("--out", required=True, type=Path, help="the JSON file to write")
    p = common(sub.add_parser("sample"))
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--label", default="", help="which client run this goes with, e.g. 'U2'")
    p.add_argument("--tmpfs", action="store_true", help="also df the two tmpfs every 0.3 s (U6)")
    p.add_argument("--stop-gib", type=float, default=STOP_GIB)
    p = common(sub.add_parser("u5"))
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--restarts", type=int, default=5)
    p.add_argument("--pause-seconds", type=float, default=10.0)
    p = common(sub.add_parser("u7"))
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--files", nargs="+", default=["max_wav", "bound_mono_wav", "bound_flac", "max_flac"])
    p = common(sub.add_parser("export-purge"))
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--export-only", action="store_true")
    p.add_argument("files", nargs="+", type=Path, help="the client's result files of this part")
    p = common(sub.add_parser("export-live"))
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("files", nargs="+", type=Path, help="the client's V1-V6 result files")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return {"config": cmd_config, "sample": cmd_sample, "u5": cmd_u5, "u7": cmd_u7,
            "export-purge": cmd_export_purge, "export-live": cmd_export_live}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
