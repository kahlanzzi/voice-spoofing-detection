# 0020. Hosting: the production host on Khalil's PC, behind Tailscale Funnel

- **Status:** Approved 2026-12-08 (D71; all four; approval recorded after merge in Entry 309)
- **Date:** 2026-11-27; revised 2026-11-30 (team decisions of 30 Nov)
- **Register:** D71 (amends D53 (6), D54 (5) as kept by D70 (2), and D70 (5) ("one free VM"); D54 (9) is not
  amended, D70 (5) replaced it)
- **Author:** Iheb Zemzemi
- **Deciders:** Donia Mabrouk (owner of D70), Malak Ben Salem, Khalil Dridi (approvers); Iheb Zemzemi (author)
- **AI assistance:** Claude Code (Claude Opus 5.5) drafted this ADR from the repository state at `9da576e`, the
  unpushed two-environment draft `869719f`, and the public pages listed under Links; Iheb reviews it.

Markers: **TBD-CHECKS** = a fact still to be filled, from the checks run before approvals are asked for (the
Funnel test (planned Fri 27 Nov, run Mon 30 Nov 2026), mock stack, one Compose project) or from the outputs of
Khalil's production-host setup (D63, Wed 2 Dec 2026). **OPEN (team)** = a choice for the approvers.
Labels: [verified] read in this repository at `9da576e`; [doc] repository or public documentation, with the date
read; [stated] said by a team member, with the date; [hypothesis] not tested; [proposed] not yet decided or set.

## Context

- D54 (9) put staging and production on one free VM. D70 (5) replaced it: "one free VM with one Compose project;
  the provider is recorded in Iheb's hosting amendment" (`docs/decisions/README.md:76`) [verified]. The Execution
  Plan v3.0 marks P3 LATE; the production host (Mon 30 Nov – Tue 1 Dec), P4 and production wait for this
  amendment (`Execution_Plan_v3.0.md:24`, P3 card) [doc].
- No free VM is available: Azure for Students refused Donia's university email directly on 26 Nov
  [stated by Donia, 26 Nov] and through the GitHub Student Developer Pack on 29 Nov [stated by Iheb, 30 Nov]; the
  other providers are under Options considered. On 30 Nov 2026 the team chose Khalil's PC, used in fixed windows
  only (team decision, 30 Nov).
- D47's cookie is `Secure`, so production needs HTTPS; it is `Path=/api` with no `Domain`
  (`docs/api_design.md:409`) [verified].
- `docker-compose.yml` publishes `8001:80` (l.122), builds the `api` and `web` images (l.90, l.118), and the
  API reads `allowed_origins` (`configs/api.yaml:43`, dev value) from a config file copied into the image
  (`deploy/api.Dockerfile:41`) [verified]. None of these fits a deployed environment; see Consequences.
- Intake decodes the whole upload with soundfile in blocks of 65,536 frames (`api/intake.py:120-130`), so its
  memory is bounded; it then returns `422 recording_too_long` when frames / rate > `max_duration_s`
  (l.172-173) [verified]. A worker has no bound on the decoded size: a maximum-size FLAC (8 channels, 192 kHz,
  60 s) raised a worker's VmHWM to about 800 MB (Entry 217) [doc].

## Decision

Short form in the register row; details here, with the same numbers.

