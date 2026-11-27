# 0020. Hosting: the production host, with a switching rule, behind Tailscale Funnel

- **Status:** Proposed (three non-author approvals needed)
- **Date:** 2026-11-27
- **Register:** D71 (amends D53 (6), and D54 (5) as kept by D70 (2); completes D70 (5) on the student-credit VM,
  amends D70 (5) on Khalil's PC; D54 (9) is not amended, D70 (5) replaced it)
- **Author:** Iheb Zemzemi
- **Deciders:** Donia Mabrouk (owner of D70), Malak Ben Salem, Khalil Dridi (approvers); Iheb Zemzemi (author)
- **AI assistance:** Claude Code (Claude Opus 5.5) drafted this ADR from the repository state at `9da576e`, the
  unpushed two-environment draft `869719f`, and the public pages listed under Links; Iheb reviews it.

Markers: **TBD-CHECKS** = a fact filled from the test of Fri 27 Nov 2026, 18:00 (mock stack, one Compose project)
before approvals are asked for. **OPEN (team)** = a choice for the approvers. Labels: [verified] read in this
repository at `9da576e`; [doc] repository or public documentation, with the date read; [stated] said by a team
member, with the date; [hypothesis] not tested; [proposed] not yet decided or set.

## Context

- D54 (9) put staging and production on one free VM. D70 (5) replaced it: "one free VM with one Compose project;
  the provider is recorded in Iheb's hosting amendment" (`docs/decisions/README.md:76`) [verified]. The Execution
  Plan v3.0 marks P3 LATE; the production host (Mon 30 Nov – Tue 1 Dec), P4 and production wait for this
  amendment (`Execution_Plan_v3.0.md:24`, P3 card) [doc].
- No free VM is running on 27 Nov. Azure for Students refused Donia's university email directly on 26 Nov
  [stated by Donia, 26 Nov]. Donia's GitHub Student Developer Pack was approved on 26 Nov; its benefits arrive
  after 72 hours, about Sun 29 Nov [stated by Donia]. The Pack lists "Free access to 25+ Microsoft Azure cloud
  services plus $100 in Azure credit. For students aged 18+" [doc, education.github.com/pack, read 2026-11-27].
  Azure for Students may still refuse the same email domain through the Pack [hypothesis].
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

1. **Host, with a switching rule.**
   - **If** a VM on student credit is running by **Mon 30 Nov 2026 12:00 Africa/Tunis**, production runs on it:
     Azure for Students, size B2s or B2ls_v2 (2 vCPU, 4 GiB, x86), chosen by the regional price at creation,
     redeemed through the GitHub Student Developer Pack; "VM on student credit, no cost to the team". This
     completes D70 (5) (provider recorded). B2s price, as an estimate only: about $0.0416/hour in East US
     (third-party price list, checked by Donia on 26 Nov); the regional price is checked before the VM is
     created. Swap is checked at setup (point 6).
   - **Otherwise** production runs on **Khalil's PC**, and only in that case D70 (5) is amended: a personal
     machine is not "one free VM".
   - Which branch applied is recorded in the log entry of the host-setup PR, with the host facts; no new
     decision.
   - Khalil's PC [stated by Khalil, 26 Nov, unless marked]:

     | Fact | Value |
     |---|---|
     | OS | Windows 11 Pro 23H2, build 22631, 64-bit |
     | CPU | Intel Core i5-1235U, 10 cores / 12 threads |
     | RAM | 8 GB, about 7.65 GiB usable |
     | Free disk | C: 217.5 GiB free of 476.05 GiB |
     | Docker / Compose | not installed on 26 Nov; versions: TBD-CHECKS |
     | Sleep | 60 min on 26 Nov; target: never on AC; result: TBD-CHECKS |
     | Hibernation | target: off; result: TBD-CHECKS |
     | WSL2 `.wslconfig` | target: `memory=4GB`, `swap=0`; result: TBD-CHECKS |
     | Docker Desktop | target: starts at sign-in; result: TBD-CHECKS |
     | BitLocker | TBD-CHECKS |
     | On until 23 Dec | TBD-CHECKS |

     Without `.wslconfig`, WSL2 takes by default 50 % of Windows memory and a swap file of 25 % of memory,
     rounded up to the nearest GB, at `%Temp%\swap.vhdx`; changes may need `wsl --shutdown`
     [doc, learn.microsoft.com wsl-config, read 2026-11-26].
   Reason: no host was recorded, and the production host, P4 and production wait for it; the credit may arrive
   too late for Mon 30 Nov, so the rule names the fallback and its deadline in advance.

2. **One Compose project (production):** its own volumes, its own `.env` with three secrets (sign-in HMAC key
   `VSD_SIGNIN_HMAC_KEY`, `VSD_DB_PASSWORD`, `VSD_DB_APP_PASSWORD`; 64 hex each), `allowed_origins` exactly its
   `https://….ts.net` origin, and no published host port (D70 (1)). The secrets live in the host's `.env`, not
   as GitHub Environment secrets: this amends D54 (5) as kept by D70 (2). The Tailscale credential is separate
   and not hex. Reason: D47's exact-`Origin` check; secrets the containers read at start stay on the host that
   runs them.

3. **Ingress (either host):** one Tailscale sidecar, one `*.ts.net` hostname on 443 through Funnel, with
   persistent state; no inbound port, and on a VM no inbound rule once Tailscale works. Tailscale terminates
   TLS on the node, not at its relay, and Funnel bandwidth has limits that are not published
   [doc, Tailscale pages, read 2026-11-25]. Tailnet: Iheb's (`tailb4958c.ts.net`), MagicDNS and HTTPS
   certificates on; policy: `tagOwners` `tag:vsd` → `autogroup:admin`, `nodeAttrs` `funnel` for `tag:vsd` only;
   the default `grants` rule (allow all) and `ssh` rule (own devices, check mode) unchanged [stated by Iheb,
   admin console, 2026-11-27 14:39 and 14:42]. Reason: HTTPS with a free certificate (D54 (6), kept by D70 (2))
   without an inbound port. Test results (Fri 27 Nov 18:00, mock stack, one project, test hostname
   `vsd-test.tailb4958c.ts.net`): TBD-CHECKS. If the VM applies, the ingress checks are repeated on the VM at
   host setup, before P4.

4. **Deploy:** D70 (2) as written: images of a `main` commit that passed the required checks (`checks`, `web`,
   `e2e`) and ran on the dev `vsd-real` stack from GHCR by that SHA, with the real model and demo audio, before
   the tag; production only from a release tag `vX.Y.Z` through GitHub Environment `production` with a required
   reviewer and self-review disabled. The deploy option is **option 1** (decided by Iheb, 27 Nov): a
   GitHub-hosted job in Environment `production` joins the tailnet as an ephemeral node tagged `tag:vsd-ci`,
   connects over SSH on port 22 only to the host, which joins the tailnet as `tag:vsd-host`, and runs one
   forced-command key that can only deploy a given SHA (one user, OpenSSH). On the VM: OpenSSH on Linux. On the
   PC: OpenSSH inside the WSL2 Ubuntu distribution, with Tailscale there [hypothesis until the host setup]. The
   smoke-test password and the deploy key are secrets of the Environment `production`.
   - Tailnet policy for production (set by Iheb in the admin console before production acceptance, recorded in
     the host-setup entry) [proposed]: `tagOwners` for `tag:vsd`, `tag:vsd-host` and `tag:vsd-ci`; a grant from
     `tag:vsd-ci` to `tag:vsd-host` on `tcp:22` only; no grant to `tag:vsd` (the sidecar is reached only
     through Funnel); the default allow-all grant removed.
   - Reason for option 1: the only option that works on both hosts and keeps D70 (2)'s production gate
     enforced by GitHub (option 2: GitHub's public-repository warning; option 3: manual gate, blocked on
     Windows).
   Smoke test (D54 (7)): one dedicated account; sign-in, `GET /api/status`, `GET /api/limits`; no upload,
   because an upload adds a row to History and the figures. On failure, the previous SHA is redeployed
   (D70 (2)). Reason: the reviewed promotion stays, without a public address.

5. **Uptime:** `restart: unless-stopped` on `db`, `api` and `web` (`docker-compose.yml:74`, `:113`, `:130`)
   [verified]. A container stopped by hand stays stopped; after a reboot Docker must itself start, and Compose's
   `depends_on` order is not applied, so containers may retry until their dependency is up [hypothesis].
   - VM: always on.
   - PC: plugged in; Docker Desktop starts only after a Windows sign-in, so someone signs in after a reboot
     (who: TBD-CHECKS). Reboot result: TBD-CHECKS.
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

   - "Uploads only in tmpfs" holds only with swap off (PC: target WSL `swap=0`, point 1; VM: swap checked at
     setup) and hibernation off or encrypted (PC: target hibernation off, point 1; BitLocker TBD-CHECKS).
   - Accounts: D68 is designed, not shipped (D69 (2)), so production holds usernames only (D47). If D68 is
     implemented later, its production emails (D68 (6)) fall under this section.
   - Until Wed 23 Dec 2026, production holds only synthetic or provided demo audio and test accounts (D70 (4)).
   - VM access: Donia owns the Azure subscription; Iheb gets the Contributor role on one resource group, no
     shared login; a budget alert is set on the credit [stated by Donia, 26 Nov].
   - Access (who can read the host's disk and volumes; on the PC, Khalil has physical and administrator
     access): accepted risk or not, **OPEN (team)**.
   - Backups (proposed): `pg_dump`, daily and before each deploy, encrypted, kept off the host, with a tested
     restore before production acceptance. Place: **OPEN (team)**.
   - Deletion at project end: date **OPEN (team)**. Method: remove the project, its named volumes, `.env`,
     dumps, the bundle copy, the sidecar node and the tailnet credentials; on the VM, delete the VM and its
     disks. Checked by someone other than the host's operator (proposed).
   Reason: the host keeps accounts and analyses, so what is kept, who can read it and when it goes must be
   written.

7. **Client address:** nginx uses the client address only as the sign-in rate-limit key
   (`$binary_remote_addr`, 10 per minute, burst 5; `deploy/nginx.conf:29`, `:32`, `:69`) [verified]. Behind the
   sidecar nginx sees the sidecar's address, so the limit may become one bucket for everyone, and one visitor
   could refuse sign-in to all [hypothesis]. Whether Funnel passes on the visitor's address, and what the
   sidecar logs or sends to Tailscale (its client streams connection logs by default, with an opt-out
   [doc, read 2026-11-25]): TBD-CHECKS. Reason: D47 relies on the per-IP limit.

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

   The sum is an upper bound: the peaks may not coincide. Conclusion: 4 GiB holds K = 2; K > 2 on this host
   needs the Q1 bound or more memory. The production host is re-measured at host setup (Mon 30 Nov) with the
   real bundle and the same script (kept outside the repository); the test of Fri 27 Nov runs the mock stack
   only. Live sessions are measured in P4 part 2.

10. **CPU.**
    - Azure B-series (B2s or B2ls_v2): after the CPU credits are used up, a B-series VM is throttled back to its
      base CPU performance until it earns credits again. B2s: base 20 % of the VM, 60 initial credits, 24
      credits banked per hour, at most 576, a previous-generation size; B2ls_v2: 2 vCPU, 4 GiB, base 30 %
      [doc, Microsoft Learn B-series size pages as returned by search on 2026-11-27; the pages could not be
      opened]. P4 part 1 runs each load level
      until the CPU credits are used up, records Azure's "CPU Credits Remaining", and sets K, the timeouts and
      the D53 (1) GPU check from the post-burst speed. If it is too slow, a non-burstable size is used before
      production acceptance.
    - PC: the containers are the same Linux images, but they run inside WSL2 on a shared 8 GB Windows laptop,
      not on a dedicated Linux host as in CI, so P4 measures that machine.

11. **Bundle:** one copy of `bundle-v1`, copied from the team's shared Drive folder (owner Donia) outside the
    repository by the host's operator (proposed: Iheb on the VM, Khalil on the PC), and verified with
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

## Consequences

- **Easier:** the production host can start on Mon 30 Nov whether or not the credit has arrived, with no
  router change and no inbound port.
- **Harder:** on the PC, one personal laptop carries production and Khalil's own use, and P4 slows both; with
  the student-credit VM, production depends on the credit lasting until 23 Dec, watched by a budget alert on
  the credit (point 6).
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

**Hosting.**
- A free VM, as D70 (5) wrote it:
  - Azure for Students directly: refused Donia's university email on 26 Nov [stated by Donia].
  - Through the GitHub Student Developer Pack: approved 26 Nov, credit expected about Sun 29 Nov; hence the
    switching rule (point 1).
  - Google Cloud's always-free tier: one non-preemptible e2-micro per month in us-west1, us-central1 or
    us-east1, and 30 GB-months of standard persistent disk [doc, docs.cloud.google.com free-cloud-features,
    read 2026-11-27]; e2-micro (shared-core), too small for K = 2 [hypothesis].
  - Oracle's always-free Ampere A1: 1,500 OCPU hours and 9,000 GB hours per month, "equivalent to 2 OCPUs and
    12 GB of memory", Arm [doc, docs.oracle.com FreeTier resourceref, read 2026-11-27]; numeric parity of the
    torch CPU build on Arm with CI's x86 is unverified.
  - Vercel: cannot run the stack [stated by Iheb, Entry 224].
- Dropping the host: rejected; it is D54 option (a), deploying from developer machines, still rejected by D70.

**Deploy without an inbound port: option 1, decided by Iheb on 27 Nov (point 4).** All keep D70 (2) and
D54 (7).

| | 1. GitHub-hosted job, ephemeral tagged Tailscale node, SSH limited by policy | 2. Self-hosted runner on the host | 3. Manual pull-by-SHA script over Tailscale SSH |
|---|---|---|---|
| D70 (2) production gate | enforced by GitHub | enforced by GitHub | by procedure only |
| Main risk | a CI credential reaches the host | GitHub: "should almost never be used for public repositories" [doc, read 2026-11-25] | human error; near the option D54 rejected, deploying from developer machines |
| Tailnet policy | `tagOwners` for the CI and host tags; CI tag to the host on port 22 only; OIDC client (`auth_keys` write) and `id-token: write`; with Tailscale SSH also an `accept` rule for one user | none for deploys | an `ssh` rule in `check` mode for named members, one user, and port 22 |
| Blocked if (Linux VM) | – | – | – (Tailscale SSH server on Linux [doc, read 2026-11-25]) |
| Blocked if (Windows + WSL2) | the SSH target is Windows OpenSSH or a WSL distro, not a Linux host [hypothesis] | none known; the runner drives Docker Desktop [hypothesis] | blocked: the Tailscale SSH server is not offered on Windows [hypothesis] |

All options need the `funnel` node attribute for the sidecar's tag; the CI tag must not reach the sidecar.
Decided: option 1 with OpenSSH over the tailnet, one user and one forced-command key that can only deploy a
given SHA; on the PC, OpenSSH inside the WSL2 Ubuntu distribution, with Tailscale there [hypothesis until the
host setup]. Reason: the only option that works on both hosts and keeps D70 (2)'s production gate enforced by
GitHub (option 2: GitHub's public-repository warning; option 3: manual gate, blocked on Windows).

## Links

- [Decision register](README.md): D47, D48, D53, D54, D55, D60, D68, D69, D70.
- [ADR 0011](0011-analyst-sign-in-sessions.md), [ADR 0015](0015-inference-infrastructure-and-environments.md),
  [ADR 0019](0019-analyst-identity-and-roles.md).
- [API design](../api_design.md) §4.2, §4.3, §4.8, §6; [setup](../setup.md) "Real model stack (vsd-real)";
  `docker-compose.yml`, `docker-compose.bundle.yml`, `deploy/nginx.conf`, `api/intake.py`.
- Project log: Entry 217 (P1 measurements, Q1), Entry 223 (D70), Entry 224 (Vercel).
- Public pages [doc]:
  - read 2026-11-25: tailscale.com/kb/1223, 1276, 1193, 1011; docs.github.com "Secure use" for Actions;
  - read 2026-11-26: https://learn.microsoft.com/en-us/windows/wsl/wsl-config;
  - read 2026-11-27: https://education.github.com/pack,
    https://docs.oracle.com/en-us/iaas/Content/FreeTier/resourceref.htm,
    https://docs.cloud.google.com/free/docs/free-cloud-features.
