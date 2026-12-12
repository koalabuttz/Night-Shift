"""Inspect the CPU trace in a narrow, touch-enabled offline player."""
import os
from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('BROWSER','/tmp/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    page=b.new_page(viewport={'width':390,'height':860},is_mobile=True,has_touch=True)
    errors=[]
    page.on('pageerror',lambda err:errors.append(str(err)))
    page.goto(Path('Night-Shift-Facet.html').resolve().as_uri())
    page.tap('#reuse summary')
    page.tap('#demo')
    page.wait_for_function("city.profiles.filter(k=>k===0).length>=7 && !r('fastpass')",timeout=9000)
    page.evaluate("paused=true;paint()")
    n=page.evaluate("city.profiles.filter(k=>k===0).length")
    assert n>0 and page.inner_text('#tracecount')==f'{n} / 40 shared'
    assert page.evaluate("track.getImageData(0,0,400,10).data.filter((x,i)=>i%4===0&&x===136).length")==n*80
    assert page.evaluate("document.documentElement.scrollWidth<=390")
    print('40-column monitor matches actual CPU paths, hits',n)
    assert not errors,errors
    b.close()
