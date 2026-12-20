"""Private SMTP delivery for existing MOCCM outbox. No HTTP request waits for SMTP."""
import os, re, smtplib, ssl, time
from email.message import EmailMessage
from email.utils import formataddr, formatdate
from datetime import datetime, timezone

OFFICE='office.ccm@iitb.ac.in'
class TracedSMTP(smtplib.SMTP):
    def data(self, msg):
        self.final_reply=super().data(msg)
        return self.final_reply

def message_id(row):
    return f'<moccm-{row["submission_id"]}-{row["id"]}@iitb.ac.in>'

def deliver(db):
    if os.getenv('MOCCM_SMTP_ENABLED')!='1': return 0
    username=os.environ['MOCCM_SMTP_USERNAME']; password=os.environ['MOCCM_SMTP_TOKEN']
    with db() as c:
        c.execute('CREATE TABLE IF NOT EXISTS mail_delivery (job_id INTEGER PRIMARY KEY, checked_at TEXT, smtp_code INTEGER, message_id TEXT, result TEXT)')
        rows=c.execute("SELECT * FROM outbox WHERE status='pending' AND next_attempt<=? ORDER BY id LIMIT 20",(time.time(),)).fetchall()
    for r in rows:
        mid=message_id(r); code=None; result=''; accepted=False; smtp=None
        role='office' if r['recipient'].lower()==OFFICE and (r['subject'].startswith('New ') or r['subject'].startswith('MOCCM office delivery test')) else 'applicant'
        try:
            sender=OFFICE; recipient=r['recipient']; login=username; token=password
            if role=='office':
                recipient=os.getenv('MOCCM_OFFICE_DELIVERY_TO') or OFFICE
                sender=os.getenv('MOCCM_OFFICE_SMTP_FROM') or OFFICE
                login=os.getenv('MOCCM_OFFICE_SMTP_USERNAME') or username
                token=os.getenv('MOCCM_OFFICE_SMTP_TOKEN') or password
            msg=EmailMessage(); msg['From']=formataddr(('MOCCM – IIT Bombay',sender)); msg['To']=recipient; msg['Reply-To']=r['reply_to']; msg['Subject']=r['subject']; msg['Message-ID']=mid; msg['Date']=formatdate(localtime=False); msg['Auto-Submitted']='auto-generated'; msg.set_content(r['body'])
            smtp=TracedSMTP(os.getenv('MOCCM_SMTP_HOST','smtp-auth.iitb.ac.in'),int(os.getenv('MOCCM_SMTP_PORT','587')),timeout=12)
            smtp.ehlo(); smtp.starttls(context=ssl.create_default_context()); smtp.ehlo(); smtp.login(login,token)
            refused=smtp.send_message(msg,from_addr=sender,to_addrs=[recipient])
            if refused: raise smtplib.SMTPRecipientsRefused(refused)
            code=smtp.final_reply[0]; accepted=(code==250); result='SMTP accepted' if accepted else 'Unexpected DATA response'
        except Exception as e:
            result=type(e).__name__
            if isinstance(e,smtplib.SMTPRecipientsRefused):
                code=next(iter(e.recipients.values()))[0] if e.recipients else None
            elif isinstance(e,smtplib.SMTPResponseException): code=e.smtp_code
        finally:
            # A connection-close error must not turn a successfully accepted message into a retry.
            if smtp is not None:
                try: smtp.close()
                except OSError: pass
        stamp=datetime.now(timezone.utc).isoformat(timespec='seconds')
        with db() as c:
            if accepted:
                c.execute("UPDATE outbox SET status='sent',attempts=attempts+1,error=NULL WHERE id=?",(r['id'],))
            else:
                status='failed' if r['attempts']>=7 else 'pending'
                c.execute('UPDATE outbox SET attempts=attempts+1,next_attempt=?,error=?,status=? WHERE id=?',(time.time()+min(3600,30*2**min(r['attempts'],7)),result+(' '+str(code) if code else ''),status,r['id']))
            c.execute('INSERT INTO mail_delivery VALUES(?,?,?,?,?) ON CONFLICT(job_id) DO UPDATE SET checked_at=excluded.checked_at,smtp_code=excluded.smtp_code,message_id=excluded.message_id,result=excluded.result',(r['id'],stamp,code,mid,result))
        print(f'{stamp} {role} job={r["id"]} ref={r["submission_id"]} {result} code={code or "-"} message_id={mid}',flush=True)
    return len(rows)
