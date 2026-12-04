---
name: job-search-dashboard
description: Interview a job seeker, then build an honest, evidence-backed job search dashboard (pipeline board, needs-attention list, reply and interview rates, weekly pace vs goal, and a résumé and cover letter library) from their email, the folders they share, the trackers where they log submitted applications, and every résumé and cover letter they've made. Use this whenever someone wants to track, audit, organize, summarize or visualize their job search or applications, asks "what have I applied to", "where do my applications stand", "who should I follow up with", "is my job search working", "which résumé did I send", wants a job tracker or application dashboard, or asks to refresh their tracker for today, even if they never say "dashboard".
---

# Job Search Dashboard

Interview the person once, gather evidence from five kinds of source, and turn a scattered job search into one dashboard they can trust: every opportunity, its stage, the proof behind it, the documents built for it, what to do next, and what the numbers say about what's working.

The value is honesty and focus. People overestimate how many applications are still alive and lose track of what they sent where. Every row carries its evidence, silence is called silence, the to-do list is short and specific, and anything inferred is labelled as inferred.

## Workflow

1. **Interview** (first run only): build `profile.json`. See `references/interview.md`.
2. **Plan**: turn the profile into a search plan across the five sources; confirm access.
3. **Gather** evidence from each source (`references/sources.md`).
4. **Normalize** into an events file (`references/schema.md`) and scan documents.
5. **Build** with `scripts/build_tracker.py`.
6. **Deliver and report**: the dashboard plus a short, realistic briefing.
7. **Refresh** later: only what changed, on top of the previous run.

## 1. Interview

If there's no `profile.json` (from an earlier run in this conversation, a project folder, or a file the person attaches), run the onboarding interview in `references/interview.md`: four quick rounds about the search, where evidence lives, how they work, and preferences. Use a multiple-choice question tool when available. If the person wants to skip it, ask only Round 1 and use the defaults.

The profile sets the date range, which inboxes, folders, trackers and document locations to read, the weekly goal, when applications count as quiet and when follow-ups are due. Tell the person their answers are saved in `profile.json` with the dashboard so the next run starts instantly.

## 2. Plan the search

Map every profile answer to a source and check access before reading anything heavy:

| Source | What it tells you | Typical access |
|---|---|---|
| **Email** | Confirmations, declines, interviews, recruiter outreach | Gmail / Outlook connector |
| **Shared folders** | Everything the person points you at | Local folder via the desktop app, cloud drive connector |
| **Application trackers** | Where they log what they submitted: spreadsheet, notes doc, job-board "My jobs" pages | Drive / Sheets connector, an uploaded file, a browser for job-board pages |
| **Résumés** | Which roles got a tailored résumé, which version, contact details | Folder or drive |
| **Cover letters** | Which roles got a letter, often the exact role title | Folder or drive |

If something the person named isn't reachable, say which connection would fix it (in one line) and carry on with the rest. Never stall the whole build for one missing source.

## 3. Gather evidence

`references/sources.md` has the exact queries (Gmail and Outlook syntax), the applicant-system sender list, decline and interview wording, tracker and job-board tips, and pitfalls. The essentials:

- **Email**: search applicant-system senders and job-board confirmations, then declines, interviews and recruiter outreach separately. Search in 1 to 3 month windows: mail tools cap results per call, and one wide query silently drops rows. Prefer subjects, senders and dates; open a message only when the stage or role depends on it.
- **Trackers**: read the person's spreadsheet or notes as-is; each row is `Tracker` evidence. Map their status words to the stages ("Rejected" → Closed (employer), "Ghosted" → leave as Applied and let aging handle it).
- **Documents**: run the scanner on every résumé and cover-letter location (step 4). File names usually carry the company; cover letters usually carry the role.
- **Chats and notes**: catch recruiter screens and conversations that never produced an email (`Notes` evidence).

