# REPORT T20: the agent edits a booking in a real, public hotel PMS (S2)

**Result: works. 2/2 runs added the note, and code confirmed it afterwards (not just the agent saying so).**

## Target
- **QloApps (first choice): blocked.** The demo at demo.qloapps.com ("Launch Instant Demo") asks for an email, a country, a phone number and an OTP code, and may show a reCAPTCHA, before it creates an instance. We would have to hand over personal data and solve a captcha, so we skipped it.
- **HotelDruid (used):** the public demo linked from hoteldruid.com. It is a shared sandbox with an English demo account, and the login is in the link the site publishes (`nome_utente_phpr=demo_en&password_phpr=demo`). The interface is a real open-source PMS with an old PHP look, plain HTML tables and forms, and Italian parameter names. That makes it a good stand-in for "old software with no API".

## Test
`experiments/s2_real_pms.py --res <N> --surname <name> --run <k>`. Agent `h/web-surfer-flash`, one H session at a time.

The agent opens the 2026 reservations table, finds the reservation by number and surname, opens it, appends "Test note from Frontdesk" to the Comment field (keeping any existing text), saves, and reports. No deletions and no cancellations.

Verification is done by code. Before and after each run, the script downloads the reservations table with httpx and reads that reservation's Comment cell.

## Results
| Run | Reservation | Comment before | Comment after (read by code) | Verified | Old text kept | Time | Replay |
|---|---|---|---|---|---|---|---|
| 1 | 2919 Pacheco | (empty) | `Test note from Frontdesk` | ✅ | ✅ | 118 s | [80a9a9fd](https://platform.hcompany.ai/agents/sessions/80a9a9fd-211e-4bb4-bd42-b4a1df1f6123) |
| 2 | 2513 Regine | `two rooms, near elevator, non smoking room` | `two rooms, near elevator, non smoking room Test note from Frontdesk` | ✅ | ✅ | 120 s | [25bea8f6](https://platform.hcompany.ai/agents/sessions/25bea8f6-dafe-44e4-8b2c-053b8ac1ebac) |

- Both answers matched the schema on the first try, with `problems: null`. What the agent said it did matched what the code read back.
- Time is about 2 minutes per edit, the same as our other tests.

## What this means for Frontdesk
- The "apply" step works on real, unfamiliar PMS software, not only on PitfieldDesk, which we built for the agent. That supports the pitch ("works with any booking software through its screen"), and the replay links can be shown as evidence.
- An append-only change to a free-text field works when the prompt says "keep the existing text", and code can check the old text is still there.

## Limits / caveats
- It's a shared public sandbox. Other visitors can change the data, and it may be reset. Our two notes are still visible on 2919 and 2513. Unlike PitfieldDesk, there is no reset token, so a live demo on it is less reliable.
- Code checked only the Comment column. It did not check the booking's other fields (dates, rate, room). The replays show only the comment was changed, but code did not verify that.
- Only 2 runs, both on the same task type. This doesn't prove reliability. A reservation found by guest name only, or a change to dates or rooms, is untested on HotelDruid.
- The table is fetched with the demo login in the URL (the site's own public link). No personal or secret data is involved.

Data: `experiments/s2_real_pms_results.jsonl`.
