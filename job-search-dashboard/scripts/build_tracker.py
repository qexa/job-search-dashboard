#!/usr/bin/env python3
"""Build a job search dashboard from a normalized events file.

Usage:
  python3 build_tracker.py events.csv [--profile profile.json] [--documents documents.csv]
                           [--previous OLD/applications.json] [--out DIR] [--today YYYY-MM-DD]
                           [--stale-days N] [--follow-up-days N] [--cluster-days 14]
                           [--tracks tracks.json] [--title "Job Search Dashboard"]
  python3 build_tracker.py --decode-id 1a23c8a000ab1ac9      # Gmail id -> date

Outputs in DIR: applications.json, applications.csv, documents.json, summary.json, dashboard.html
Standard library only. No network access.
"""
import argparse, csv, datetime as dt, json, os, re, statistics, sys
from collections import Counter, defaultdict

STAGES = ['Applied', 'In conversation', 'Interviewed (stalled)', 'Materials built', 'Exploring',
          'Hired', 'No reply (90+ days)', 'Closed (employer)', 'Passed']
# When several rows describe one application, the earliest stage in this list wins.
PRECEDENCE = ['Hired', 'Closed (employer)', 'Passed', 'In conversation', 'Interviewed (stalled)',
              'Applied', 'No reply (90+ days)', 'Materials built', 'Exploring']
SUBMITTED = {'Applied', 'In conversation', 'Interviewed (stalled)', 'Hired', 'No reply (90+ days)',
             'Closed (employer)', 'Passed'}
RESPONDED = {'In conversation', 'Interviewed (stalled)', 'Hired', 'Closed (employer)', 'Passed'}
INTERVIEWED = {'In conversation', 'Interviewed (stalled)', 'Hired'}
EVIDENCE = ['Email', 'Drive', 'Folder', 'Tracker', 'Notes']
DEFAULT_TRACKS = [
    ['Product & Design', r'product|designer|\bux\b|\bui\b|user research|researcher'],
    ['Security', r'security|cyber|penetration|threat|\bsoc\b|compliance'],
    ['Data & Analytics', r'\bdata\b|analyst|analytics|machine learning|\bml\b|\bai\b|scientist|insights|\bbi\b'],
    ['Engineering & IT', r'engineer|developer|devops|\bsre\b|architect|software|\bit\b|systems|network|cloud|technical'],
    ['Sales & Business Development', r'sales|account executive|business development|\bbdm\b|partner manager|channel|account manager'],
    ['Customer Success & Support', r'customer|success|support|implementation|onboarding|solutions consultant|client'],
    ['Marketing & Communications', r'marketing|content|brand|communications|\bseo\b|social media|copywriter|strategist'],
    ['Operations & Logistics', r'operations|logistics|supply chain|warehouse|supervisor|dispatch|coordinator|project manager|program manager'],
    ['Finance, HR & Admin', r'finance|accountant|accounting|payroll|\bhr\b|people|recruit|admin|office manager'],
    ['Healthcare', r'nurse|clinical|medical|health|pharma|therap'],
    ['Education & Training', r'teacher|instructor|training|curriculum|education|tutor|learning'],
]
AGENCY_HINTS = r'staffing|recruit|search\b|talent|\bvia\b|agency|placement'
CO_STOP = {'inc', 'llc', 'ltd', 'co', 'corp', 'corporation', 'company', 'group', 'the', 'and', 'of', 'holdings',
           'technologies', 'technology', 'solutions', 'systems', 'labs', 'global', 'international', 'via', 'unnamed', 'client'}
HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, '..', 'assets', 'dashboard_template.html')


def decode_gmail_id(hex_id):
    """Gmail message/thread ids carry their timestamp: id >> 20 = epoch milliseconds."""
    return dt.datetime.fromtimestamp((int(hex_id, 16) >> 20) / 1000, dt.timezone.utc).strftime('%Y-%m-%d')


def load_rows(path):
    if path.lower().endswith('.json'):
        data = json.load(open(path, encoding='utf-8'))
        return data['rows'] if isinstance(data, dict) else data
    with open(path, newline='', encoding='utf-8-sig') as f:
        return [dict(r) for r in csv.DictReader(f)]


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:48]


def co_tokens(name):
    return [t for t in re.findall(r'[a-z0-9]+', name.lower()) if t not in CO_STOP and len(t) > 1]


