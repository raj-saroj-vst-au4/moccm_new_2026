#!/usr/bin/env python3
"""Local-only diagnostics; never prints access tokens, recipient addresses or form bodies."""
import argparse, json, os, sqlite3, subprocess, uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OFFICE='office.ccm@iitb.ac.in'

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['status','test-office','retry-office']);p.add_argument('reference',nargs='?');a=p.parse_args()
    cfg_path=Path.home()/'.config/moccm-background/settings.json'; cfg=json.loads(cfg_path.read_text()) if cfg_path.exists() else {}
    if cfg and Path(cfg['root']).resolve()!=ROOT: p.error('Background service points to another website directory.')
    data=Path(cfg.get('data',os.getenv('MOCCM_DATA_DIR',str(Path.home()/'.local/share/moccm-portal')))).expanduser().resolve()
    if ROOT==data or ROOT in data.parents: p.error('Private database must be outside website root.')
    path=data/'portal.sqlite3'
    print('Database:',path); print('Mail service configured:',bool(cfg.get('mail',{}).get('MOCCM_SMTP_TOKEN')))
    try: subprocess.run(['systemctl','--user','is-active','moccm-mail.service'],check=False)
    except OSError: print('systemctl unavailable')
    default=Path(os.getenv('MOCCM_DATA_DIR',str(Path.home()/'.local/share/moccm-portal'))).expanduser().resolve()
    if default!=data: print('WARNING: shell Flask data directory differs from service. Start Flask with MOCCM_DATA_DIR='+str(data))
    if not path.exists():p.error('Database missing; start Flask first.')
    con=sqlite3.connect(path.as_uri()+'?mode=rw',uri=True,timeout=5)
    with con:
        if a.command=='test-office':
            ref='MOCCM-TEST-'+uuid.uuid4().hex[:12].upper(); con.execute('INSERT INTO outbox(submission_id,recipient,subject,body,reply_to) VALUES(?,?,?,?,?)',(ref,OFFICE,'MOCCM office delivery test | '+ref,'This is a synthetic office notification test. No applicant data. Reference: '+ref,OFFICE)); print('Queued test:',ref)
        elif a.command=='retry-office':
            if not a.reference: p.error('Specify one submission reference from status.')
            n=con.execute("UPDATE outbox SET status='pending',attempts=0,next_attempt=0,error=NULL WHERE submission_id=? AND recipient=? AND subject LIKE 'New %' AND status IN ('pending','failed')",(a.reference,OFFICE)).rowcount; print('Requeued unsent office jobs:',n,'(accepted jobs never replayed automatically).')
        else:
            have_trace=con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='mail_delivery'").fetchone()
            print('Recent jobs (SMTP accepted is not proof of inbox delivery):')
            q="SELECT o.id,o.submission_id,CASE WHEN lower(o.recipient)=? AND (o.subject LIKE 'New %' OR o.subject LIKE 'MOCCM office delivery test%') THEN 'office' ELSE 'applicant' END,o.status,o.attempts,o.error"+(',d.checked_at,d.smtp_code,d.result' if have_trace else '')+' FROM outbox o'+(' LEFT JOIN mail_delivery d ON d.job_id=o.id' if have_trace else '')+' ORDER BY o.id DESC LIMIT 24'
            for row in con.execute(q,(OFFICE,)): print(*[x if x is not None else '-' for x in row],sep=' | ')
            print('Submission count:',con.execute('SELECT count(*) FROM submissions').fetchone()[0])
    con.close()
if __name__=='__main__':main()
