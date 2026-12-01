"""Load client CLI (brief "What the tools/loadtest PR must contain", 1). Run from the repo root:

    python -m tools.loadtest preflight --base-url https://<host>.ts.net --username loadtest \\
        --host-config <host_config.json> --out <folder outside the repo> --operator <name> --client-label <label> \\
        --network <label>

The password is read at a hidden prompt, never from an argument, a file or the environment. See README.md.
"""
from __future__ import annotations

import argparse
import getpass
import json
import sys
from pathlib import Path

from tools.loadtest import audio, runs
from tools.loadtest.results import check_out_dir, read_records


def _common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--base-url", required=True, help="https://<host> of the stack (no path)")
    p.add_argument("--username", required=True, help="the dedicated load-test account")
    p.add_argument("--host-config", required=True, type=Path, help="JSON written on the host by `host.py config`")
    p.add_argument("--out", required=True, type=Path, help="results folder, outside the repository")
    p.add_argument("--operator", required=True, help="who runs the client (header)")
    p.add_argument("--client-label", required=True, help="the client machine, e.g. 'Iheb laptop' (header)")
    p.add_argument("--network", required=True, help="the client's network, e.g. 'home fibre, wifi' (header)")
    p.add_argument("--seed", type=int, default=audio.DEFAULT_SEED, help="audio seed (default %(default)s)")
    p.add_argument("--allow-mock", action="store_true",
                   help="development only: run against a mock or unknown bundle (recorded in the header)")
    p.add_argument("--allow-dirty", action="store_true",
                   help="development only: run with local changes in tools/loadtest (recorded in the header)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m tools.loadtest", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("preflight", help="checks, one short upload, one maximum WAV (upload speed)")
    _common(p)

    p = sub.add_parser("u1", help="U1 single-upload latency")
    _common(p)
    p.add_argument("--repeats", type=int, default=20)

    p = sub.add_parser("u2", help="U2 concurrency ramp (run host.py sample --tmpfs alongside for U6)")
    _common(p)
    p.add_argument("--levels", type=int, nargs="+", default=[1, 2, 3, 4])
    p.add_argument("--level-seconds", type=float, default=300.0, help="at least 300 (brief U2)")
    p.add_argument("--pause-seconds", type=float, default=30.0)
    p.add_argument("--no-honor-retry-after", dest="honor_retry_after", action="store_false",
                   help="retry at once after a 503 instead of waiting Retry-After")

    p = sub.add_parser("u3", help="U3 full pool: K + 1 concurrent maximum uploads")
    _common(p)
    p.add_argument("--rounds", type=int, default=3)
    p.add_argument("--pause-seconds", type=float, default=30.0)

    p = sub.add_parser("u7", help="U7 client side, with host.py u7 on the host")
    _common(p)
    p.add_argument("--files", nargs="+", default=["max_wav", "bound_mono_wav", "bound_flac", "max_flac"],
                   choices=sorted(audio.SPECS))

    p = sub.add_parser("summarize", help="summary and U4 from result files (no network)")
    p.add_argument("files", nargs="+", type=Path)
    p.add_argument("--k", type=int, help="K for U4 (default: from the files' host config)")

    p = sub.add_parser("audio", help="write the upload files and their SHA-256 (no network)")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--seed", type=int, default=audio.DEFAULT_SEED)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "summarize":
        records, k = [], args.k
        for path in args.files:
            rs = read_records(path)
            k = k if k is not None else rs[0]["host_config"]["config"]["analysis_workers"]
            records += rs
        print(json.dumps(runs.summarize(records, k), indent=2, sort_keys=True))
        return 0
    if args.command == "audio":
        out = check_out_dir(args.out)
        for name, spec in audio.SPECS.items():
            f = audio.make(spec, args.seed)
            (out / f"{name}.{spec.extension}").write_bytes(f.data)
            print(f"{f.sha256}  {name}.{spec.extension}")
        return 0
    if args.command == "u2" and args.level_seconds < 300:
        print("warning: the brief asks for at least 300 s per level", file=sys.stderr)
    args.password = getpass.getpass(f"password for {args.username}: ")
    return {"preflight": runs.preflight, "u1": runs.u1, "u2": runs.u2, "u3": runs.u3, "u7": runs.u7}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
