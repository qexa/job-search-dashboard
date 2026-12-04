# Events file schema

One row per finding. CSV or JSON (a list of objects, or `{"rows": [...]}`). Column order doesn't matter. `assets/events_template.csv` has the headers.

| Column | Required | Values / format | Notes |
|---|---|---|---|
| `date` | yes | `YYYY-MM-DD` | Date of the event (application sent, email received, file last edited). Use the 15th when only the month is known and say so in `notes`. |
| `company` | yes | text | Employer, or "Unnamed client (via Agency Name)" for agency roles. |
| `role` | no | text | Leave blank if unknown; the dashboard shows "Role not recorded". |
| `stage` | yes | see Stages | |
| `evidence` | yes | `Email`, `Drive`, `Folder`, `Tracker`, `Notes` | Strongest proof found. `Tracker` = the person's own spreadsheet or notes. |
| `source` | no | `linkedin`, `ats`, `drive`, `folder`, `chat`, `manual` | `linkedin` rows without an `id` are clustered per company. |
| `track` | no | text | Role family. Blank = inferred from the role title (see Role families). |
| `channel` | no | `Direct`, `Recruiter`, `Referral`, `Unknown` | Blank or `Unknown` with an agency-sounding company name becomes `Recruiter`. |
| `location` | no | text | Remote, Hybrid, a city, "On-site, relocation required". |
| `resume` | no | `Yes`, `No`, `Unknown` | A tailored résumé exists. |
| `cover` | no | `Yes`, `No`, `Unknown` | A tailored cover letter exists. |
| `notes` | no | one short line | Facts only. No message bodies, no salary figures. |
| `link` | no | `https://…` | Job posting link, if known. Only https links are kept. |
| `id` | no | slug | Rows with the same `id` merge. Without one, rows merge on company + role. |

## Stages

| Stage | Meaning |
|---|---|
| Applied | Submitted, no answer yet, younger than the stale cutoff. |
| In conversation | A recruiter screen, outreach thread or interview process is open now. |
| Interviewed (stalled) | An interview or assessment happened, then nothing. |
| Materials built | A tailored résumé or cover letter exists but no submission was found. |
| Exploring | Researching, networking, a referral offer, or a target-company list; nothing built. |
| Hired | Offer accepted or onboarding evidence (offer letter, start date, new-hire paperwork). |
| No reply (90+ days) | Set by the script: applied before the cutoff and nothing came back. |
| Closed (employer) | A decline arrived. |
| Passed | The person turned it down. |

When rows merge, the most decisive stage wins: Hired > Closed (employer) > Passed > In conversation > Interviewed (stalled) > Applied > No reply > Materials built > Exploring. The latest date is kept as `date`, the earliest as `first_date`, and notes are joined.

Rates in `summary.json` use submitted applications only (every stage except Materials built and Exploring). "Responded" = In conversation, Interviewed (stalled), Hired, Closed (employer) or Passed. "Interviewed" = In conversation, Interviewed (stalled) or Hired.

## Role families (default)

Product & Design, Security, Data & Analytics, Engineering & IT, Sales & Business Development, Customer Success & Support, Marketing & Communications, Operations & Logistics, Finance, HR & Admin, Healthcare, Education & Training, then Not recorded. Matching uses the role title only. To use your own families, pass `--tracks families.json` containing a list like `[["Nursing", "nurse|rn\\b"], ["Teaching", "teacher"]]`, or fill the `track` column.

## Documents file (`documents.csv`)

Written by `scripts/scan_documents.py`, or by hand for cloud files.

| Column | Notes |
|---|---|
| `title` | File name or document title. |
| `type` | `Resume`, `Cover letter` or `Other`. |
| `company_guess` | Company the document was built for, or `General` for master versions and templates. |
| `role_guess` | Role title if known. |
| `modified` | `YYYY-MM-DD`. |
| `where` | "Local folder", "Cloud drive", etc. |
| `phones` / `emails` | Masked only (`•••-1234`, `j•••@domain.com`), space-separated. Never full details. |
| `link` | Optional; only `https://` links are kept. |

Documents link to applications by company name. A document whose company matches no application is reported as "No application found": built but never logged, or never sent.

## Profile file (`profile.json`)

See `references/interview.md`. Fields used by the build: `display_name`, `target_roles`, `locations`, `goal`, `search_start`, `weekly_goal`, `stale_days`, `follow_up_days` (0 = off), `exclude_companies`, plus the source lists shown on the Profile tab.
