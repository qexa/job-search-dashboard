#!/usr/bin/env python3
"""Inventory résumés and cover letters in one or more folders (or a list of files).

Usage:
  python3 scan_documents.py FOLDER_OR_FILE [...] [--where "Local folder"] [--out documents.csv]
                            [--max-depth 3] [--name-tokens "first last"]

For each document it records: type (Resume / Cover letter / Other), a company guess, a role guess,
the modified date and masked contact details (for consistency checks only). It reads at most the
first page or first ~3,000 characters of each file. Standard library only; uses `pdftotext` or the
`pypdf` package for PDFs when available, otherwise falls back to the file name.

Contact details are never written in full: phones keep the last 4 digits, emails keep the first
letter and the domain. This is enough to spot "two different phone numbers across résumés"
without copying anyone's details into the dashboard.
"""
import argparse, collections, csv, datetime as dt, os, re, shutil, subprocess, sys, zipfile

DOC_EXT = {'.pdf', '.docx', '.txt', '.md', '.rtf', '.odt'}
COVER_WORDS = re.compile(r'cover[\s_-]*letter|\bcl\b|letter[\s_-]*of[\s_-]*interest|motivation', re.I)
RESUME_WORDS = re.compile(r'r[eé]sum[eé]|\bcv\b|curriculum', re.I)
NOISE = re.compile(r'(?i)\b(r[eé]sum[eé]s?|cv|cover|letter|final|draft|copy|updated?|new|v\d+|version|\d{1,2}[-_.]\d{1,2}[-_.]\d{2,4}|\d{4}|\d{1,2}|pdf|docx?|of|the|and|for|my|job|application|tailored|master|general)\b')
PHONE = re.compile(r'(?:\+?\d{1,2}[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}')
EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
ROLE_PATTERNS = [re.compile(p, re.I) for p in (
    r'^\s*re:\s*(.{3,80})$',
    r'(?:position|role|opening)\s+(?:of|as|for)\s+(?:an?\s+|the\s+)?([A-Z][\w&/,\- ]{3,70}?)(?:\s+(?:at|with|position|role)\b|[.,])',
    r'apply(?:ing)?\s+for\s+(?:the\s+|an?\s+)?([A-Z][\w&/,\- ]{3,70}?)\s+(?:role|position|opening)')]


def read_text(path, limit=3000):
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext == '.pdf':
            if shutil.which('pdftotext'):
                out = subprocess.run(['pdftotext', '-l', '1', '-layout', path, '-'], capture_output=True, timeout=20)
                return out.stdout.decode('utf-8', 'ignore')[:limit]
            try:
                from pypdf import PdfReader  # optional
                return (PdfReader(path).pages[0].extract_text() or '')[:limit]
            except Exception:
                return ''
        if ext in ('.docx', '.odt'):
            member = 'word/document.xml' if ext == '.docx' else 'content.xml'
            with zipfile.ZipFile(path) as z:
                xml = z.read(member).decode('utf-8', 'ignore')
            xml = re.sub(r'</w:p>|</text:p>', '\n', xml)
            return re.sub(r'<[^>]+>', '', xml)[:limit]
        if ext in ('.txt', '.md', '.rtf'):
            return open(path, encoding='utf-8', errors='ignore').read(limit)
    except Exception:
        return ''
    return ''


def mask_phone(p):
    digits = re.sub(r'\D', '', p)
    return '•••-' + digits[-4:] if len(digits) >= 10 else ''


def mask_email(e):
    user, _, dom = e.partition('@')
    return f'{user[:1]}•••@{dom.lower()}'


def classify(name, text):
    if COVER_WORDS.search(name):
        return 'Cover letter'
    if RESUME_WORDS.search(name):
        return 'Resume'
    head = text[:1500].lower()
    if re.search(r'\bdear\b|sincerely|hiring (team|manager)', head):
        return 'Cover letter'
    if re.search(r'experience|education|skills|summary', head):
        return 'Resume'
    return 'Other'


