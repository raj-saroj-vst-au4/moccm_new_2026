#!/usr/bin/env python3
"""Local-only status: counts, never emails, credentials or applicant data."""
import os
from pathlib import Path
import re, sqlite3
ROOT=Path(__file__).resolve().parent
path=Path(os.getenv('MOCCM_DATA_DIR',str(Path.home()/'.local/share/moccm-portal'))).expanduser().resolve()/'portal.sqlite3'
print('V4 Flask extension:', 'installed' if 'install_moccm_portal(app)' in (ROOT/'app.py').read_text() else 'MISSING')
for rel in ('people.html','_src/pages/people.html'):
    s=(ROOT/rel).read_text();print(rel,':',len(re.findall(r'class="portal-faculty-links"',s)),'profile link groups')
print('Private database:',path)
print('SMTP enabled in this shell:',os.getenv('MOCCM_SMTP_ENABLED')=='1')
print('SMTP login configured in this shell:',bool(os.getenv('MOCCM_SMTP_USERNAME')))
print('SMTP token configured in this shell:',bool(os.getenv('MOCCM_SMTP_TOKEN')))
print('Quote source URL configured in this shell:',bool(os.getenv('MOCCM_QUOTE_URL')))
if not path.is_file(): print('Database not initialized. Start Flask or run python moccm_portal.py init.');raise SystemExit(0)
with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as c:
    print('Submissions by type:',dict(c.execute('SELECT kind,count(*) FROM submissions GROUP BY kind')))
    print('Email jobs by status:',dict(c.execute('SELECT status,count(*) FROM outbox GROUP BY status')))
    print('Cached quotes:',c.execute('SELECT count(*) FROM quotes').fetchone()[0])
print('Note: shell flags do not prove worker running or SMTP delivery. Sent means accepted by SMTP, not inbox delivery.')
