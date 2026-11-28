# S3 report: T3 council forms feasibility (idea #2)

Script: `experiments/s3_council_forms.py` (agent `h/web-surfer-flash`, one session at a time, Pydantic `answer_schema`).
Nothing was submitted in any run.

## Results
| Postcode | Council found | Form reached | Account needed | Time | Replay |
|---|---|---|---|---|---|
| SW7 2AZ | Royal Borough of Kensington and Chelsea ✅ | ✅ RBKC fly-tipping form, 10 fields | No, guest allowed | 187 s, 36 steps | [c006db83](https://platform.hcompany.ai/agents/sessions/c006db83-71ef-4dd7-955f-5e821323e413) |
| E1 6AN | City of London ❌ (should be Tower Hamlets) | Wrong council's form (4 fields) | No | 142 s, 22 steps | [6eb97915](https://platform.hcompany.ai/agents/sessions/6eb97915-4d09-48ee-948b-953136f3c78b) |
| N1 9GU | Islington Council ✅ | ❌ found the anonymous report page, could not read its fields | No for the anonymous form; login for My Islington | 238 s, 24 steps | [a2963719](https://platform.hcompany.ai/agents/sessions/a2963719-dcbe-4184-93dc-476923478941) |

**Success rate:** right council 2/3, correct form with fields listed 1/3. Average about 3 min per run.

RBKC fields: report type, rubbish type, description, location by map or address search, address select, photo upload (optional), "leave your details?" (optional), two required confirmation checkboxes.

## Blockers
- **Wrong council (E1 6AN):** the agent's own notes say the postcode is in Tower Hamlets, but its answer still names the City of London. The postcode → council step is unreliable.
- **Islington:** the anonymous form has reCAPTCHA and loads its fields with JavaScript, and the agent could not list them. The account route needs a login. Islington uses Love Clean Streets.
- Councils use different platforms (RBKC own forms, City of London AchieveForms, Islington Love Clean Streets), so every borough is a new site to learn.
- No bot detection on gov.uk or RBKC.

## Script bug (fixed)
The agent returns `null` instead of `[]` for empty lists, so all 3 runs failed `answer_schema` validation in the SDK. The answers were recovered with `inspect_session.py`. `form_fields` and `blockers` are now `Optional`; the fix has not been re-run yet.

## Recommendation
**Conditional go, weaker than idea #1 if T2 is solid.** It works well on councils with simple guest forms (RBKC). To make it demo-safe:
1. Look up the council in code (postcodes.io `admin_district`) instead of letting the agent read gov.uk.
2. Demo on 1 or 2 boroughs known to work (RBKC), and avoid reCAPTCHA councils such as Islington.
3. Keep the "pause before submit" approval step.

No new dependencies needed.
