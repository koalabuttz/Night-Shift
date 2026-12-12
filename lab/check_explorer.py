from playwright.sync_api import sync_playwright
from pathlib import Path
import json,os,tempfile
with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    browser=pw.chromium.launch(executable_path=os.environ.get('BROWSER','/tmp/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    for w,h in [(1320,930),(390,850),(320,800),(780,920)]:
        p=browser.new_page(viewport={'width':w,'height':h},is_mobile=w<800,has_touch=w<800)
        p.set_default_timeout(4000)
        errors=[]
        p.on('pageerror',lambda err:errors.append(str(err)))
        p.goto(Path('Night-Shift-Forge-Explorer.html').resolve().as_uri())
        assert not errors,errors
        assert p.locator('.pick').count()==72
        assert p.locator('#dots .now').count()==20 and p.locator('#dots .old').count()==20
        assert p.locator('#dots .bit').count()==104
        p.screenshot(path=f'proof/uiExplorer{w}.png',full_page=True)
        p.locator('#slim').click()
        with p.expect_download() as info:p.locator('#export').click()
        path=Path(tmp)/'spec.json'
        info.value.save_as(path)
        assert json.loads(path.read_text())==json.loads(Path('runs/lean/winner.json').read_text())
        p.locator('#front').click();assert p.locator('.pick').count()==12
        p.locator('#next').click();p.locator('#prev').click()
        p.locator('#graph circle.pick').last.dispatch_event('click')
        assert p.locator('#plan').input_value()==p.evaluate('fast.id')
        p.locator('#north').click()
        p.locator('#slider').fill('15')
        p.locator('#vlean').click()
        assert p.locator('#bars rect').count()==96
        p.locator('#cell').fill('0');p.locator('#dir').fill('0')
        assert p.locator('#dots .now').count()==16
        print(w,p.evaluate('document.documentElement.scrollWidth'),p.locator('#gFull').inner_text(),errors)
        assert not errors and p.evaluate('document.documentElement.scrollWidth')<=w
        p.close()
    browser.close()