def same_company(a, b):
    ta, tb = co_tokens(a), co_tokens(b)
    if not ta or not tb:
        return False
    return ta[0] == tb[0] or set(ta) <= set(tb) or set(tb) <= set(ta)


def clean(r, i, today):
    def g(k, d=''):
        v = r.get(k)
        return v.strip() if isinstance(v, str) and v.strip() else d
    row = {'id': g('id'), 'date': g('date'), 'company': g('company'), 'role': g('role'),
           'stage': g('stage', 'Applied'), 'evidence': g('evidence', 'Notes'), 'source': g('source', 'manual').lower(),
           'track': g('track'), 'channel': g('channel', 'Unknown'), 'location': g('location', 'Not stated'),
           'resume': g('resume', 'Unknown'), 'cover': g('cover', 'Unknown'), 'notes': g('notes'),
           'first_date': g('first_date'), 'link': g('link')}
    if row['role'] == 'Role not recorded':
        row['role'] = ''
    if not row['link'].startswith('https://'):
        row['link'] = ''
    hist = r.get('history')
    row['history'] = hist if isinstance(hist, list) else []
    problems, warnings = [], []
    try:
        if dt.date.fromisoformat(row['date']) > today:
            warnings.append(f"row {i}: date {row['date']} is after --today")
    except ValueError:
        problems.append(f"row {i}: bad date {row['date']!r} (use YYYY-MM-DD)")
    if not row['company']:
        problems.append(f'row {i}: missing company')
    if row['stage'] not in STAGES:
        problems.append(f"row {i}: unknown stage {row['stage']!r} (allowed: {', '.join(STAGES)})")
    if row['evidence'] not in EVIDENCE:
        problems.append(f"row {i}: unknown evidence {row['evidence']!r} (allowed: {', '.join(EVIDENCE)})")
    return row, problems, warnings


def infer_track(row, tracks):
    if row['track']:
        return row['track']
    text = row['role'].lower()  # role only: company names ("Partners", "Health") cause false matches
    for name, pat in tracks:
        if re.search(pat, text):
            return name
    return 'Not recorded'


def merge(rows, cluster_days):
    """Merge rows describing one application; keep a dated history of every event."""
    linkedin = sorted([r for r in rows if r['source'] == 'linkedin' and not r['id']],
                      key=lambda r: (r['company'].lower(), r['date']))
    li_ids = {id(r) for r in linkedin}
    others = [r for r in rows if id(r) not in li_ids]
    last = {}
    for r in linkedin:
        key, d = r['company'].lower(), dt.date.fromisoformat(r['date'])
        prev = last.get(key)
        r['id'] = prev[0] if prev and (d - prev[1]).days <= cluster_days else f"li-{slug(r['company'])}-{r['date']}"
        last[key] = (r['id'], d)
    by_id, order = {}, []
    for r in others + linkedin:
        if not r['id']:
            r['id'] = f"{slug(r['company'])}--{slug(r['role']) or 'role'}"
        events = r['history'] or [{'date': r['date'], 'stage': r['stage'], 'evidence': r['evidence'], 'note': r['notes']}]
        if r['id'] not in by_id:
            a = dict(r, _notes=[r['notes']] if r['notes'] else [], first_date=r['first_date'] or r['date'], history=list(events))
            by_id[r['id']] = a
            order.append(r['id'])
            continue
        a = by_id[r['id']]
        a['history'] += events
        if PRECEDENCE.index(r['stage']) < PRECEDENCE.index(a['stage']):
            a['stage'] = r['stage']
        if EVIDENCE.index(r['evidence']) < EVIDENCE.index(a['evidence']):
            a['evidence'] = r['evidence']
        for k in ('role', 'track', 'location', 'channel', 'link'):
            if r[k] and a[k] in ('', 'Not stated', 'Unknown'):
                a[k] = r[k]
        for k in ('resume', 'cover'):
            if r[k] == 'Yes':
                a[k] = 'Yes'
            elif r[k] == 'No' and a[k] == 'Unknown':
                a[k] = 'No'
        a['date'] = max(a['date'], r['date'])
        a['first_date'] = min(a['first_date'], r['first_date'] or r['date'])
        if r['notes'] and r['notes'] not in a['_notes']:
            a['_notes'].append(r['notes'])
    out = []
    for i in order:
        a = by_id[i]
        a['notes'] = ' '.join(a.pop('_notes'))
        seen, hist = set(), []
        for e in sorted(a['history'], key=lambda e: e.get('date', '')):
            k = (e.get('date'), e.get('stage'), e.get('note'))
            if k not in seen:
                seen.add(k)
                hist.append(e)
        a['history'] = hist
        out.append(a)
    return out