def guess_role(doc_type, text):
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    for line in lines[:40]:
        for pat in ROLE_PATTERNS:
            m = pat.search(line)
            if m:
                return re.sub(r'\s+', ' ', m.group(1)).strip(' .,:-').title()[:80]
    if doc_type == 'Resume' and len(lines) > 1:
        # a headline under the name, e.g. "Product Manager | Payments | Growth"
        cand = lines[1]
        if len(cand) < 90 and not EMAIL.search(cand) and not PHONE.search(cand):
            return cand.split('|')[0].strip()[:80]
    return ''


def walk(paths, max_depth):
    for p in paths:
        p = os.path.abspath(os.path.expanduser(p))
        if os.path.isfile(p):
            yield p
            continue
        base_depth = p.rstrip(os.sep).count(os.sep)
        for root, dirs, files in os.walk(p):
            if root.count(os.sep) - base_depth >= max_depth:
                dirs[:] = []
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            for f in files:
                if os.path.splitext(f)[1].lower() in DOC_EXT and not f.startswith(('~$', '.')):
                    yield os.path.join(root, f)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('paths', nargs='+')
    ap.add_argument('--where', default='Local folder')
    ap.add_argument('--out', default='documents.csv')
    ap.add_argument('--max-depth', type=int, default=3)
    ap.add_argument('--name-tokens', default='', help="the person's name words, removed from company guesses")
    a = ap.parse_args()

    files = sorted(set(walk(a.paths, a.max_depth)))
    stems = [re.findall(r'[A-Za-z]{2,}', os.path.splitext(os.path.basename(f))[0].lower()) for f in files]
    # words in most file names are almost always the person's own name: drop them from company guesses
    freq = collections.Counter(w for s in stems for w in set(s))
    common = {w for w, c in freq.items() if len(files) >= 4 and c / len(files) >= 0.6}
    common |= set(a.name_tokens.lower().split())

    rows = []
    for f, words in zip(files, stems):
        name = os.path.basename(f)
        text = read_text(f)
        doc_type = classify(name, text)
        stem = os.path.splitext(name)[0].replace('_', ' ').replace('-', ' ')
        cleaned = NOISE.sub(' ', stem)
        company = ' '.join(w for w in cleaned.split() if w.lower() not in common).strip()
        phones = sorted({mask_phone(p) for p in PHONE.findall(text[:1500]) if mask_phone(p)})
        emails = sorted({mask_email(e) for e in EMAIL.findall(text[:1500])})
        rows.append({
            'title': name, 'type': doc_type, 'company_guess': company or 'General',
            'role_guess': guess_role(doc_type, text),
            'modified': dt.datetime.fromtimestamp(os.path.getmtime(f)).strftime('%Y-%m-%d'),
            'where': a.where, 'path': os.path.relpath(f, os.path.commonpath([os.path.dirname(x) for x in files]) if files else '.'),
            'phones': ' '.join(phones), 'emails': ' '.join(emails),
            'text_found': 'yes' if text.strip() else 'no', 'link': ''})

    cols = list(rows[0].keys()) if rows else ['title']
    with open(a.out, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    types = collections.Counter(r['type'] for r in rows)
    phone_sets = collections.Counter(r['phones'] for r in rows if r['phones'])
    email_sets = collections.Counter(r['emails'] for r in rows if r['emails'])
    print(f"{len(rows)} documents: " + ', '.join(f'{v} {k}' for k, v in types.items()))
    if len(phone_sets) > 1:
        print('Different phone numbers across documents: ' + '; '.join(f'{k} in {v} files' for k, v in phone_sets.most_common()))
    if len(email_sets) > 1:
        print('Different emails across documents: ' + '; '.join(f'{k} in {v} files' for k, v in email_sets.most_common()))
    others = [r['title'] for r in rows if r['type'] == 'Other']
    if others:
        print('Not clearly a résumé or cover letter: ' + ', '.join(others[:15]))
    print(f'Wrote {a.out}')


if __name__ == '__main__':
    main()
