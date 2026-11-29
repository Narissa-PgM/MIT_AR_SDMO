"""Acceptance tests for the MIT Registrar work sample.
Run from the repository root: python tests/acceptance.py
"""
import asyncio,os,sys,pathlib
from playwright.async_api import async_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
U=os.environ.get('PAGE_URL',(ROOT/'index.html').as_uri())
AXE=open(ROOT/'node_modules/axe-core/axe.min.js').read()
OUT=pathlib.Path(os.environ.get('OUT_DIR',ROOT/'test-output'));OUT.mkdir(exist_ok=True)
LAUNCH={'executable_path':os.environ['CHROME_PATH']} if os.environ.get('CHROME_PATH') else {}
SECS=['overview','systems','lifecycle','governance','reliability','portfolio','analytics','people','reports','roadmap','coverage']
R=[]
def rec(n,ok,d=''):R.append((n,ok,d))
async def fails(pg):
  return await pg.evaluate("verifyChecks().filter(c=>!c[1]).map(c=>c[0]+': '+c[2])")
async def setv(pg,id,v,ev='input'):
  await pg.evaluate(f"(()=>{{const r=document.getElementById('{id}');r.value='{v}';r.dispatchEvent(new Event('{ev}',{{bubbles:true}}))}})()")
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**LAUNCH)
    # 1 layouts
    lay=[];errs=[]
    for W in [360,390,768,1024,1280,1400]:
      pg=await b.new_page(viewport={'width':W,'height':900});pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.goto(U);await pg.wait_for_timeout(500)
      for h in SECS:
        await pg.evaluate(f"location.hash='#{h}'");await pg.wait_for_timeout(250)
        if await pg.evaluate("document.documentElement.scrollWidth>innerWidth+1"):lay.append(f'{W}:{h}')
      await pg.close()
    rec('Layout: 11 sections × 6 widths, no sideways scroll',not lay,', '.join(lay) or '66 views');rec('No script errors on load at any width',not errs,'; '.join(errs[:3]))
    pg=await b.new_page(viewport={'width':1400,'height':950});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto(U);await pg.wait_for_timeout(700)
    # 2 links
    links=await pg.evaluate("[...document.querySelectorAll('#full-index a, #nav a')].map(a=>a.getAttribute('href'))");bad=[]
    for h in sorted(set(links)):
      await pg.evaluate(f"location.hash='{h}'");await pg.wait_for_timeout(330)
      r=await pg.evaluate(f"(()=>{{const e=document.getElementById('{h[1:]}');if(!e)return 'missing';const r=e.getBoundingClientRect();return r.height===0?'hidden':Math.round(r.top)}})()")
      if r in('missing','hidden') or r<0 or r>720:bad.append(f'{h}:{r}')
    rec(f'Navigation: {len(set(links))} index and sub-index links land on target',not bad,', '.join(bad))
    # 3 baseline checks
    f=await fails(pg);rec('Built-in checks at default',not f,'; '.join(f) or 'all')
    base=await pg.evaluate("[cdate(cpm().T.find(t=>t.id==='T07').ef),cutChecks().filter(c=>!c.ok).length,benSummary().on+'/'+benSummary().n]")
    # 4 perturbation matrix
    await pg.evaluate("location.hash='#portfolio'");await pg.wait_for_timeout(300)
    bads=[];n=0
    for t in ['T01','T02','T03','T04','T05','T06','T08','T09','T10','T11','T12']:
      await setv(pg,'cpm-task',t,'change')
      for s in [0,1,3,4,5,8,20]:
        await setv(pg,'cpm-slip',s);n+=1;f=await fails(pg)
        if f:bads.append(f'{t}+{s}: '+f[0])
    rec(f'Critical-path scenarios: {n} task and delay combinations, every check still passes',not bads,'; '.join(bads[:3]))
    await setv(pg,'cpm-task','T03','change');await setv(pg,'cpm-slip',0)
    bads=[]
    for w in range(-6,5):
      await setv(pg,'cut-shift',w);f=await fails(pg)
      if f:bads.append(f'{w}: '+f[0])
    conf=await pg.evaluate("(()=>{const out=[];for(let w=-6;w<=4;w++){CSHIFT=w;out.push(cutChecks().filter(c=>!c.ok).length)}CSHIFT=0;return out})()")
    rec('Cutover shifts −6 to +4 weeks, every check still passes',not bads,'conflicts by shift: '+str(conf))
    await setv(pg,'cut-shift',0)
    await pg.evaluate("location.hash='#systems'");await pg.wait_for_timeout(300);bads=[]
    for sid in ['SR-01','SR-08','SR-12','SR-20']:
      await setv(pg,'as-sys',sid,'change')
      for v in [1,3,5]:
        for i in range(6):
          await pg.evaluate(f"(()=>{{const r=document.querySelector('[data-ah=\"{i}\"]');r.value={v};r.dispatchEvent(new Event('input',{{bubbles:true}}))}})()")
        f=await fails(pg)
        if f:bads.append(f'{sid}={v}: '+f[0])
      await pg.click('#as-reset')
    rec('Assessment edits on 4 records × 3 levels, status and decision stay consistent',not bads,'; '.join(bads[:3]))
    after=await pg.evaluate("[cdate(cpm().T.find(t=>t.id==='T07').ef),cutChecks().filter(c=>!c.ok).length,benSummary().on+'/'+benSummary().n]")
    rec('Reset returns every view to baseline',after==base,f'baseline {base}, after reset {after}')
    # 5 independence on visible text across sections and reports
    names=['MITSIS','WebSIS','GPS','Stellic','Parchment','UniTime','Data Warehouse','Roles Database','CIM Courses','Cognos','Clearinghouse','QuickRoom','CourseLeaf','Hyland']
    badw=['At risk','P1 ','P2 ','incident','conflict','failure','Remediate','past the full budget','differ','stopped','delayed','Fail','score','rating']
    hits=[]
    for h in SECS:
      await pg.evaluate(f"location.hash='#{h}'");await pg.wait_for_timeout(250)
      for r in (['daily','weekly','monthly','quarterly','annual'] if h=='reports' else [None]):
        if r: await pg.click(f'[data-report="{r}"]');await pg.wait_for_timeout(100)
        txt=await pg.evaluate("document.querySelector('section.panel:not([hidden])').innerText")
        for line in txt.splitlines():
          if any(x in line for x in names) and any(w in line for w in badw) and not line.startswith(('Integration','Published MIT data','No MIT system')):hits.append(h+': '+line[:120])
    rec('No MIT system or vendor name shown next to a failure, rating or incident',not hits,' | '.join(hits[:4]))
    # 6 accessibility
    await pg.add_script_tag(content=AXE);viol={}
    for h in SECS:
      await pg.evaluate(f"location.hash='#{h}'");await pg.wait_for_timeout(300)
      r=await pg.evaluate("axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}}).then(r=>r.violations.map(v=>v.id+'×'+v.nodes.length))")
      for v in r: viol[h]=viol.get(h,[])+[v]
    rec('WCAG 2.2 AA automated scan (axe-core), 11 sections, desktop',not viol,str(viol))
    await pg.evaluate("location.hash='#systems'");await pg.wait_for_timeout(300)
    await pg.focus('svg [data-sysc="SR-08"]');await pg.keyboard.press('Enter');await pg.wait_for_timeout(250)
    op=await pg.evaluate("document.getElementById('detail').open")
    r=await pg.evaluate("axe.run(document.getElementById('detail')).then(r=>r.violations.map(v=>v.id))")
    await pg.keyboard.press('Escape');await pg.wait_for_timeout(200)
    back=await pg.evaluate("document.activeElement&&document.activeElement.getAttribute('data-sysc')")
    rec('Keyboard: chart mark opens with Enter, closes with Escape, focus returns',op and back=='SR-08',f'opened {op}, focus back on {back}')
    rec('Dialog passes the accessibility scan',not r,str(r))
    m=await b.new_page(viewport={'width':390,'height':900});await m.goto(U);await m.wait_for_timeout(500);await m.add_script_tag(content=AXE);mv={}
    for h in SECS:
      await m.evaluate(f"location.hash='#{h}'");await m.wait_for_timeout(250)
      r=await m.evaluate("axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}}).then(r=>r.violations.map(v=>v.id+'×'+v.nodes.length))")
      if r: mv[h]=r
    rec('WCAG 2.2 AA automated scan, 11 sections, phone width',not mv,str(mv))
    # 7 downloads
    await pg.evaluate("location.hash='#systems'");await pg.wait_for_timeout(300)
    async with pg.expect_download() as d: await pg.click('#sys-export')
    dl=await d.value;p1=await dl.path();csvtxt=open(p1,encoding='utf-8-sig').read()
    await pg.evaluate("location.hash='#lifecycle'");await pg.wait_for_timeout(300)
    async with pg.expect_download() as d: await pg.click('#wics')
    dl2=await d.value;ics=open(await dl2.path()).read()
    rec('Downloads: service CSV and calendar file',csvtxt.count('\n')>=25 and 'At risk' not in csvtxt and ics.count('BEGIN:VEVENT')>60,f'CSV {csvtxt.count(chr(10))} lines, no ratings; ICS {ics.count("BEGIN:VEVENT")} events')
    # 8 print
    await pg.evaluate("location.hash='#reports'");await pg.wait_for_timeout(300);pages=[]
    for r in ['daily','weekly','monthly','quarterly','annual']:
      await pg.click(f'[data-report="{r}"]');await pg.wait_for_timeout(150);await pg.evaluate("document.body.classList.add('print-report')")
      await pg.pdf(path=str(OUT/f'report_{r}.pdf'),format='Letter',print_background=True)
      await pg.evaluate("document.body.classList.remove('print-report')")
      pages.append(str(len(__import__('re').findall(rb'/Type\s*/Page[^s]',open(OUT/f'report_{r}.pdf','rb').read()))))
    rec('Print: five leadership reports to Letter PDF',all(int(x)<=3 for x in pages),'pages '+', '.join(pages))
    rec('No script errors during the whole run',not errs,'; '.join(errs[:3]))
    await b.close()
  w=max(len(r[0]) for r in R)
  for n,ok,d in R: print(('PASS' if ok else 'FAIL'),'|',n,'|',d[:230])
  print(sum(1 for r in R if r[1]),'of',len(R))
  open(OUT/'acceptance.md','w').write('| Result | Test | Detail |\n|---|---|---|\n'+''.join(f"| {'PASS' if ok else 'FAIL'} | {n} | {d[:200]} |\n" for n,ok,d in R))
  sys.exit(0 if all(r[1] for r in R) else 1)
asyncio.run(main())