def pct(n, d):
    return round(100 * n / d) if d else None


def load_documents(path):
    docs = []
    for r in load_rows(path):
        g = lambda *ks: next(((r.get(k) or '').strip() for k in ks if (r.get(k) or '').strip()), '')
        title = g('title')
        dtype = g('type') or ('Cover letter' if re.search(r'cover', title, re.I) else 'Resume')
        link = g('link')
        docs.append({'title': title, 'type': dtype, 'company': g('company_guess', 'target', 'company') or 'General',
                     'role': g('role_guess', 'role'), 'modified': g('modified'), 'where': g('where'),
                     'phones': g('phones'), 'emails': g('emails'),
                     'link': link if link.startswith('https://') else '', 'matched': []})
    return docs


def build(args):
    profile = json.load(open(args.profile, encoding='utf-8')) if args.profile else {}
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    stale_days = args.stale_days or int(profile.get('stale_days') or 90)
    follow_up_days = args.follow_up_days if args.follow_up_days is not None else int(profile.get('follow_up_days', 7) or 0)
    weekly_goal = int(profile.get('weekly_goal') or 0)
    tracks = json.load(open(args.tracks, encoding='utf-8')) if args.tracks else DEFAULT_TRACKS
    excluded = {c.lower() for c in profile.get('exclude_companies', [])}

    raw = []
    if args.previous:  # carry forward the last run so a refresh only needs new events
        for r in load_rows(args.previous):
            r = dict(r)
            if r.get('stage') == 'No reply (90+ days)':
                r['stage'] = 'Applied'  # re-aged below against the new --today
            raw.append(r)
    raw += load_rows(args.events)
    rows, problems, warnings = [], [], []
    for i, r in enumerate(raw, 1):
        c, p, w = clean(r, i, today)
        problems += p
        warnings += w
        if not p and c['company'].lower() not in excluded:
            rows.append(c)
    for label, items in (('Skipped rows with problems', problems), ('Warnings', warnings)):
        if items:
            print(label + ':\n  ' + '\n  '.join(items), file=sys.stderr)

    apps = merge(rows, args.cluster_days)
    docs = load_documents(args.documents) if args.documents else []
    target_words = {w for t in profile.get('target_roles', []) for w in re.findall(r'[a-z]{4,}', t.lower())} - {'role', 'roles', 'with', 'jobs'}
    cutoff = today - dt.timedelta(days=stale_days)
    for a in apps:
        a['track'] = infer_track(a, tracks)
        a['role'] = a['role'] or 'Role not recorded'
        last_d = dt.date.fromisoformat(a['date'])
        if a['stage'] == 'Applied' and last_d < cutoff:
            a['stage'] = 'No reply (90+ days)'  # label is fixed; the cutoff is --stale-days / profile
        if a['channel'] == 'Unknown' and re.search(AGENCY_HINTS, a['company'].lower()):
            a['channel'] = 'Recruiter'
        a['age_days'] = (today - last_d).days
        a['month'] = a['date'][:7]
        sub = [e for e in a['history'] if e.get('stage') in SUBMITTED]
        resp = [e for e in a['history'] if e.get('stage') in RESPONDED]
        a['submitted_date'] = sub[0]['date'] if sub else ''
        a['first_response_days'] = ((dt.date.fromisoformat(resp[0]['date']) - dt.date.fromisoformat(a['submitted_date'])).days
                                    if sub and resp and resp[0]['date'] >= a['submitted_date'] else None)
        a['on_target'] = (None if not target_words or a['role'] == 'Role not recorded'
                          else any(w in a['role'].lower() for w in target_words))
        a['docs'] = []
        for d in docs:
            if d['company'] != 'General' and same_company(d['company'], a['company']):
                a['docs'].append(d['title'])
                d['matched'].append(a['company'])
                if d['type'] == 'Resume':
                    a['resume'] = 'Yes'
                elif d['type'] == 'Cover letter':
                    a['cover'] = 'Yes'
        a['attention'] = ''
        if a['stage'] == 'Applied' and follow_up_days and follow_up_days <= a['age_days'] <= follow_up_days * 3:
            a['attention'] = 'Follow up'
        elif a['stage'] == 'Materials built':
            a['attention'] = 'Submit or drop'
        elif a['stage'] == 'In conversation' and a['age_days'] > 14:
            a['attention'] = 'Nudge recruiter'
    apps.sort(key=lambda a: (STAGES.index(a['stage']), a['age_days']))

    # documents with a company but no matching application = built but never logged
    for d in docs:
        d['status'] = 'Linked' if d['matched'] else ('General' if d['company'] == 'General' else 'No application found')

    sc = Counter(a['stage'] for a in apps)
    n = lambda s: sc.get(s, 0)
    submitted = [a for a in apps if a['stage'] in SUBMITTED]
    responded = [a for a in submitted if a['stage'] in RESPONDED]
    interviewed = [a for a in submitted if a['stage'] in INTERVIEWED]
    by_channel = {}
    for ch in sorted({a['channel'] for a in submitted}):
        grp = [a for a in submitted if a['channel'] == ch]
        r_, i_ = sum(a['stage'] in RESPONDED for a in grp), sum(a['stage'] in INTERVIEWED for a in grp)
        by_channel[ch] = {'submitted': len(grp), 'responded': r_, 'interviewed': i_,
                          'response_rate': pct(r_, len(grp)), 'interview_rate': pct(i_, len(grp))}
    # weekly pace: last 12 ISO weeks ending this week, by submission date
    monday = today - dt.timedelta(days=today.weekday())
    weeks = [(monday - dt.timedelta(weeks=k)) for k in range(11, -1, -1)]
    wk_count = Counter()
    for a in submitted:
        if a['submitted_date']:
            d = dt.date.fromisoformat(a['submitted_date'])
            wk_count[(d - dt.timedelta(days=d.weekday())).isoformat()] += 1
    weekly = [{'week': w.isoformat(), 'submitted': wk_count.get(w.isoformat(), 0)} for w in weeks]
    resp_days = [a['first_response_days'] for a in apps if a['first_response_days'] is not None]
    tailored = [a for a in submitted if a['resume'] == 'Yes' or a['cover'] == 'Yes']
    untailored = [a for a in submitted if not (a['resume'] == 'Yes' or a['cover'] == 'Yes')]
    phone_sets = Counter(d['phones'] for d in docs if d['phones'])
    email_sets = Counter(d['emails'] for d in docs if d['emails'])
    on_t = [a for a in apps if a['on_target'] is not None]

    summary = {
        'generated_for': today.isoformat(), 'stale_cutoff': cutoff.isoformat(),
        'stale_days': stale_days, 'follow_up_days': follow_up_days, 'weekly_goal': weekly_goal,
        'total': len(apps), 'applied_waiting': n('Applied'),
        'applied_waiting_email_confirmed': sum(a['stage'] == 'Applied' and a['evidence'] == 'Email' for a in apps),
        'in_conversation': n('In conversation'), 'interviewed_stalled': n('Interviewed (stalled)'),
        'materials_built_not_sent': n('Materials built'), 'exploring': n('Exploring'), 'hired': n('Hired'),
        'no_reply': n('No reply (90+ days)'), 'declined_by_employer': n('Closed (employer)'), 'passed': n('Passed'),
        'submitted': len(submitted), 'responded': len(responded), 'interviewed': len(interviewed),
        'response_rate_pct': pct(len(responded), len(submitted)),
        'interview_rate_pct': pct(len(interviewed), len(submitted)),
        'median_days_to_response': statistics.median(resp_days) if resp_days else None,
        'funnel': [['Submitted', len(submitted)], ['Got a reply', len(responded)], ['Interviewed', len(interviewed)], ['Hired', n('Hired')]],
        'tailored': {'with_docs': len(tailored), 'without_docs': len(untailored),
                     'with_docs_response_rate': pct(sum(a['stage'] in RESPONDED for a in tailored), len(tailored)),
                     'without_docs_response_rate': pct(sum(a['stage'] in RESPONDED for a in untailored), len(untailored))},
        'on_target': {'checked': len(on_t), 'on': sum(a['on_target'] for a in on_t)},
        'notes_only_rows': sum(a['evidence'] == 'Notes' for a in apps),
        'needs_attention': dict(Counter(a['attention'] for a in apps if a['attention'])),
        'by_stage': {s: n(s) for s in STAGES if n(s)},
        'by_track': dict(Counter(a['track'] for a in apps).most_common()),
        'by_month': dict(sorted(Counter(a['month'] for a in apps).items())),
        'by_channel': by_channel, 'weekly': weekly,
        'this_week': weekly[-1]['submitted'] if weekly else 0,
        'by_evidence': dict(Counter(a['evidence'] for a in apps).most_common()),
        'date_range': [min((a['first_date'] for a in apps), default=''), max((a['date'] for a in apps), default='')],
        'documents': {'total': len(docs), 'resumes': sum(d['type'] == 'Resume' for d in docs),
                      'cover_letters': sum(d['type'] == 'Cover letter' for d in docs),
                      'unlinked': sum(d['status'] == 'No application found' for d in docs),
                      'other': sum(d['type'] == 'Other' for d in docs),
                      'distinct_phones': len(phone_sets), 'distinct_emails': len(email_sets),
                      'phone_sets': dict(phone_sets.most_common()), 'email_sets': dict(email_sets.most_common())},
        'skipped_rows': len(problems), 'warnings': len(warnings),
    }
    os.makedirs(args.out, exist_ok=True)
    cols = ['id', 'date', 'first_date', 'submitted_date', 'company', 'role', 'stage', 'attention', 'track', 'location',
            'channel', 'evidence', 'resume', 'cover', 'first_response_days', 'on_target', 'notes', 'age_days', 'month', 'source', 'link']
    json.dump({'rows': apps}, open(os.path.join(args.out, 'applications.json'), 'w', encoding='utf-8'), indent=1)
    json.dump({'rows': docs}, open(os.path.join(args.out, 'documents.json'), 'w', encoding='utf-8'), indent=1)
    with open(os.path.join(args.out, 'applications.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
        w.writeheader()
        w.writerows(apps)
    json.dump(summary, open(os.path.join(args.out, 'summary.json'), 'w', encoding='utf-8'), indent=1)
    safe_profile = {k: profile.get(k) for k in ('display_name', 'target_roles', 'locations', 'search_start', 'goal',
                                                 'weekly_goal', 'channels', 'stale_days', 'follow_up_days', 'refresh',
                                                 'application_stores', 'resume_locations', 'cover_letter_locations',
                                                 'inboxes', 'updated') if profile.get(k) not in (None, '', [])}
    payload = json.dumps({'title': args.title, 'summary': summary, 'apps': apps, 'docs': docs,
                          'profile': safe_profile, 'stages': STAGES})
    payload = payload.replace('</', '<\\/')  # data can never close the <script> tag
    title = args.title.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    html = open(TEMPLATE, encoding='utf-8').read().replace('/*__DATA__*/null', payload).replace('__TITLE__', title)
    open(os.path.join(args.out, 'dashboard.html'), 'w', encoding='utf-8').write(html)
    keys = ('generated_for', 'total', 'applied_waiting', 'in_conversation', 'materials_built_not_sent', 'no_reply',
            'declined_by_employer', 'response_rate_pct', 'interview_rate_pct', 'median_days_to_response',
            'this_week', 'weekly_goal', 'needs_attention', 'skipped_rows')
    out = {k: summary[k] for k in keys}
    out['documents'] = {k: summary['documents'][k] for k in ('total', 'resumes', 'cover_letters', 'unlinked', 'distinct_phones', 'distinct_emails')}
    print(json.dumps(out, indent=1))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('events', nargs='?', help='CSV or JSON events file')
    p.add_argument('--profile', help='profile.json from the onboarding interview')
    p.add_argument('--documents', '--resumes', dest='documents', help='documents.csv from scan_documents.py (or a résumé library file)')
    p.add_argument('--previous', help='applications.json from an earlier run, to merge with new events')
    p.add_argument('--out', default='dashboard')
    p.add_argument('--today', help='date to measure ages from (default: system date)')
    p.add_argument('--stale-days', type=int, help='default: profile, else 90')
    p.add_argument('--follow-up-days', type=int, help='default: profile, else 7 (0 turns follow-up flags off)')
    p.add_argument('--cluster-days', type=int, default=14)
    p.add_argument('--tracks', help='JSON list of [name, regex] role families to use instead of the defaults')
    p.add_argument('--title', default='Job Search Dashboard')
    p.add_argument('--decode-id', nargs='+', metavar='HEX')
    a = p.parse_args()
    if a.decode_id:
        for h in a.decode_id:
            print(h, decode_gmail_id(h))
        return
    if not a.events:
        p.error('an events file is required (copy assets/events_template.csv to start one)')
    build(a)


if __name__ == '__main__':
    main()
