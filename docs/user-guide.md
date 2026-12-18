# User guide: Voice Check analyst console

**For:** fraud-prevention analysts who use the web app · **Version:** `v0.3.1` (production, Entry 342) ·
**Updated:** 2026-12-18 · Developers and administrators: see the [README](../README.md) and
[setup guide](setup.md).

Voice Check tells you whether a short speech recording is **likely authentic**, **likely synthetic**
(made by a speech generator or voice converter), or whether it **cannot decide**. It also gives a risk
level and explains the score.

> **What a result is not.** A result is decision support. It does not prove fraud, and it does not verify
> who is speaking. Use it with your other checks; when it says "Likely synthetic voice" or "Cannot
> decide", verify the request through another channel (for example, call the customer back on a known
> number). The models were tested on one research dataset only; they can be wrong on voices and
> generators they have not seen.

## 1. Before you start

- **An account.** Accounts are created by an administrator on the server; there is no sign-up page. If
  you forget your password, ask your administrator.
- **A browser.** Chrome, Firefox or Edge on a computer, or Chrome or Safari on a phone. The app works at
  phone width, with the keyboard only, with a screen reader and at 200% zoom.
- **The address** your team gives you. Locally it is `http://localhost:8001`.
- **Data rule.** Until the course submission on 23 Dec 2026, the production site accepts only synthetic
  or provided demo recordings, never a real person's voice (D70 (4)).

## 2. Sign in

1. Open the address. You land on **Sign in**.
2. Enter your username and password, then **Sign in** (or press Enter). You land on **Analyze**.

- A wrong password and an unknown username give the same message, on purpose.
- After **5** failed attempts in a row, the username is locked for **15 minutes**. An administrator can
  unlock it sooner.
- A session ends after **30 minutes** without use, and at the latest **12 hours** after sign-in. You are
  then asked to sign in again; unsaved note text may be lost.

## 3. Find your way

The menu on the left (a menu button on a phone) has six pages:

| Page | What it is for |
|---|---|
| **Overview** | Activity in the last 7 days compared with the 7 days before, and results that still need a review note |
| **Analyze** | Upload a recording and read its result |
| **Live check** | Analyse speech from your microphone as it happens |
| **History** | Every stored result, with filters |
| **Flagged reviews** | Synthetic and uncertain results, split into pending and reviewed |
| **System status** | Whether the service is ready, and which model and policy versions it runs |

The bottom of the menu shows the service status ("Ready for analysis" when everything works). Press Tab
once on any page to reveal **Skip to main content**. The theme switch offers light and dark.

## 4. Analyse a recording

1. Go to **Analyze** and choose a file. Accepted: **WAV, FLAC or MP3**, at most **20 MB** and **60
   seconds**. The page shows "Recording selected" with the size and length. The file name is never shown
   or stored.
2. Select **Analyze recording**. A progress message appears, then the **Analysis result** page.
3. The audio is deleted as soon as the analysis finishes. Only the result is kept.

If the file cannot be analysed, the page says why and nothing is stored:

| Message | What to do |
|---|---|
| Unsupported format | Use WAV, FLAC or MP3. |
| Empty file | The file has no audio; choose another. |
| Recording too long / File too large | Shorten the recording to 60 s or less, or 20 MB or less. |
| The recording could not be decoded | The file is damaged or not really audio. |
| No speech was found | The recording has no 2-second stretch of speech (it may be silence, noise or shorter than 2 s). |
| Analysis service unavailable | All analysis workers are busy, or the service is restarting; wait a few seconds and retry. |
| Request timeout | The analysis took too long; retry once, then tell your administrator. |
| Session expired | Sign in again. |

## 5. Read the result

The result page reads from top to bottom:

1. **Verdict** — a word and an icon: **Likely authentic voice**, **Likely synthetic voice** or **Cannot
   decide**. The colour is never the only signal.
2. **Notice** — the reminder that the result is decision support only.
3. **Risk** — LOW, MEDIUM or HIGH, with a short explanation from the risk policy.
4. **Synthetic score** — a calibrated probability between 0 and 1 that the voice is synthetic, drawn on
   a board with three marks: the lower bound (0.140), the threshold (0.569) and the upper bound (0.998)
   of the current policy (`risk-v2`). Below the lower bound the verdict is "Likely authentic voice";
   above the upper bound, "Likely synthetic voice"; between them, "Cannot decide". The scale is
   non-linear, so the wide middle band is easy to see.
5. **Window timeline** — the recording cut into 2-second windows, each with its own score and label.
   Windows without speech show a neutral marker and no score, and do not count. The same data is
   available as a list.
6. **Recommended actions** — what to do next for this verdict.
7. **Request details** — the request ID (`req_` and 32 characters) and the time with its time zone.
   Quote the request ID when you report a problem.
8. **Technical details** (closed by default) — the model's confidence and the versions used. The
   confidence is **not** the probability of fraud, **not** the probability that the verdict is right,
   and not a percentage of certainty.

### Why "Cannot decide" is a normal answer

The policy defers a result to you when the score falls in the uncertain band. On the research data this
band caught every case where a forced yes/no answer would have been wrong. Treat "Cannot decide" like
"Likely synthetic voice": verify the request another way.

## 6. Notes

Under a result, write what you did (for example, "called back on file number; customer confirmed").

- **Save** stores the note beside the result; the result itself never changes. Notes up to 2,000
  characters.
- You can edit or remove a note later. If you leave the page with unsaved text, the browser asks you to
  confirm.
- If saving fails (for example, no network), your text stays on the page; save again.

## 7. History

**History** lists every stored result, newest first: time with zone, request ID, verdict and icon, risk,
and whether a note exists. No file names are stored.

- Filter by verdict, date range, request ID or note present/missing. **Clear filters** shows everything.
- Open a request ID to see the full result and its note. **Back** returns to the same filters, page and
  scroll position.

## 8. Flagged reviews

**Flagged reviews** shows only synthetic and uncertain results. **Pending** lists those without a note;
**Reviewed**, those with one. Open an item, add a note, and it moves to Reviewed. Removing the note moves
it back.

## 9. Live check

Live check analyses speech from your microphone in 2-second windows.

1. Open **Live check** and read the consent text. **The other person's consent may be legally required**
   before you analyse their voice. Tick the consent box; **Start** is disabled until you do.
2. Select **Start** and allow the microphone when the browser asks. The page shows **Listening**.
   Nothing is recorded or stored; audio is analysed in memory and discarded.
3. Windows appear every 2 seconds. Until three windows with speech have been scored, the page shows that
   more speech is needed and gives no verdict. After that, it shows a running verdict over all speech so
   far. Silent windows appear without a score and do not change it.
4. Select **Stop**. The microphone turns off and the final result is shown. If there was not enough
   speech: "More speech was needed. No verdict is available."

- If you block the microphone, the page explains how to allow it and try again.
- At most three live sessions run at once for everyone; a fourth gets a busy message and can start when
  one stops.
- If the microphone or network drops, the page shows an error; start again.

## 10. Overview and System status

**Overview** shows totals, verdict counts, the share of "Cannot decide" results, the median processing
time and the results that still need a review note; each opens the result or the filtered History.
**Show data table** gives the chart's numbers as a table. **System status** shows whether the service is
ready, the analysis and history checks, and the model, policy and preprocessing versions with the bundle
fingerprint.

## 11. Sign out

Select **Sign out** in the menu. You return to Sign in, and the Back button shows no analysis data.

## Getting help

Note the request ID and the time, take a screenshot, and contact your administrator. Never send a
password or a real person's recording in a message.