Capture only company, role, dates, stage, evidence, channel, location, a job link if one is on hand, and a one-line factual note. Never copy message bodies, salary figures or other people's personal details (a recruiter's name and title is fine). When a stage comes from a subject line or preview rather than the full message, say so in the note.

## 4. Normalize and scan documents

Write one row per finding to an events file (start from `assets/events_template.csv`). Don't de-duplicate by hand: the script merges rows for the same application, keeps the most decisive stage and builds a dated history.

Stages: `Applied`, `In conversation`, `Interviewed (stalled)`, `Materials built`, `Exploring`, `Hired`, `No reply (90+ days)` (set by the script), `Closed (employer)`, `Passed`.
Evidence: `Email`, `Drive`, `Folder`, `Tracker`, `Notes`. Mark job-board confirmations `source = linkedin` (or the board name) so duplicates cluster.

Then inventory documents. For a local or staged folder:

```bash
python3 scripts/scan_documents.py "<folder>" [more folders] --where "Local folder" --out documents.csv
```

It classifies each file (résumé / cover letter / other), guesses the company and role, and records **masked** contact details (last four phone digits, first letter of the email) so mismatches can be flagged without copying anyone's details. For cloud-drive files you can't run it on, write `documents.csv` rows yourself from titles and dates (columns in `references/schema.md`).

## 5. Build

```bash
python3 scripts/build_tracker.py events.csv --profile profile.json --documents documents.csv --out ./dashboard --today YYYY-MM-DD
```

Python 3.8+, standard library only, no network. The script merges and ages applications (stale and follow-up timing come from the profile), links documents to applications by company, computes the funnel, reply and interview rates by channel, typical days to first reply, weekly pace against the goal, and whether tailored applications get more replies. It writes `applications.json`, `applications.csv`, `documents.json`, `summary.json` and a self-contained `dashboard.html` with six tabs: Overview, Pipeline, Applications (with a detail drawer and history timeline), Résumés & cover letters, Insights and Profile.

Rows with problems are listed and skipped, not fatal. Read `summary.json` before writing your reply so every number you quote matches the dashboard.

Deliver `dashboard.html` (plus the CSV for spreadsheet users). If the environment offers a native dashboard or data-artifact type that fits, you may publish the same data there, keeping the stages, evidence, needs-attention list and document links.

## 6. Report

Short, specific and realistic:

1. **Headline**: opportunities, active now, reply rate, interviews, this week vs goal.
2. **Do next**: the needs-attention items by name (follow-ups due, materials built but unsent, quiet recruiter threads), plus documents built for companies that aren't in the tracker.
3. **What's working**: channels and tailoring compared honestly. If quick applications got 6% replies and tailored ones 40%, say so and suggest the shift. Don't cheerlead.
4. **Profile fit**: share of applications outside the stated targets or locations, and pace vs weekly goal.
5. **Document checks** (if the person agreed): mixed phone numbers or emails across résumés, someone else's file in the folder, generic résumés sent to roles that had tailored ones elsewhere.
6. **What might be off**: capped searches, roles missing from emails, preview-only declines, notes-only rows, unreachable sources.

## 7. Refresh

When asked to "update" or "run it for today": load `profile.json` and the last `summary.json` (`generated_for` is the last run date), search only since then, re-scan document folders, read tracker changes, then rebuild on top of the last run:

```bash
python3 scripts/build_tracker.py new_events.csv --previous ./dashboard/applications.json --profile profile.json --documents documents.csv --out ./dashboard --today YYYY-MM-DD
```

Report each headline number as old → new, new attention items, and anything that closed. If the profile asks for daily or weekly refreshes and scheduled tasks are available, offer to set one up once; don't create it unasked.

## Privacy

A job search is sensitive. The skill only reads: never send, reply to, label, archive or delete messages, and never edit, move or delete the person's files. Keep the dashboard private by default and say once that anyone who receives the file can read every row. Keep `profile.json` free of contact details, identity numbers and salary figures.
