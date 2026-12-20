"""Additive Flask extension: private SQLite submissions, email outbox, quote cache."""
import argparse, csv, json, math, os, re, smtplib, sqlite3, ssl, time, uuid, urllib.request
from contextlib import contextmanager
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
DATA = Path(os.getenv('MOCCM_DATA_DIR', str(Path.home()/'.local/share/moccm-portal'))).expanduser().resolve()
OFFICE = 'office.ccm@iitb.ac.in'
PROJECTS = {'open':'Independent proposal','impact-investing':'Explainable Indic Principles Based Impact Investing Framework','agentic-ai':'Agentic AI Approach to Mutual Funds in India'}
IDS = {'nifty50','sensex','banknifty','indiavix','giftnifty','niftynext50'}
SCHEMA = '''CREATE TABLE IF NOT EXISTS submissions(id TEXT PRIMARY KEY, kind TEXT NOT NULL, created TEXT NOT NULL, ip TEXT, payload TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS submission_rate ON submissions(ip, created);
CREATE TABLE IF NOT EXISTS outbox(id INTEGER PRIMARY KEY, submission_id TEXT, recipient TEXT, subject TEXT, body TEXT, reply_to TEXT, status TEXT DEFAULT 'pending', attempts INTEGER DEFAULT 0, next_attempt REAL DEFAULT 0, error TEXT);
CREATE INDEX IF NOT EXISTS outbox_pending ON outbox(status,next_attempt);
CREATE TABLE IF NOT EXISTS quotes(id TEXT PRIMARY KEY, value REAL, change_pct REAL, quote_type TEXT, as_of TEXT, source TEXT, received TEXT);'''

def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
@contextmanager
def db():
    DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
    con=sqlite3.connect(DATA/'portal.sqlite3', timeout=5)
    con.row_factory=sqlite3.Row
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback(); raise
    finally: con.close()

def init():
    if DATA == ROOT or ROOT in DATA.parents: raise RuntimeError('MOCCM_DATA_DIR must be outside the public website root')
    with db() as c:
        c.execute('PRAGMA journal_mode=WAL'); c.executescript(SCHEMA)
    os.chmod(DATA/'portal.sqlite3',0o600)

FORMS = {
 'contact': ('full_name email message', {'full_name':150,'email':254,'phone_number':30,'organization':200,'message':10000}),
 'account': ('full_name email department designation purpose', {'full_name':150,'email':254,'department':200,'designation':200,'purpose':10000}),
 'registration': ('name email phone organisation', {'name':150,'email':254,'phone':30,'organisation':200,'designation':200}),
 'proposal': ('full_name email institution program project title abstract methodology consent', {'full_name':150,'email':254,'institution':200,'program':100,'project':40,'title':250,'abstract':10000,'methodology':10000,'skills':2000,'faculty':200,'consent':10})}
ROUTES={'/contact.html':'contact','/account_request.html':'account','/account-request.html':'account','/account-request':'account','/symposium-registration.php':'registration','/api/proposals':'proposal'}

def validate(kind, form):
    required, limits=FORMS[kind]; data={k:form.get(k,'').strip() for k in limits}
    if any(not data[k] for k in required.split()) or any(len(v)>limits[k] for k,v in data.items()): raise ValueError('Please complete all required fields within their limits.')
    if not re.fullmatch(r'[^\s@\r\n]+@[^\s@\r\n]+\.[^\s@\r\n]+',data['email']): raise ValueError('Enter a valid email address.')
    if kind=='account' and not data['email'].lower().endswith('@iitb.ac.in'): raise ValueError('Use an IIT Bombay email address.')
    if kind=='proposal' and (data['project'] not in PROJECTS or data['consent']!='yes'): raise ValueError('Select a project and consent to processing.')
    if kind=='registration': data['event']='From Savings to Security: Rethinking India’s Pension System — 15 January 2027'
    return data