1. **Host: Khalil's PC, in fixed windows only (amends D70 (5), "one free VM with one Compose project").** A
   personal machine is not "one free VM", so D70 (5) is amended; the one Compose project stays (point 2).
   Khalil's PC [stated by Khalil, on the date in each row]:

   | Fact | Value | Reported |
   |---|---|---|
   | OS | Windows 11 Pro 23H2, build 22631, 64-bit | 26 Nov; 28–29 Nov |
   | CPU | Intel Core i5-1235U, 10 cores / 12 threads | 26 Nov; 28–29 Nov |
   | RAM | 8 GB, about 7.65 GiB usable | 26 Nov; 28–29 Nov |
   | Free disk | C: 217.5 GiB free of 476.05 GiB | 26 Nov; 28–29 Nov |
   | Sleep | AC sleep never (`0x00000000`) | 28–29 Nov |
   | Hibernation | off | 28–29 Nov |
   | BitLocker | fully decrypted, off; the team goes without it (accepted risk, point 6) | 28–29 Nov |
   | Docker / Compose | Docker Server 29.9.3, Compose v5.7.1; `hello-world` passed | 30 Nov 12:04 |
   | Docker Desktop | starts on sign-in | 30 Nov 12:04 |
   | Docker memory limit | 4,107,776,000 B (about 3.83 GiB) | 30 Nov 12:04 |
   | WSL2 | 3.8 GiB RAM, 0 B swap (`.wslconfig` `memory=4GB`, `swap=0`) | 30 Nov 12:04 |
   | Repository | cloned at `~/vsd-test` | 30 Nov 12:04 |
   | Availability | fixed windows (point 5); Khalil's confirmation: TBD-CHECKS | |

   Without `.wslconfig`, WSL2 takes by default 50 % of Windows memory and a swap file of 25 % of memory,
   rounded up to the nearest GB, at `%Temp%\swap.vhdx`; changes may need `wsl --shutdown`
   [doc, learn.microsoft.com wsl-config, read 2026-11-26].
   Reason: no free VM is available (Options considered), and the production host, P4 and production wait for a
   host.

2. **One Compose project (production):** its own volumes, its own `.env` with three secrets (sign-in HMAC key
   `VSD_SIGNIN_HMAC_KEY`, `VSD_DB_PASSWORD`, `VSD_DB_APP_PASSWORD`; 64 hex each), `allowed_origins` exactly its
   `https://….ts.net` origin, and no published host port (D70 (1)). The secrets live in the host's `.env`, not
   as GitHub Environment secrets: this amends D54 (5) as kept by D70 (2). The Tailscale credential is separate
   and not hex. Reason: D47's exact-`Origin` check; secrets the containers read at start stay on the host that
   runs them.

3. **Ingress:** one Tailscale sidecar, one `*.ts.net` hostname on 443 through Funnel, with persistent state;
   no inbound port. Tailscale terminates
   TLS on the node, not at its relay, and Funnel bandwidth has limits that are not published
   [doc, Tailscale pages, read 2026-11-25]. Tailnet: Iheb's (`tailb4958c.ts.net`), MagicDNS and HTTPS
   certificates on; policy: `tagOwners` `tag:vsd` → `autogroup:admin`, `nodeAttrs` `funnel` for `tag:vsd` only;
   the default `grants` rule (allow all) and `ssh` rule (own devices, check mode) unchanged [stated by Iheb,
   admin console, 2026-11-27 14:39 and 14:42]. Reason: HTTPS with a free certificate (D54 (6), kept by D70 (2))
   without an inbound port. The test planned for Fri 27 Nov 18:00 (mock stack, one project, test hostname
   `vsd-test.tailb4958c.ts.net`) was rescheduled and run on Mon 30 Nov 2026, 13:00–15:41 Tunis; results under
   "Funnel test (30 Nov 2026)".

