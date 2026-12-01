"""P4 load test, part 1 (uploads): Iheb's brief of 30 Nov 2026, D53 (3), D69 (5), D70 (3).

Two programs, because load and memory are measured on different machines:

- the load client, ``python -m tools.loadtest`` (run on the client machine, against the public HTTPS hostname);
- the host script, ``python3 tools/loadtest/host.py`` (run on the production host; standard library only).

Measurements only: no value is decided here (D69 (5)); one decision after part 2 records them (D53 (3)).
"""
