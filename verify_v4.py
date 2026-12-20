"""Run after applying patch: isolated test DB; does not send mail or touch real records."""
import os, tempfile, time, statistics
with tempfile.TemporaryDirectory(prefix='moccm-v4-smoke-') as temp:
    os.environ['MOCCM_DATA_DIR']=temp
    os.environ['MOCCM_SMTP_ENABLED']='0'
    os.environ['MOCCM_PUBLIC_ORIGIN']='http://localhost'
    from app import app
    from moccm_portal import db, ingest, now
    c=app.test_client()
    for path in ('/index.html','/people.html','/research.html','/project-impact-investing.html','/project-agentic-ai.html','/student-proposals.html','/market-pulse.html','/assets/portal.css','/assets/portal.js'):
        assert c.get(path).status_code==200,path
    data=[('/contact.html',{'full_name':'Test User','email':'test@example.com','message':'Test'}),('/account_request.html',{'full_name':'Test User','email':'test@iitb.ac.in','department':'Test','designation':'Faculty','purpose':'Test'}),('/symposium-registration.php',{'name':'Test User','email':'test@example.com','phone':'1234567890','organisation':'Test'}),('/api/proposals',{'full_name':'Test Student','email':'test@example.com','institution':'Test','program':'B.Tech','project':'agentic-ai','title':'Test proposal','abstract':'Research problem','methodology':'Research approach','consent':'yes'})]
    for path,form in data:
        r=c.post(path,data=form,headers={'Origin':'http://localhost'}); assert r.status_code in (201,303),(path,r.status_code);print(path,r.status_code)
    assert c.post('/api/proposals',data={},headers={'Origin':'https://evil.example'}).status_code==403
    assert c.post('/api/proposals',data={},headers={'Origin':'http://localhost'}).status_code==400
    with db() as con:
        assert con.execute('SELECT count(*) FROM submissions').fetchone()[0]==4
        assert con.execute('SELECT count(*) FROM outbox').fetchone()[0]==8
    assert c.get('/private/portal.sqlite3').status_code==404
    assert c.get('/moccm_portal.py').status_code==404
    assert c.get('/assets/../app.py').status_code==404
    assert c.get('/api/market-quotes').json['quotes']==[]
    ingest({'source':'SYNTHETIC TEST ONLY','quotes':[{'id':'sensex','value':1,'changePercent':0,'asOf':now(),'type':'Delayed'}]})
    assert c.get('/api/market-quotes').json['quotes'][0]['value']==1
    timings=[]
    for _ in range(100):
        start=time.perf_counter();assert c.get('/api/market-quotes').status_code==200;timings.append((time.perf_counter()-start)*1000)
    print(f'100 Flask test-client requests: median {statistics.median(timings):.2f} ms; p95 {sorted(timings)[94]:.2f} ms (not public network latency).')
    print('PASS: routes, four forms, eight queued emails, validation, private-file checks, quote cache. No actual mail sent.')
