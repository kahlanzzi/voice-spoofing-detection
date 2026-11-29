# Stage 13 approved Drive target — pre-run audit

This note records a read-only preparation audit. It does **not** authorize the
Stage 13 claim or access external audio. The folder structure, sharing, and
fresh-runtime probe read-back below passed; the official run still has separate
model, run-session, invocation, and team-review gates.

## Target observed on 27–29 November 2026

| Item | Observed value |
|---|---|
| Google account | `khalil.dridi.dk@gmail.com` |
| Folder | `voice-spoofing-detection-stage13` |
| Folder ID | `17BxyuWYp2DUTnHbyUEUuyDA0Gv8HJuJD` |
| Registry path | `/content/drive/MyDrive/voice-spoofing-detection-stage13/registry/` |
| Output path | `/content/drive/MyDrive/voice-spoofing-detection-stage13/output/` |
| Registry folder ID | `13PXxUfwXCPJp_bcI0Kz3eg4OA-BYYTJp` |
| Output folder ID | `143PlXlHp3uKl4qgOjngkz0WhmTWXSvpb` |
| Probe file | `stage13-approved-drive-rehearsal.txt` |
| Probe size | 259 bytes |
| Probe SHA-256 | `3fb7482a130a19c99730655001ec73aeefbc545f631aacfed47024d03c52430b` |
| Reader access | Donia, Iheb, Malak — Viewer; DK remains owner |

The probe states that it is harmless dummy data, records repository commit
`768b75a3154f20503ba4742225ba80ae55f000a6`, and states that no dataset audio
was accessed and no official claim was created. A byte-identical copy was
observed in `registry/`. The root folder, `registry/`, `output/`, and probe were
read only; no Drive bytes were changed during this audit.

## Checks and limitations

- [verified] The folder and both required subfolders exist at the exact paths
  above.
- [verified] Reconstructing the probe's observed UTF-8 bytes, including its
  trailing line feed, produced 259 bytes and the SHA-256 above.
- [verified] On 29 November, Google Drive showed the target shared with
  `doniaamabrouk@gmail.com`, `ihebzemzemi23@gmail.com`, and
  `malakbesalem27@gmail.com` as viewers; DK is the owner and general access
  remains restricted. Donia's alternate Outlook address did not resolve to a
  Google account, so it was not used.
- [verified limitation] The saved notebook
  `Stage 13 - Drive persistence read-back.ipynb` (Drive file
  `1Fw8Jv29sxA0ny-8tu91uQLpL6eGIR7MA`) proves only Entry 198's personal
  `stage13-scratch` read-back. Its output verifies probe
  `929558cd046241f2962b5de89be68b7b` with SHA-256
  `70520a98873a6685ff395b6bf6458bf1f72a4accf04dce864d42a974e3d82915`;
  it does not read this approved target.
- [verified] A new Colab notebook,
  `Stage 13 - Approved target read-back 2026-11-29.ipynb` (Drive file
  `196_kHYkcutm1hWoHiBbr8ZGIGmMHSZgD`), ran in a newly allocated CPU runtime
  on 29 November at `2026-11-29T12:55:19.339452+00:00`. Runtime boot ID:
  `c97a0ffe-b3b1-40b9-b168-6e604cb7df0e`; Python 3.13.18. Drive was mounted
  read-only. The check read
  `/content/drive/MyDrive/voice-spoofing-detection-stage13/stage13-approved-drive-rehearsal.txt`,
  observed 259 bytes and SHA-256
  `3fb7482a130a19c99730655001ec73aeefbc545f631aacfed47024d03c52430b`, and
  printed `APPROVED TARGET READ-BACK: PASS`. The notebook saved successfully.
  It did not read audio, write to Drive, create a registry claim, or score a
  dataset.
- [verified limitation] This CPU read-back confirms access and byte persistence
  from a separate runtime. It does not verify the D58 T4 runtime or replace the
  recheck required in the official run session.
- [pending] Capture the team's exact approval/review references in the
  applicable reviewed invocation record; do not infer approval from folder
  sharing.

The folder must not be renamed, moved, or emptied before the official registry
is committed and independently preserved. Even after these two pending items
pass, the official run remains blocked on the D48 F5-or-cutoff model set, the
run-session D58 recheck, reviewed invocation/configuration, and all-four review.
