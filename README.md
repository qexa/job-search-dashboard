# Job Search Dashboard — a Claude skill

A free, open Claude skill that interviews a job seeker, then builds a private, evidence-backed job search dashboard from their own email, folders, application trackers, résumés and cover letters.

![Overview tab](docs/g_overview.png)

## What it does

1. **Onboarding interview.** Four short rounds of multiple-choice questions (about 3 minutes) build a profile: target roles, locations, weekly goal, where applications, résumés and cover letters are kept.
2. **Reads five sources** (read-only): email confirmations, declines and interview invites; shared folders; application trackers; résumés; cover letters.
3. **Builds a six-tab dashboard** as a single offline HTML file:
   - **Overview** – headline numbers, weekly goal progress, needs-attention list, funnel
   - **Pipeline** – board with a card per opportunity
   - **Applications** – filterable table with a detail panel and full history
   - **Résumés & cover letters** – document library, tailoring and consistency checks
   - **Insights** – weekly pace, reply rate by channel, role types, response speed
   - **Profile** – interview answers and plain-language definitions

Try it with made-up data: download [`docs/Sample_Job_Search_Dashboard.html`](docs/Sample_Job_Search_Dashboard.html) and open it in a browser.

## Install

**Claude (web, desktop, mobile)**
1. Download [`dist/job-search-dashboard.zip`](dist/job-search-dashboard.zip).
2. Turn on *Settings → Capabilities → Code execution and file creation*.
3. Go to *Customize → Skills → + → Create skill → Upload a skill* and choose the zip.

**Claude Code**
```bash
git clone https://github.com/qexa/job-search-dashboard.git
cp -r job-search-dashboard/job-search-dashboard ~/.claude/skills/
```

Connect Gmail or Outlook and Google Drive (or share local folders) for the best results.

## Use

Say something like *"Build my job search dashboard"*. Claude runs the interview, gathers the evidence, and returns the dashboard plus a short report. Say *"refresh my job search dashboard"* later to update it.

The full step-by-step guide is in [`docs/Job_Search_Dashboard_Skill_Guide.pdf`](docs/Job_Search_Dashboard_Skill_Guide.pdf).

## Privacy

- Read-only: the skill never sends, labels, deletes or edits email or files.
- Everything stays in your Claude session; the dashboard is a local file.
- Contact details are masked (e.g. `•••-1234`); no salaries or contact info are stored in the profile.

## Requirements

Python 3.8+ (standard library only). Optional: `pdftotext` or `pypdf` for PDF résumés.

## License

MIT — see [LICENSE](LICENSE).
