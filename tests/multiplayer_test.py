import asyncio,json,subprocess,time,os
T=os.path.dirname(os.path.abspath(__file__))
from playwright.async_api import async_playwright
D=os.path.dirname(T);U='http://localhost:8765/'
br=subprocess.Popen(['node',os.path.join(T,'broker.js')],cwd=T);sv=subprocess.Popen(['python3','-m','http.server','8765','-d',os.path.join(T,"site")],stderr=subprocess.DEVNULL)
os.makedirs(T+'/shots',exist_ok=True);time.sleep(2);lib=open(os.path.join(T,'node_modules/mqtt/dist/mqtt.min.js')).read();errs=[]
def ck(n,c):print('OK ' if c else 'FAIL',n)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch()
    html=open(D+'/index.html',encoding='utf8').read();i=html.rindex('}\n</script>');html=html[:i]+'window.__ev=c=>eval(c);\n'+html[i:];os.makedirs(os.path.join(T,'site'),exist_ok=True);open(os.path.join(T,'site','index.html'),'w',encoding='utf8').write(html)
    async def ctx():
      c=await b.new_context(viewport={'width':390,'height':844},service_workers='block',timezone_id='Asia/Almaty')
      await c.add_init_script("window.__BROKERS=['ws://localhost:8888']")
      async def r(rt):
        u=rt.request.url
        if 'mqtt' in u and 'jsdelivr' in u: await rt.fulfill(body=lib,content_type='text/javascript')
        elif 'localhost' in u: await rt.continue_()
        else: await rt.abort()
      await c.route('**/*',r);return c
    async def pg(c,n):
      q=await c.new_page();_e=q.evaluate
      async def ev(x): return await _e('c=>window.__ev(c)',x)
      q.evaluate=ev;q.on('console',lambda m:m.type=='error' and 'ERR_FAILED' not in m.text and print('console',m.text[:200]));q.on('pageerror',lambda e:errs.append(n+': '+str(e)));await q.goto(U)
      if not await q.input_value('#myName'): await q.fill('#myName',n)
      return q
    async def join(q,code): await q.fill('#joinCode',code);await q.click('#joinForm button')
    async def st(q): return await q.evaluate("S&&{ph:S.ph,pl:S.pl,nm:S.nm,tm:S.tm,total:S.total,off:S.off||0,round:S.round,wt:S.wt,me:S.pl.indexOf(myId)}")
    async def till(q,f,t=25):
      e=time.time()+t
      while time.time()<e:
        try:
          if await q.evaluate(f):return True
        except Exception as x: pass
        await asyncio.sleep(.2)
      return False
    cs=[await ctx() for _ in range(5)]
    h=await pg(cs[0],'Host');await h.wait_for_timeout(600);await h.screenshot(path=T+'/shots/home.png')
    await h.click('.mds button[data-md="2"]');await h.click('#bCreate');ck('connected',await till(h,'!!S'));print(errs,await h.evaluate("[mode,conn,hold,MQ.length,MQ.map(c=>c.connected),typeof mqtt,code]"));code=await h.inner_text('#lCode')
    a=await pg(cs[1],'Aigerim');await join(a,code);await till(a,"S&&S.pl.includes(myId)")
    d=await pg(cs[2],'Dauren');await join(d,code);await till(d,"S&&S.pl.includes(myId)")
    await till(h,"S.nm.length===3");print(await st(h))
    await h.click('#lSec button[data-n="90"]');await h.click('#lStart');await till(a,"S.ph==='play'")
    names=await h.evaluate("TH[S.th].e.slice(0,12).map(e=>e.name)")
    async def say(q,t): await q.fill('#gIn',t);await q.click('#gForm button')
    await say(a,names[0]);await say(a,names[1]);await say(d,names[2]);await say(h,names[3]);await asyncio.sleep(1.5)
    await a.screenshot(path=T+'/shots/play.png')
    t0=(await st(h))['tm'][1]
    await a.reload();ck('back button',await a.is_visible('#bBack'));await a.screenshot(path=T+'/shots/back.png')
    await a.click('#bBack');await till(a,"S&&S.pl.includes(myId)&&S.ph==='play'");s=await st(h)
    ck('rejoin same slot/team no ghost',s['nm']==['Host','Aigerim','Dauren'] and s['tm'][1]==t0 and (await st(a))['me']==1)
    await asyncio.sleep(.5);ck('answers restored',await a.locator('#gMine .chip').count()==2)
    for _ in range(3):
      await a.reload();await a.click('#bBack');await till(a,"S&&S.pl.includes(myId)")
    ck('3 more reloads',len((await st(h))['pl'])==3)
    # confirm on logo + back
    await a.click('#home');ck('ask',await a.is_visible('#ask'));await a.screenshot(path=T+'/shots/ask.png');await a.click('#askNo');ck('stay',await a.is_visible('#sPlay'))
    await a.go_back(wait_until='commit') if False else await a.evaluate("history.back()");await asyncio.sleep(.4);ck('back asks',await a.is_visible('#ask') and await a.is_visible('#sPlay'));await a.click('#askNo')
    # Aigerim closes; other device claims
    await a.close();await till(h,"S.off===2");ck('offline shown',(await st(h))['off']==2);await asyncio.sleep(5);await h.screenshot(path=T+'/shots/off.png')
    e=await pg(cs[3],'Aiko');await join(e,code);ck('claim panel',await till(e,"!!document.querySelector('[data-claim]')"));await e.screenshot(path=T+'/shots/claim.png')
    await e.click('[data-claim]');await till(e,"S.pl.includes(myId)");s=await st(h);ck('claimed slot',s['nm'][1]=='Aigerim' and len(s['pl'])==3 and s['off']==0 and (await st(e))['me']==1)
    # brand-new player picks team
    f=await pg(cs[4],'Nur');await join(f,code);ck('team pick',await till(f,"!!document.querySelector('[data-team]')&&!document.querySelector('[data-claim]')"))
    await f.click('[data-team="1"]');await till(f,"S.wt&&S.wt[myId]&&S.wt[myId][0]===1");await f.screenshot(path=T+'/shots/wait.png')
    # host reload mid-round
    await h.reload();ck('host back btn',await h.is_visible('#bBack'));await asyncio.sleep(1);await h.click('#bBack');await till(h,"S&&S.ph==='play'")
    ck('host resumed',(await h.evaluate("isHost"))and (await h.locator('#gMine .chip').count())==1)
    await say(d,'зззщщ жжж');await asyncio.sleep(1.2)
    await h.click('#gSkip');ck('vote',await till(h,"S.ph==='vote'"));await h.screenshot(path=T+'/shots/vote.png')
    for q in (h,d,e):
      await q.click('#vList .y');await q.click('#vDone')
    await till(h,"S.ph==='res'");r=await h.evaluate("({rows:S.res.rows,gain:S.res.gain,total:S.total})");print(r)
    ck('claimed player answers kept',r['gain'][1]>0);ck('voted=1',[x for x in r['rows'] if isinstance(x[0],str)][0][2]==1)
    await h.screenshot(path=T+'/shots/res.png',full_page=True)
    await h.click('#rNext');await till(f,"S.ph==='play'&&S.pl.includes(myId)");s=await st(h);ck('new joins chosen team',s['tm'][3]==1 and s['nm'][3]=='Nur');print(s)
    # host dead past end: answers survive
    await say(d,await h.evaluate("TH[S.th].e[0].name"));await asyncio.sleep(1)
    await h.evaluate("H.ends=Date.now()+3000;hostBroadcast()");await asyncio.sleep(.5);await h.reload();await asyncio.sleep(6)
    await h.click('#bBack');ck('finish after host outage',await till(h,"S&&S.ph==='res'"));g=await h.evaluate("S.res.gain");ck('answers survived',g[2]>0);print(g)
    await e.click('#home');await e.click('#askYes');ck('leave->offline',await till(h,"S.off===2",5));await e.click('#bBack');ck('return',await till(h,"S.off===0"))
    # same browser second tab
    e2=await pg(cs[3],'Aiko');await e2.click('#bBack');await till(e2,"S&&S.pl.includes(myId)");await asyncio.sleep(1);ck('old tab leaves',await e.is_visible('#sHome'));ck('still 4',len((await st(h))['pl'])==4)
    # finish
    await h.evaluate("H.R=H.round;H.ph='end';hostBroadcast()");await till(d,"S.ph==='end'");await d.click('#eHome');ck('no back after end',not await d.is_visible('#bBack'))
    await h.click('#eAgain');ck('lobby again',await till(h,"S.ph==='lobby'"));await h.screenshot(path=T+'/shots/lobby.png',full_page=True)
    # suggestions
    m=await pg(await ctx(),'M');await m.evaluate("startPlay({th:TH.findIndex(t=>t.t.startsWith('Батыр')),secs:60,label:'t',endsAt:()=>Date.now()+50000})")
    for q in ['Аля','бауыр']: await say(m,q);print(q,await m.inner_text('#gSug') if await m.is_visible('#gSug') else '-')
    await say(m,'Аля1');await m.evaluate("startPlay({th:TH.findIndex(t=>t.t.startsWith('Батыр')),secs:60,label:'t',endsAt:()=>Date.now()+50000})");await say(m,'Аля');await m.screenshot(path=T+'/shots/sug.png');await m.locator('#gSug button').first.click();print(await m.inner_text('#gMine'),await m.evaluate("[P.ans,P.u]"))
    # other modes quickly, 2 players
    for md in (0,1,3):
      x=await pg(await ctx(),'X');y=await pg(await ctx(),'Y');await x.click(f'.mds button[data-md="{md}"]');await x.click('#bCreate');await till(x,'!!S');c=await x.inner_text('#lCode');await join(y,c);await till(x,'S.nm.length===2');await x.click('#lStart');await till(y,"S.ph==='play'")
      n=await x.evaluate("TH[S.th].e.slice(0,2).map(e=>e.name)");await say(x,n[0]);await say(y,n[1]);await y.reload();await y.click('#bBack');await till(y,"S&&S.pl.includes(myId)");await asyncio.sleep(1);await x.click('#gSkip');ck(f'mode {md}',await till(x,"S.ph==='res'") and min(await x.evaluate('S.res.gain'))>0)
    l=await pg(await ctx(),'L');await l.click('#bLocal');await l.click('#sGo');await l.click('#pReady');ck('local',await l.is_visible('#sPlay'))
    print('ERR',errs);await b.close()
try:asyncio.run(asyncio.wait_for(main(),400))
finally:br.kill();sv.kill()