def save(kind,data,ip):
    ref='MOCCM-'+uuid.uuid4().hex[:12].upper(); created=now()
    name=data.get('full_name',data.get('name','Participant'))
    labels={'contact':'General enquiry','account':'Faculty account request','registration':'Symposium registration','proposal':'Student research proposal'}
    label=labels[kind]
    summary='\n'.join(f'{k.replace("_"," ").title()}: {v}' for k,v in data.items() if k!='consent')
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        count=c.execute("SELECT count(*) FROM submissions WHERE ip=? AND created>=?",(ip,datetime.fromtimestamp(time.time()-600,timezone.utc).isoformat(timespec='seconds'))).fetchone()[0]
        if count>=12: raise ValueError('Too many submissions. Please try again later.')
        c.execute('INSERT INTO submissions VALUES(?,?,?,?,?)',(ref,kind,created,ip,json.dumps(data,ensure_ascii=False)))
        messages=[(OFFICE,f'New {label} | {ref}',f'Reference: {ref}\nReceived: {created}\n\n{summary}',data['email']),
                  (data['email'],f'MOCCM acknowledgement | {ref}',f'Dear {name},\n\nYour {label.lower()} has been received by MOCCM, IIT Bombay.\nReference: {ref}\nThis acknowledgement is not an approval, offer, or confirmed registration.\nFor assistance: {OFFICE}\n\nAutomated message — MOCCM, IIT Bombay.',OFFICE)]
        c.executemany('INSERT INTO outbox(submission_id,recipient,subject,body,reply_to) VALUES(?,?,?,?,?)',[(ref,*m) for m in messages])
    return ref

def install(app):
    from flask import request, jsonify, redirect, send_from_directory, abort
    init()
    app.config['MAX_CONTENT_LENGTH']=512*1024
    @app.before_request
    def portal_forms():
        if '..' in request.path.split('/') or '\\' in request.path: abort(404)
        if request.method!='POST' or request.path not in ROUTES: return None
        kind=ROUTES[request.path]
        origin=request.headers.get('Origin') or request.headers.get('Referer','')
        expected=os.getenv('MOCCM_PUBLIC_ORIGIN', request.host_url).rstrip('/')
        if not origin or (urlsplit(origin).scheme,urlsplit(origin).netloc)!=(urlsplit(expected).scheme,urlsplit(expected).netloc): abort(403)
        try:
            if request.form.get('website'): raise ValueError('Invalid submission.')
            data=validate(kind,request.form); ref=save(kind,data,request.remote_addr or 'unknown')
        except ValueError as e:
            if kind=='proposal': return jsonify(error=str(e)),400
            return redirect({'contact':'/contact.html?error=1','account':'/account_request.html?error=1','registration':'/pensions-symposium-2027.html?error=1#registration'}[kind],303)
        except sqlite3.Error:
            app.logger.exception('Submission storage failed')
            return jsonify(error='Could not save submission. Please try again.'),503
        if kind=='proposal': return jsonify(reference=ref,message='Proposal saved for review. This is not an offer or approval.'),201
        # Existing pages interpret sent=1 as received; email is queued, not yet delivered.
        return redirect({'contact':'/contact.html?sent=1','account':'/account_request.html?sent=1','registration':'/pensions-symposium-2027.html?registered=1#registration'}[kind],303)
    for page in ('project-impact-investing.html','project-agentic-ai.html','student-proposals.html','market-pulse.html'):
        app.add_url_rule('/'+page,endpoint='portal_'+page,view_func=lambda page=page:send_from_directory(ROOT,page))
    @app.get('/api/market-quotes')
    def market_quotes():
        with db() as c: rows=c.execute('SELECT * FROM quotes ORDER BY id').fetchall()
        response=jsonify(quotes=[{'id':r['id'],'value':r['value'],'changePercent':r['change_pct'],'type':r['quote_type'],'asOf':r['as_of'],'source':r['source']} for r in rows],enabled=bool(rows))
        response.headers['Cache-Control']='no-store'; return response

