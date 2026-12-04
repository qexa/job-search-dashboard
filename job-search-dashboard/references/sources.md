# Where to find job search evidence

## Contents
1. Search syntax (Gmail and Outlook)
2. Applicant-system confirmations
3. LinkedIn and other job boards
4. Declines
5. Interviews and assessments
6. Recruiter outreach
7. Dating tricks
8. Cloud drive
9. Local folder
10. Application trackers and job-board accounts
11. Résumés and cover letters
12. Past chats, notes and pasted lists
13. Pitfalls

## 1. Search syntax

Examples below use Gmail syntax. For Outlook / Microsoft 365 search, translate as follows:

| Gmail | Outlook / Microsoft 365 |
|---|---|
| `from:greenhouse.io` | `from:greenhouse.io` |
| `after:2026/01/01 before:2026/04/01` | `received>=2026-01-01 AND received<2026-04-01` |
| `subject:"your application"` | `subject:"your application"` |
| `A OR B` | `A OR B` |
| `-category:promotions` | (no equivalent; filter results instead) |

Always search one date window at a time (1 to 3 months), newest first, and re-run a window in halves when the tool reports more results than it returned.

## 2. Applicant-system confirmations

```
after:YYYY/MM/DD before:YYYY/MM/DD (from:greenhouse-mail.io OR from:greenhouse.io OR from:hire.lever.co OR from:myworkday.com OR from:smartrecruiters.com OR from:workablemail.com OR from:icims.com OR from:ashbyhq.com OR from:jobvite.com OR from:taleo.net OR from:successfactors.com OR from:paylocity.com OR from:ultipro.com OR from:bamboohr.com OR from:breezy.hr OR from:recruitee.com OR from:teamtailor.com OR from:jazzhr.com OR from:applytojob.com OR from:rippling.com OR from:dover.com OR from:clearcompany.com)
```

- Workday senders usually look like `<company>@myworkday.com`. A generic Workday address hides the employer; open those messages and read the company and role from the first line.
- Skip talent newsletters and job alerts from the same domains ("Newsletter", "Top jobs", "Jobs you may like").
- Confirmation subjects: "Thank you for applying", "Thanks for applying to", "Application received", "We received your application", "Your application for …".
- A "verify your email" or "create your candidate account" message is not a submission. Record it as `Materials built` with a note.

## 3. LinkedIn and other job boards

```
after:YYYY/MM/DD before:YYYY/MM/DD from:jobs-noreply@linkedin.com (subject:"your application to" OR subject:"your application was sent to")
```

- "Your application to <ROLE> at <COMPANY>" names the role; "your application was sent to <COMPANY>" often doesn't. Leave the role blank rather than guessing.
- One Easy Apply can send both emails. Set `source = linkedin` and let the script cluster them.
- Job alerts (`jobalerts-noreply@`), "posted something" and "viewed your profile" emails are not applications.
- Other boards (Indeed, ZipRecruiter, Wellfound, Dice, Handshake, regional boards) send similar confirmations; search `"application submitted" OR "you applied"` with the board's domain. Their "jobs you might like" emails are not applications.

## 4. Declines

```
after:YYYY/MM/DD before:YYYY/MM/DD ("not to move forward" OR "move forward with other candidates" OR "decided to pursue other candidates" OR "not selected" OR "position has been filled" OR "decided not to proceed" OR "continuing our search" OR "closing the loop" OR "regret to inform")
```

Subjects like "Thank you for your interest", "Application update", "Update on your application" and "Regarding your application" are usually declines but not always. Open the message when the stage matters; otherwise note "decline-style subject; not opened in full".

## 5. Interviews and assessments

```
after:YYYY/MM/DD before:YYYY/MM/DD (subject:interview OR subject:"phone screen" OR subject:"next steps" OR assessment OR "schedule a call" OR "availability") -category:promotions
```

Filter out newsletters that mention interviews in headlines. Calendar invites, scheduling-tool emails (Calendly, GoodTime, ModernLoop), meeting-notes summaries and online assessment invitations are good interview evidence. An interview with nothing afterwards is `Interviewed (stalled)`; an active process is `In conversation`.

## 6. Recruiter outreach

