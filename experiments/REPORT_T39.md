# T39: our own Apply step on HotelDruid, a real hotel system we didn't build

**Short version:** 1 run, **verified by code**. Same agent (h/web-surfer-flash), the console's Apply wording adapted to HotelDruid's screens, the browser started on the reservation page (`start_url`), and `reasoning_effort = low`, as in the shipped Apply. The note was saved, the old comment was kept, and nothing else was touched. **73 s** wall time (agent done at 66.7 s, browser start included). There was no second run: one verified run was enough, and a second one would have added the note twice.

- **Replay:** https://platform.hcompany.ai/agents/sessions/afe960f6-f5f7-44c6-8d5f-91e753e6d16c
- **Reservation:** 2185, client Puri, arrival 12-11-2026, HotelDruid public demo (shared sandbox, account `demo_en`). 2919 and 2513 from T20 were not touched.
- **Run time:** 2026-11-28, 13:21:49 to 13:23:02 GMT.
- **Script:** `experiments/s2_t39.py`. **Data:** `experiments/s2_t39_results.jsonl`, which includes the prompt settings, the agent's answer and the step timeline.

## Checked by code (the reservations table, read with httpx before and after)
| | Comment cell for 2185 |
|---|---|
| Before | `pickup from airport and drop to airport extra pallow` |
| After | `pickup from airport and drop to airport extra pallow Early check-in 11:30. Anniversary.` |

`verified = true`: the note is there. `kept_old_text = true`: the old text is still there, at the start.

The agent's answer: `saved = true`, applied `Comment = pickup from airport and drop to airport extra pallow Early check-in 11:30. Anniversary.`, and no problems.

## What the agent did (H session events, seconds from the session request)
| t (s) | Step |
|---|---|
| 0–~28 | H starts the agent and the cloud browser. The browser opens directly on "Modify or delete reservation 2185" |
| 30.2 | Clicks the "change to" box next to Comment. HotelDruid fills it with the existing comment |
| 35.8 | Clicks at the end of the text, after "pallow" |
| 41.6 | Types a space |
| 47.9 | Writes the full comment, old text + "Early check-in 11:30. Anniversary." (no Enter) |
| 52.8 | Clicks **Modify reservation 2185** (once) |
| 57.2 | Clicks **Continue** on HotelDruid's confirmation page |
| 61.4 | Answers saved = true |
| 66.7 | Session ends |

It took 7 steps and pressed no Enter. It used neither delete nor cancel, and it didn't open another reservation.

## The clip (~20 s), for Raphaël
The times are **session times** from the table above. The replay player on H may count from the browser start rather than the session request. If the player's clock looks ~25 s behind, use the second column.

| Cut | Session time | If the player counts from the browser start (−~28 s) | Shows |
|---|---|---|---|
| In | ~29 s | ~0–1 s | The booking page "Modify or delete reservation 2185", with Comment and the old text |
| | 30 s | ~2 s | Click into the Comment box: the old text appears |
| Jump cut (skip 36–46 s) | 47–49 s | ~19–21 s | The note typed after the old text |
| | 52.8 s | ~25 s | Click **Modify reservation 2185** |
| Out | ~58–60 s | ~30–32 s | HotelDruid's confirmation, then **Continue** |

At real speed with the jump cut, that is about 5 s + 13 s ≈ **18–20 s**. Alternatively, play 29→60 s at ×1.5. Label it "sped up" if you do (DEMO.md, Video).

Overlay for the end of the clip: the code check, "Comment before → after", with the two strings from the table above.

## One line for the pitch (2:30)
> "Same agent, same instructions, on HotelDruid, a real hotel system we didn't build: note saved, old comment kept, and checked by code, in about 70 seconds."

For Q&A: HotelDruid is now **3/3** edits verified by code (T20 ×2 at ~120 s, before start_url and low effort; T39 ×1 at 73 s with the shipped Apply settings).

## Caveats
- HotelDruid's demo is a **shared public sandbox**. Anyone can edit 2185 after us, so the "after" text holds for the time of our check only.
- Code checked the **Comment column**, as in T20. Other fields were not diffed. The step log shows only Comment was touched, but the page wasn't compared field by field.
- The Apply wording is the console's, adapted by hand: the HotelDruid field names, the "change to" box, and the Continue page. In practice that is what "describing a PMS's screens in the prompt" means. console/ was not changed, and nothing about HotelDruid runs live.
- n = 1 for this setup. With T20, that makes 3/3 on HotelDruid, which is still small.