def ingest(doc):
    # Only use a source with explicit permission to cache and publicly display quotes.
    source=str(doc.get('source','')).strip(); items=doc.get('quotes')
    if not source or len(source)>120 or not isinstance(items,list) or not items or len(items)>6: raise ValueError('Invalid quote document')
    seen=set(); rows=[]
    for q in items:
        ident=q['id'];
        if isinstance(q['value'],bool) or isinstance(q['changePercent'],bool): raise ValueError('Invalid quote')
        value=float(q['value']); change=float(q['changePercent']); typ=q['type']; stamp=datetime.fromisoformat(q['asOf'].replace('Z','+00:00'))
        if ident not in IDS or ident in seen or not math.isfinite(value) or value<=0 or not math.isfinite(change) or typ not in ('Realtime','Delayed','Closing') or stamp.tzinfo is None or stamp.timestamp()>time.time()+60: raise ValueError('Invalid quote')
        seen.add(ident); rows.append((ident,value,change,typ,stamp.astimezone(timezone.utc).isoformat(),source,now()))
    with db() as c:
        c.executemany('INSERT INTO quotes VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET value=excluded.value, change_pct=excluded.change_pct, quote_type=excluded.quote_type, as_of=excluded.as_of, source=excluded.source, received=excluded.received WHERE excluded.as_of>=quotes.as_of',rows)

def fetch_quotes():
    url=os.environ['MOCCM_QUOTE_URL']; token=os.getenv('MOCCM_QUOTE_TOKEN','')
    if urlsplit(url).scheme!='https': raise ValueError('Feed URL must be HTTPS')
    req=urllib.request.Request(url,headers={'Accept':'application/json',**({'Authorization':'Bearer '+token} if token else {})})
    with urllib.request.urlopen(req,timeout=8) as resp:
        raw=resp.read(128*1024+1)
        if len(raw)>128*1024: raise ValueError('Feed too large')
        ingest(json.loads(raw))

def send_pending():
    from moccm_mail_delivery import deliver
    return deliver(db)

def main():
    p=argparse.ArgumentParser(); p.add_argument('command',choices=['init','submissions','outbox','export','worker','quotes-worker','ingest','clear-quotes','retry-failed']); p.add_argument('file',nargs='?'); a=p.parse_args(); init()
    if a.command=='init': print(DATA)
    elif a.command in ('submissions','outbox'):
        with db() as c:
            for r in c.execute('SELECT * FROM '+a.command+' ORDER BY rowid DESC'): print(json.dumps(dict(r),ensure_ascii=False))
    elif a.command=='export':
        if not a.file: p.error('export requires a destination CSV path')
        dest=Path(a.file).expanduser().resolve()
        if dest==ROOT or ROOT in dest.parents: p.error('Export outside public website root')
        def safe(v):
            s=str(v); return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s
        with db() as c, os.fdopen(os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w',encoding='utf-8-sig',newline='') as f:
            records=[dict(r) for r in c.execute('SELECT id,kind,created,payload FROM submissions')]; decoded=[{**{k:r[k] for k in ('id','kind','created')},**json.loads(r['payload'])} for r in records]; cols=['id','kind','created']+sorted({k for r in decoded for k in r}-{'id','kind','created'}); w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows({k:safe(v) for k,v in r.items()} for r in decoded)
    elif a.command=='ingest':
        if not a.file: p.error('ingest requires an authorised JSON file')
        ingest(json.loads(Path(a.file).read_text()))
    elif a.command=='clear-quotes':
        with db() as c: c.execute('DELETE FROM quotes')
    elif a.command=='retry-failed':
        with db() as c: c.execute("UPDATE outbox SET status='pending',attempts=0,next_attempt=0 WHERE status='failed'")
    elif a.command in ('worker','quotes-worker'):
        if a.command=='worker' and os.getenv('MOCCM_SMTP_ENABLED')!='1': p.error('Set MOCCM_SMTP_ENABLED=1 only after SMTP authorisation')
        if a.command=='quotes-worker' and not os.getenv('MOCCM_QUOTE_URL'): p.error('Authorised feed URL is required')
        interval=1 if a.command=='worker' else max(10,int(os.getenv('MOCCM_QUOTE_POLL_SECONDS','10')))
        # Linux server: only one worker of each type may run.
        import fcntl
        lock=open(DATA/(a.command+'.lock'),'a')
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: p.error('A worker of this type is already running')
        while True:
            start=time.monotonic()
            try: send_pending() if a.command=='worker' else fetch_quotes()
            except Exception as e: print(type(e).__name__,flush=True)
            time.sleep(max(1,interval-(time.monotonic()-start)))
if __name__=='__main__': main()
