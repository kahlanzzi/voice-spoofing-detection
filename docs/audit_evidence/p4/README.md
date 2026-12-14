# P4 load-test evidence

Result files of the P4 load test on the production host (D53 (3), D71), committed unchanged with the P4
decision D75. Method, rules and results: `docs/report/p4.md` (P4.2–P4.9). Runs: project log Entries 334
(part 1) and 335 (part 2).

| Folder | Content | Check |
|---|---|---|
| `part1_2026-12-13/client/` | 5 client result files (preflight, U1, U2, U3, U7) and the U4 summary, `v0.2.0` | `sha256sum -c SHA256SUMS.txt` |
| `part1_2026-12-13/host/` | U5, host samples (incl. two stopped before any client run), U7, two `processing_ms` exports, `host_config.json` | same |
| `part2_2026-12-14/client/` | 9 client result files (preflight, U7, an aborted U7 start, V1–V6, V2) and the summary, `v0.3.0` | same |
| `part2_2026-12-14/host/` | host configs A, B, A restored; `api.yaml.setupA` (no secret); host samples; U7; `export-live`; the `processing_ms` export (40 of 40) and the superseded 38-of-38 export it replaced (it left out the preflight's two uploads), kept as the first line of `SHA256SUMS.txt` explains | same |

The files hold no password, cookie, client address or audio (P4.5). Run each check inside its folder.
