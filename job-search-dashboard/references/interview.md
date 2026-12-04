# Onboarding interview

Run this the first time someone uses the skill (no `profile.json` yet), or when they ask to "redo my profile". The answers become `profile.json`, which shapes every later step: where to search, what counts as on-target, how fast to flag follow-ups and what goal to track.

## How to ask

- Use a multiple-choice question tool when one is available: it is faster for the person and gives clean answers. Ask in **rounds of up to 4 questions**, and always allow a free-text "Other".
- Without such a tool, ask the same rounds in plain text, numbered, so the person can answer "1b, 2a, 3: Austin".
- Keep it to **4 rounds, about 3 minutes**. Skip any question the conversation already answered, and pre-fill sensible defaults the person can accept.
- If the person says "just build it", ask only Round 1 and use defaults for the rest. Note the defaults in the report.
- Say once, before Round 1, why you are asking: so the dashboard only shows what matters to them and searches the right places.

## Round 1: The search

| # | Question | Options to offer | Profile field |
|---|---|---|---|
| 1 | What kinds of roles are you going after? | Offer 3 or 4 families based on any résumé or context you can see; "Other" for free text. Multi-select. | `target_roles` |
| 2 | Where can you work? | Remote only • Remote or hybrid near me • Open to relocating • Specific cities (Other) | `locations` |
| 3 | When did this search start? | Last month • Last 3 months • Last 6 months • Over a year ago | `search_start` (also the default date range) |
| 4 | What's your main goal right now? | Land a full-time role • Contract or part-time work • Explore options quietly • Just get organized | `goal` |

## Round 2: Where the evidence lives

| # | Question | Options to offer | Profile field |
|---|---|---|---|
| 5 | Which email accounts did you apply from? | List the connected mail accounts you can see; add "Another account (not connected)". Multi-select. | `inboxes` |
| 6 | Where do you keep track of submitted applications? | A spreadsheet • A notes app or doc • Job-board accounts only (LinkedIn, Indeed…) • Nowhere, just email. Multi-select. | `application_stores` |
| 7 | Where are your résumés saved? | Cloud drive • A folder on this computer • Both • Inside job-board profiles only | `resume_locations` |
| 8 | And your cover letters? | Same place as résumés • A different folder • I rarely write them • Inside job-board applications | `cover_letter_locations` |

Follow-ups for this round (plain text, only when needed): the folder or file name for any "folder", "spreadsheet" or "doc" answer, and whether file names include the company (e.g. `Name_Company_Resume.pdf`). If a needed connector or folder isn't connected, say which and how to connect it, then continue.

## Round 3: How you work

| # | Question | Options to offer | Profile field |
|---|---|---|---|
| 9 | How many applications do you aim to send per week? | 1–3 (very targeted) • 4–8 • 9–15 • 15+ | `weekly_goal` (store the midpoint: 2, 6, 12, 20) |
| 10 | How do you mostly find roles? | Job boards / easy apply • Company career pages • Recruiters reach out • Referrals and network. Multi-select. | `channels` |
| 11 | When should an application count as "gone quiet"? | 30 days • 60 days • 90 days (default) | `stale_days` |
| 12 | When do you like to follow up? | After 5 days • After 7 days (default) • After 10–14 days • I don't follow up | `follow_up_days` (use 0 for "don't") |

## Round 4: Preferences and privacy

| # | Question | Options to offer | Profile field |
|---|---|---|---|
| 13 | Anything to leave out of the dashboard? | Nothing • Applications older than the search start • A specific company (Other) • Recruiter names | `exclusions` |
| 14 | How should the dashboard address you? | First name • Initials • No name | `display_name` (store what they choose; empty for none) |
| 15 | Should Claude flag résumé issues it notices (different phone numbers, old titles, missing tailoring)? | Yes • No | `document_checks` |
| 16 | How often do you want refreshes? | When I ask • Daily • Weekly | `refresh` |

If the person chooses Daily or Weekly and the environment supports scheduled tasks, offer to set one up after the first build. Don't set it up unasked.

## profile.json

Write the answers to `profile.json` next to the dashboard output and pass it to the build script with `--profile`. Example (fictional):

```json
{
  "display_name": "Sam",
  "target_roles": ["Product management", "Product operations"],
  "locations": ["Remote", "Hybrid near home"],
  "search_start": "2026-06-01",
  "goal": "Land a full-time role",
  "inboxes": ["personal mail"],
  "application_stores": ["Spreadsheet: Job Tracker 2026"],
  "resume_locations": ["Cloud drive: Resumes/", "Local: Documents/Job Search"],
  "cover_letter_locations": ["Same as résumés"],
  "weekly_goal": 6,
  "channels": ["Company career pages", "Referrals"],
  "stale_days": 60,
  "follow_up_days": 7,
  "exclusions": [],
  "document_checks": true,
  "refresh": "Weekly",
  "created": "2026-12-01",
  "updated": "2026-12-01"
}
```

Keep `profile.json` free of contact details, addresses, salary figures, identity numbers and anything the person didn't choose to give. `display_name` is optional.

## Using the profile later

- **Scope:** `search_start` is the default date range; `inboxes`, `application_stores`, `resume_locations` and `cover_letter_locations` are the search plan.
- **On-target check:** flag applications far outside `target_roles` or `locations` in the report ("12 of 40 applications were outside your stated targets") without removing them.
- **Pace:** compare weekly submissions with `weekly_goal`.
- **Timing:** `stale_days` and `follow_up_days` feed the build flags.
- **Updates:** when the person says something that changes the profile ("I'm open to hybrid now"), update the field and `updated`, and mention it.