4. **Deploy:** D70 (2) as written: images of a `main` commit that passed the required checks (`checks`, `web`,
   `e2e`) and ran on the dev `vsd-real` stack from GHCR by that SHA, with the real model and demo audio, before
   the tag; production only from a release tag `vX.Y.Z` through GitHub Environment `production` with a required
   reviewer and self-review disabled. The deploy option is **option 1** (decided by Iheb, 27 Nov): a
   GitHub-hosted job in Environment `production` joins the tailnet as an ephemeral node tagged `tag:vsd-ci`,
   connects over SSH on port 22 only to the host, which joins the tailnet as `tag:vsd-host`, and runs one
   forced-command key that can only deploy a given SHA (one user, OpenSSH). Access to the PC: the Tailscale
   container sidecar plus key-only OpenSSH inside the WSL2 Ubuntu distribution; no Tailscale on Windows, no
   password SSH [stated by Khalil, agreed 30 Nov]. The smoke-test password and the deploy key are secrets of the
   Environment `production`.
   - Two Tailscale nodes [proposed]: maintenance and CI SSH go through a separate Tailscale node tagged
     `tag:vsd-host`, which has no `funnel` node attribute; the Funnel sidecar (`tag:vsd`) serves only HTTPS to
     `web`. Reason: the Funnel node is reachable from the internet, so SSH stays on a node a serve-config mistake
     cannot expose. How the `tag:vsd-host` node reaches OpenSSH inside WSL2 Ubuntu: TBD-CHECKS (verified at the
     D63 setup, Wed 2 Dec).
   - Tailnet policy for production (set by Iheb in the admin console before production acceptance, recorded in
     the host-setup entry) [proposed]: `tagOwners` for `tag:vsd`, `tag:vsd-host` and `tag:vsd-ci`, each with
     owner `autogroup:admin`, because Tailscale rejects a policy whose grants use a tag not defined in
     `tagOwners`; a grant from `tag:vsd-ci` to `tag:vsd-host` on `tcp:22` only (the forced-command key); a
     maintenance grant from `autogroup:admin` to `tag:vsd-host` on `tcp:22`; no grant to `tag:vsd` (the sidecar
     is reached only through Funnel); the default allow-all grant removed.
   - Reason for option 1: it keeps D70 (2)'s "production only from a release tag `vX.Y.Z` through GitHub
     Environment `production` with a required reviewer and self-review disabled" (`docs/decisions/README.md:76`)
     [verified] (option 2: GitHub's public-repository warning; option 3: manual gate, blocked on Windows).
   Smoke test (D54 (7)): one dedicated account; sign-in, `GET /api/status`, `GET /api/limits`; no upload,
   because an upload adds a row to History and the figures. On failure, the previous SHA is redeployed
   (D70 (2)). Reason: the reviewed promotion stays, without a public address.
   - Production host setup (D63, Wed 2 Dec) [proposed unless marked tested]:
     1. Start from fresh volumes: `docker compose -p vsd-test down -v` removes the test data, including the
        `analyst01` test account; then new `.env` secrets.
     2. Serve config in a Docker named volume, not under the WSL2 home (tested 30 Nov).
     3. First sidecar start with a single-use, non-ephemeral, pre-approved, tagged auth key sent by private
        message only; then recreate the sidecar without `TS_AUTHKEY`, so it starts from saved state and the key
        is not kept in its settings (tested 30 Nov).
     4. After any reboot, Khalil signs in to Windows; no Ubuntu or terminal needed (tested 30 Nov).

5. **Uptime and availability:** `restart: unless-stopped` on `db`, `api` and `web` (`docker-compose.yml:74`,
   `:113`, `:130`) [verified]. A container stopped by hand stays stopped; after a reboot Docker must itself start,
   and Compose's `depends_on` order is not applied, so containers may retry until their dependency is up
   [hypothesis].
   - PC: plugged in. After a reboot the site is down until Khalil signs in to Windows (Docker Desktop starts at
     sign-in); with the serve config in a named volume it then comes back with no further action (Funnel test,
     reboot re-test) [stated by Khalil and Iheb, 30 Nov].
   - Khalil cannot guarantee 24/7. Agreed windows, 09:00–13:00 Tunis time (UTC+1), Khalil ready by 08:45, one
     day's notice if he cannot make one (team decision, 30 Nov):
     - Wed 2 Dec: production host setup (D63);
     - Thu 3 Dec: L1 deploy;
     - Mon 7 – Tue 8 Dec: P4 part 1;
     - Fri 11 – Sun 13 Dec: usability test.
   - Production must be available until Wed 23 Dec 2026. Khalil's confirmation: TBD-CHECKS. Open question: the
     professor's grading time (Iheb to ask). Production runs only in the agreed windows, up to and including
     Wed 23 Dec; access for grading outside a window is an open question (Iheb asks the professor).
   While the host is down, production is down: there is no failover. Iheb announces outages and returns in the
   team channel (proposed). Reason: one host, so the plan must say who acts.

6. **Data on the host:**

   | Data | Where |
   |---|---|
   | Accounts, session hashes, lockout counts, analyses, notes | `vsd-pg` volume |
   | Old SQLite store (empty in a new project) | `vsd-var` volume, read-only |
   | Uploads | tmpfs only: `api` `/tmp` **and** `web` `/var/cache/nginx` (nginx buffers the body) |
   | Secrets | the project's `.env` |
   | Sidecar node key, container logs, bundle copy | host disk |

   - "Uploads only in tmpfs" holds only with swap off and hibernation off or encrypted: WSL2 0 B swap and
     hibernation off (point 1); BitLocker off (decided by the team, accepted risk, below).
   - Accounts: D68 is designed, not shipped (D69 (2)), so production holds usernames only (D47). If D68 is
     implemented later, its production emails (D68 (6)) fall under this section.
   - Until Wed 23 Dec 2026, production holds only synthetic or provided demo audio and test accounts (D70 (4)).
   - BitLocker: off; the team decided to go without it (accepted risk) (team decision, 30 Nov).
   - Access (who can read the host's disk and volumes; Khalil has physical and administrator access): accepted
     risk (team decision, 30 Nov). If the PC is lost or stolen, Iheb rotates the three .env secrets and revokes
     the Tailscale node and its keys.
   - Backups: `pg_dump`, encrypted, to the team shared Drive, at the end of each window and before each deploy
     (team decision, 30 Nov); a tested restore before production acceptance (proposed).
     **Departure (recorded 2026-12-15, Entry 343):** the encrypted dumps are kept in Iheb's own Google
     Drive (`vsd-backups`), shared with the uploader (Khalil uploads each dump there), not in the team shared Drive. Reason: Iheb wanted to control who can access the encrypted dumps. The
     30 Nov decision is not changed; this records what was done.
   - Deletion: after grades are published, data and volumes on the PC are deleted; Iheb checks the deletion
     (team decision, 30 Nov). Method: remove the project, its named volumes, `.env`, dumps, the bundle copy, the
     sidecar node and the tailnet credentials.
   Reason: the host keeps accounts and analyses, so what is kept, who can read it and when it goes must be
   written.

7. **Client address:** nginx uses the client address only as the sign-in rate-limit key: `$binary_remote_addr`,
   the address of the TCP peer of the connection to nginx, 10 per minute, burst 5 (`deploy/nginx.conf:29`, `:32`,
   `:69`, read at `6d43b50`) [verified]. The config has no `set_real_ip_from` or `real_ip_header`, so nginx never
   takes the address from a header, and it clears `X-Forwarded-For`, `X-Real-IP` and `Forwarded` before the API
   (`deploy/nginx.conf:53-55`, read at `6d43b50`); the API runs with `--no-proxy-headers`
   (`deploy/api.Dockerfile:52`, read at `6d43b50`), never stores the client IP (`api/repository.py:11`, read at
   `6d43b50`), and no code in `api/` reads `request.client` [verified]. Behind Funnel every request reaches nginx
   from the `ts-vsd-test` sidecar, so all Funnel visitors share one bucket, and failed sign-ins from one visitor
   can block sign-in for all. The 30 Nov results (Funnel test) fit this: spoofed `X-Forwarded-For` did not escape
   the limit, and the phone signing in right after the laptop got 429 shows only one refill (one request per
   6 s), not a per-visitor limit.
   - Fix (built, Entry 331): nginx takes the client address from `X-Forwarded-For` only on connections from
     the sidecar's fixed address (`set_real_ip_from`, one address on a fixed Compose subnet in
     `docker-compose.prod.yml`; `real_ip_recursive off`); `X-Real-IP` is never used. Check C1 (12 Dec, a
     throwaway Funnel node with the same Tailscale image): Funnel sets `X-Forwarded-For` to the visitor's real
     address and replaces a forged value or chain; `X-Real-IP` passes through unchanged; `Forwarded` is not
     received [verified by Iheb]. A global backstop zone (30 per minute, burst 10) bounds sign-in whatever the
     address (point 12). The 429 text no longer says "from this address".
   - The sidecar's last 30 log lines held no public visitor IPs (Funnel test); what its client sends to
     Tailscale (connection logs by default, with an opt-out [doc, read 2026-11-25]) was not checked: TBD-CHECKS.
   Reason: D47 relies on the per-IP limit.

8. **Decoded-size bound (amends D53 (6), "Upload limits unchanged (FR-03, NFR-08)").** "Q1" is the project-log
   open item "Decide a decoded-size bound (Q1) …" from Entry 217 (`docs/project_log.md:9427` at `9da576e`) and
   the bound named in the Execution Plan v3.0 P4 card (`Execution_Plan_v3.0.md:362`); it is not in D53.
   - **Bound:** channels × frames ≤ 10,485,760; `422 recording_too_large`; published by `GET /api/limits`. Its
     own key `max_decoded_samples: 10485760` with the comment "= max_size_bytes / 2 at 20 MB; set by the Q1
     decision (P4)"; not derived, because P4 records a sample count and a derived bound would change silently
     with open decision 2.
   - **Order and error codes:** the fix PR decodes to the end as today, checks the duration first
     (`422 recording_too_long`, unchanged), then the bound (`422 recording_too_large`). Error codes stay stable:
     every file refused today keeps its code; only files accepted today and over the bound get
     `recording_too_large`. No early stop: `decoded_length` already decodes in 65,536-frame blocks
     (`api/intake.py:120-130`), so intake's memory is bounded today; the ~800 MB peak is in the worker, which
     never receives a file over the bound. An early stop would give `recording_too_large` to a file that is
     both too long and over the bound, which today gets `recording_too_long`.
   - **What it refuses:** no PCM WAV of 16 bits or more accepted today is refused. FLAC and 8-bit, µ-law, A-law
     or ADPCM WAV above the bound are (for example 60 s of 96 kHz stereo FLAC, 11,520,000). MP3 cannot reach
     it: at most 48 kHz × 2 channels × 60 s = 5,760,000.
   - **Worker peak:** VmHWM 455,856 kB (Entry 217), measured near the bound for 2 channels (max WAV,
     10,440,000 values, 99.6 % of it); mono and FLAC at the bound are measured in the fix PR.
   - **Gate:** before the usability test (D55 (4), from Fri 11 Dec), in a separate fix PR (code, docs, web);
     the P4 decision confirms or changes the value. This changes Entry 217's gate "before staging is reachable
     by others" openly. Reason for the gate: an upload without a session is refused before parsing
     (`docs/api_design.md:153`, §4.3, "Processing order"), so decoding is reachable by signed-in users only.
   Reason: the maximum FLAC of today's limits holds 8 × 192,000 × 60 = 92,160,000 samples, 8.8× the bound, so
   it is the worst case; with the bound it gets `422 recording_too_large`, and a worker's peak should fall to
   about 456 MB.

9. **Memory sizing.** Measured by Iheb on 26 Nov, 15:51: cgroup v2 `memory.peak` per container, read with
   `docker exec` before and after each pair of concurrent uploads; Kali, native Docker, `vsd-real`, image
   `sha256:5114ba8a94af…dc718`, K = 2, code at `78fd23e` (branch head `869719f`, docs-only). All four uploads
   returned 201. Values in MiB:

   | Container | Before | After 2 × max WAV | After 2 × max FLAC |
   |---|---|---|---|
   | api | 775.1 | 1,000.5 | 1,560.4 |
   | web | 18.8 | 64.4 | 64.4 |
   | db | 59.3 | 59.3 | 59.3 |
   | Sum | 853.2 | 1,124.2 | 1,684.1 (1.64 GiB) |

   The sum is an upper bound: the peaks may not coincide. Conclusion: 4 GiB holds K = 2 (whole stack peak
   1.64 GiB with two maximum FLAC uploads, under the 2.5 GiB rule) [stated by Iheb, 26 Nov]; K > 2 on this host
   needs the Q1 bound or more memory. On the PC, Docker's memory limit is about 3.83 GiB and WSL2 has 3.8 GiB
   (point 1). The production host is re-measured at host setup (Wed 2 Dec, D63) with the real bundle and the
   same script (kept outside the repository); the test of Fri 27 Nov runs the mock stack only. Live sessions are
   measured in P4 part 2.

10. **CPU.** The containers are the same Linux images, but they run inside WSL2 on a shared 8 GB Windows
    laptop, not on a dedicated Linux host as in CI, so P4 measures that machine.

11. **Bundle:** one copy of `bundle-v1`, copied from the team's shared Drive folder (owner Donia) outside the
    repository by the host's operator (proposed: Khalil), and verified with
    `python -m src.bundle.f4 verify --bundle <copy> --record docs/audit_evidence/stage12_bundle/f4_record.json`
    (`src/bundle/f4.py:488`, `docs/setup.md:160`) [verified]. The command imports torch
    (`src/bundle/f4.py:453` → `src/bundle/model_loader.py` → `src/models/cnn_checkpoint.py:30`) [verified], so
    it runs inside the api image (torch CPU, `deploy/api.Dockerfile:26`), with the bundle and the record mounted
    read-only: the record is not in the image. The bundle is mounted read-only; every worker checks the pinned
    manifest hash at start (P1, Entry 217). F5 needs its own PR: P1 serves only the `cnn` architecture
    (`api/bundle_analyzer.py:22`) [verified]. Reason: only the frozen bundle (D60) is served.

12. **nginx buffering and shared limits (separate risk):** nginx buffers a body before the API can refuse it,
    so a visitor without an account can fill the web tmpfs (96m); behind the sidecar, per-IP limits may
    collapse to one address (point 7). Accepted until production acceptance, while production is used only by
    the team and the usability test, with demo data (D70 (3), (4)). Fixed before production acceptance by a
    limit that does not depend on the client address; the shared sign-in bucket is part of the same fix. Such
    a limit bounds memory; one visitor can still use it up. Reason: both are reachable without an account once
    Funnel is on.
    - Fix (built, Entry 331): at most 4 `POST /api/analyses` at once for everyone together (`limit_conn`, a
      constant key), so nginx buffers at most 4 x 22 MB = 88 MB in the 96 MB tmpfs (a test checks slots x body
      <= tmpfs); the 5th gets nginx's own `503 analysis_unavailable` with `Retry-After` before its body is read.
      Sign-in: point 7's fix. One visitor can still occupy the 4 slots, as accepted above.

## Funnel test (30 Nov 2026)

Run on Mon 30 Nov 2026, 13:00–15:41 Tunis, on the mock stack only: one Compose project `vsd-test`, one sidecar
`ts-vsd-test`, proxy to `http://web:80`.

| Check | Result | Evidence |
|---|---|---|
| Code | `main` `6d43b50` on Iheb's laptop and in Khalil's `~/vsd-test` | [stated by Iheb and Khalil, 30 Nov] |
| Certificate | phone on mobile data (iPhone Safari, 4G): padlock, no warning; read from Iheb's laptop through Funnel: issuer Let's Encrypt, CN=YE2; subject CN=`vsd-test.tailb4958c.ts.net`; valid until 28 Feb 2027 | [stated by Iheb, 30 Nov] |
| Sign-in on the phone | works; the first `analyst01` password had been mistyped at creation, Khalil reset it | [stated by Iheb, 30 Nov] |
| Origin check behind Funnel (laptop, curl) | our Origin → `401 invalid_credentials`; `https://evil.example` → `403 origin_not_allowed`; `/api/health` → `200` | [stated by Iheb, 30 Nov] |
| Uploads on the phone | `short_3s.wav` → "Mock result" in under 3 s; `near_20mb.wav` (20,880,044 B) → "Mock result" in about 30 s, no timeout | [stated by Iheb, 30 Nov] |
| Rate limit (point 7) | laptop (MUST-STAFF Wi-Fi), 20 failed sign-ins → 14 × 401, 6 × 429; right after, the phone (different public IP) signed in, which shows only one refill (one request per 6 s), not a per-visitor limit; second run with a different fake `X-Forwarded-For` on each request → 17 × 401, 3 × 429, so simple header spoofing does not escape the limit; loop durations not measured | [stated by Iheb, 30 Nov] |
| Sidecar logs | last 30 lines: no public visitor IPs, only `fd7a:` tailnet addresses | [stated by Khalil, 30 Nov] |
| Reboot, first attempt | down at the Windows sign-in screen (curl 000 at 15:02; phone page hangs), as expected; after sign-in all four containers came back by themselves (`restart: unless-stopped`), but the hostname stayed down (000 at 15:06, 15:09, 15:12): `tailscale serve status` → "No serve config", because `/config/` (bind-mounted from `~/ts-test` in the WSL2 Ubuntu home) was empty while Ubuntu was not running; opening Ubuntu plus `docker restart` brought Funnel back (200 at 15:21). **Fail** as first configured | [stated by Khalil and Iheb, 30 Nov] |
| Reboot, re-test | `serve.json` moved into a Docker named volume; sidecar recreated on it with no `TS_AUTHKEY`, starting from its saved state; after a Windows restart and sign-in, with nobody opening Ubuntu or a terminal: 200 at 15:32 and the sign-in page on the phone. **Pass** | [stated by Khalil and Iheb, 30 Nov] |
| Security note | the first auth key was posted in a chat by mistake; it was revoked and replaced; the second key was revoked and the `vsd-test` node removed at teardown, by 15:41 | [stated by Iheb, 30 Nov] |

Funnel served the mock stack over HTTPS with a publicly trusted certificate, and D47's exact-`Origin` check held
behind it. Simple `X-Forwarded-For` spoofing did not escape the sign-in limit. The 20 MB upload took about 30 s
on mobile data, under nginx's 60 s, but a weaker signal narrows that margin.

All four pass criteria are met with the named-volume setup.

## Consequences

- **Easier:** the production host needs no cloud account, no payment card, no router change and no inbound
  port.
- **Harder:** one personal laptop carries production and Khalil's own use, and P4 slows both; the host runs in
  fixed windows only, and while it is off, production is down (point 5); BitLocker is off (point 6).
- **Risk [hypothesis]:** Windows may page WSL2 VM memory to pagefile.sys; with BitLocker off (team decision,
  30 Nov), uploads held in tmpfs could then reach the unencrypted disk. Not tested.
- **Needed in later code PRs:**
  - the GHCR publish job (`.github/workflows/` holds only `ci.yml` at `9da576e`) [verified];
  - the dev `vsd-real` stack running images from GHCR by SHA (D70 (2));
  - the release workflow with GitHub Environment `production`;
  - a Compose override that removes the published port and uses the GHCR images;
  - a config mounted per environment (`allowed_origins` has no environment variable;
    `docker-compose.bundle.yml:7` already sets `VSD_API_CONFIG`);
  - the Tailscale sidecar;
  - the fix PR for the decoded-size bound (point 8);
  - the limit that does not depend on the client address (point 12);
  - the backup routine (point 6).
- **D53 figures** (K, L, `analysis_timeout_s`, `L_MAX`) are measured on the production host, never carried over
  from a development machine.
- **Documents that still say otherwise** and follow this decision until their next revision: Execution Plan
  v3.0 (status table l.24, P3 card, §14 items 4 and 6), SDD v2.0 §7.3 (l.375) and its open-items table (l.525),
  SRS v4.1 (l.530, hosting provider), `docs/architecture.md:124` (hosting vendor open), `docs/api_design.md`
  l.39 (TLS in nginx; here the sidecar).

## Options considered

**Hosting** (team decision, 30 Nov, unless marked).
- Azure: refused, 26 Nov (direct) and 29 Nov (via the GitHub Student Pack).
- AWS Academy: lab sessions last 4 hours, so no persistent host.
- Oracle Cloud free tier: needs a payment card, reclaims idle instances, and is Arm (parity risk with our x86
  images).
- Google Cloud trial: needs a payment card.
- Vercel: cannot run the stack [stated by Iheb, Entry 224].
- Dropping the host: rejected; it is D54 option (a), deploying from developer machines, still rejected by D70.
- Chosen: Khalil's PC (point 1).

**Deploy without an inbound port: option 1, decided by Iheb on 27 Nov (point 4).** All keep D70 (2) and
D54 (7).

| | 1. GitHub-hosted job, ephemeral tagged Tailscale node, SSH limited by policy | 2. Self-hosted runner on the host | 3. Manual pull-by-SHA script over Tailscale SSH |
|---|---|---|---|
| D70 (2) production gate | enforced by GitHub | enforced by GitHub | by procedure only |
| Main risk | a CI credential reaches the host | GitHub: "should almost never be used for public repositories" [doc, read 2026-11-25] | human error; near the option D54 rejected, deploying from developer machines |
| Tailnet policy | `tagOwners` for the CI and host tags; CI tag to the host on port 22 only; OIDC client (`auth_keys` write) and `id-token: write`; with Tailscale SSH also an `accept` rule for one user | none for deploys | an `ssh` rule in `check` mode for named members, one user, and port 22 |
| Blocked if (Windows + WSL2) | the SSH target is Windows OpenSSH or a WSL distro, not a Linux host [hypothesis] | none known; the runner drives Docker Desktop [hypothesis] | blocked: the Tailscale SSH server is not offered on Windows [hypothesis] |

All options need the `funnel` node attribute for the sidecar's tag; the CI tag must not reach the sidecar.
Decided: option 1 with OpenSSH over the tailnet, one user and one forced-command key that can only deploy a
given SHA; on the PC, key-only OpenSSH inside the WSL2 Ubuntu distribution (agreed by Khalil, 30 Nov), reached
through the `tag:vsd-host` node (point 4). Reason: it keeps D70 (2)'s "production only from a release tag
`vX.Y.Z` through GitHub Environment `production` with a required reviewer and self-review disabled" (point 4;
option 2: GitHub's public-repository warning; option 3: manual gate, blocked on Windows).

## Links

- [Decision register](README.md): D47, D48, D53, D54, D55, D60, D68, D69, D70.
- [ADR 0011](0011-analyst-sign-in-sessions.md), [ADR 0015](0015-inference-infrastructure-and-environments.md),
  [ADR 0019](0019-analyst-identity-and-roles.md).
- [API design](../api_design.md) §4.2, §4.3, §4.8, §6; [setup](../setup.md) "Real model stack (vsd-real)";
  `docker-compose.yml`, `docker-compose.bundle.yml`, `deploy/nginx.conf`, `api/intake.py`.
- Project log: Entry 217 (P1 measurements, Q1), Entry 223 (D70), Entry 224 (Vercel).
- Public pages [doc]:
  - read 2026-11-25: tailscale.com/kb/1223, 1276, 1193, 1011; docs.github.com "Secure use" for Actions;
  - read 2026-11-26: https://learn.microsoft.com/en-us/windows/wsl/wsl-config.