LinkedIn InMail arrives from `inmail-hit-reply@linkedin.com`; agency emails usually put the role in the subject. Log relevant outreach as `Exploring` with `channel = Recruiter`, or `In conversation` once the person has replied or spoken with them. Skip mass blasts far outside the person's targets, and say that you skipped them.

## 7. Dating tricks

- Gmail message and thread ids are hexadecimal; shifted right by 20 bits they give epoch milliseconds. `python3 scripts/build_tracker.py --decode-id <hex> [<hex> ...]` prints the dates, which saves opening threads just to read when they arrived.
- Cloud file modified time is the last edit; a tailored résumé is usually last edited on or just before the day it was sent.
- Local file modified times (epoch ms) convert the same way. Mind the person's time zone near midnight.

## 8. Cloud drive

```
(title contains 'Resume' or title contains 'CV' or title contains 'Cover') and modifiedTime > 'YYYY-MM-DDT00:00:00Z'
```

Keep file-type words out of the title clause. List duplicates once ("(2 copies)"). Templates and documents named after an AI prompt are not tailored résumés. A plain list document of target companies is `Exploring` evidence.

## 9. Local folder

List the folder (non-recursively first). Company names usually sit in file names (`First_Last_Company_Resume.pdf`, `..._Cover_Letter.pdf`). To learn a role title, read only the first page of a cover letter (`pdftotext -l 1 file.pdf -`) and look for an `RE:` line, or the headline under the name on a résumé. Read only what you need.

While listing, note anything that doesn't belong: another person's résumé, installers, unrelated documents. Mention them; don't move or delete them.

## 10. Application trackers and job-board accounts

Many people log submissions somewhere besides email. Ask where (the interview does) and read it directly:

- **Spreadsheet** (Google Sheets, Excel, Numbers, CSV): read every row. Map their columns (Company, Position, Date applied, Status, Link, Notes) to the schema, keep the posting link when present, and set `evidence = Tracker`. Map status words: Applied/Submitted → Applied; Phone screen/Interviewing → In conversation; Rejected/Declined → Closed (employer); Withdrew/Not interested → Passed; Offer/Accepted → Hired; Saved/Wishlist → Exploring.
- **Notes app or doc** (Notion, OneNote, a doc): treat each listed company as a row; target lists are `Exploring`.
- **Job-board accounts** (LinkedIn "My jobs > Applied", Indeed "My jobs", Wellfound, Handshake) and **applicant-system candidate portals** (Workday, Greenhouse MyGreenhouse): these show status that never arrives by email. Use a browser only if the person asks you to and is signed in; read, never click apply or withdraw.
- Tracker rows often duplicate email rows. That's fine: give them the same company and role and the script merges them, keeping the strongest evidence.

## 11. Résumés and cover letters

- **Local or staged folders**: run `scripts/scan_documents.py` on each location the person shared (it recurses three levels, skips hidden and temporary files, reads at most the first page). Pass `--name-tokens "First Last"` if the person's name isn't in most file names; otherwise it detects and drops their name automatically.
- **Cloud drive**: search titles (section 8) and write `documents.csv` rows from titles and modified dates; open a document only to learn a role title when the file name doesn't make it clear.
- **What to look for**: résumés or letters for companies missing from the tracker (built but never logged, or never sent), several résumé versions with different phone numbers or emails, outdated master résumés still being sent, and files that aren't the person's (another person's résumé, installers). Mention these; never move, rename or delete anything.

## 12. Past chats, notes and pasted lists

Search chats for "resume", "cover letter", "recruiter", "interview", "job description" and company names already found. Chats catch recruiter screens, declined offers and roles that never produced an email. A pasted list or spreadsheet from the person is accepted as-is; ask about stages only if they're missing.

## 13. Pitfalls

- **Capped searches.** "50 results of ~170" means more exist. Narrow the window.
- **Agencies.** Staffing firms re-post client roles. Count them, set `channel = Recruiter`, and report the share that went to agencies.
- **Generic senders.** Some systems send every employer's mail from one address. Don't assume two such emails are the same company.
- **Old wins.** An offer from long ago is history, not a current Hired row, unless it falls inside the agreed date range.
- **Several inboxes.** Confirmations go to whichever address was used to apply; check every inbox the person named.
