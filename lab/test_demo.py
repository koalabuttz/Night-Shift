import os
from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('BROWSER','/tmp/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
 page=b.new_page(viewport={'width':390,'height':860},is_mobile=True,has_touch=True)
 errors=[]
 page.on('pageerror',lambda err:errors.append(str(err)))
 page.set_default_timeout(4500);page.goto(Path('Night-Shift-Forge.html').resolve().as_uri())
 page.tap('#crossing')
 page.wait_for_function("started && r('visibleN')>=3")
 assert page.evaluate("r('ride')===255 && r('px')===32 && r('py')===24 && !r('driving')")
 print('Crossing start',page.evaluate("[r('visibleN'),r('px'),r('py')]"))
 page.reload()
 page.tap('#demo')
 page.wait_for_function("demoAt>53")
 print('Auto tour',page.evaluate("[r('ride'),r('wanted'),r('py')]"))
 assert page.evaluate("r('ride')===1&&r('wanted')===1")
 page.tap('#stop')
 assert page.evaluate('demoAt===-1')
 print('Touch to take over passed.')
 page.tap('.help summary');page.tap('#rate')
 assert page.evaluate("stride===5")
 page.tap('#reset');page.tap('#demo')
 page.wait_for_function("demoAt===-1",timeout=27000)
 print('Slow preview after 424 ticks',page.evaluate("[r('arrests'),r('ride'),r('px'),r('py')]"))
 assert page.evaluate("r('ride')===1&&r('arrests')===1")
 assert not errors,errors
 b.close()
