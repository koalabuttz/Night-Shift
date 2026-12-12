from playwright.sync_api import sync_playwright
from pathlib import Path
import os
Path('review').mkdir(exist_ok=True)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('BROWSER','/tmp/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
 for w,h in [(1390,930),(390,860),(350,720),(844,390)]:
    page=b.new_page(viewport={'width':w,'height':h},is_mobile=w!=1390,has_touch=w!=1390)
    errors=[]
    page.on('pageerror',lambda err:errors.append(str(err)))
    page.set_default_timeout(3000)
    page.goto(Path('Night-Shift-Pulse25.html').resolve().as_uri())
    page.screenshot(path='review/ui'+str(w)+'.png')
    print(w,page.evaluate('document.body.scrollWidth'),errors,flush=True)
    assert not errors and page.evaluate('document.body.scrollWidth')<=w
    if w==1390:
        page.keyboard.down('ArrowUp');page.wait_for_timeout(980);page.keyboard.up('ArrowUp')
        assert page.evaluate("city.r('py')")>36
        page.click('#audio');page.click('#save');page.click('#ledger')
        assert page.evaluate('city.ledger')
        page.click('#ledger')
        page.click('#jump');page.click('#load')
        assert page.evaluate("city.r('diskStatus')")==5
        page.click('#pause');assert page.evaluate('paused')
    elif w==390:
        page.tap('#fire');page.wait_for_timeout(150)
        assert page.evaluate("city.r('ride')")==255
        c=page.context.new_cdp_session(page)
        def touch(elements):
            pts=[]
            for selector in elements:
                box=page.locator(selector).bounding_box()
                pts.append(dict(x=box['x']+box['width']/2,y=box['y']+box['height']/2))
            c.send('Input.dispatchTouchEvent',dict(type='touchStart' if pts else 'touchEnd',touchPoints=pts))
        touch(['#go']);page.wait_for_timeout(830);touch([])
        page.wait_for_timeout(80);page.tap('#fire');page.wait_for_timeout(120)
        print('cab',page.evaluate("[r('ride'),r('px'),r('py'),r('wanted')]"))
        assert page.evaluate("r('ride')")==1
        touch(['#go','[data-btn="8"]']);page.wait_for_timeout(390);touch([]);page.wait_for_timeout(120)
        assert page.evaluate("r('yaw')")!=0
        page.tap('#save');page.reload();page.tap('#load')
        assert page.evaluate("r('ride')")==1
    assert not errors,errors
    page.close()
 b.close()
