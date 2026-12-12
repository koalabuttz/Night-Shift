"""Play the full taxi tape in a mobile viewport and check the on-screen comparison controls."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('BROWSER','/tmp/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
 v=b.new_page(viewport={'width':390,'height':855},has_touch=True,is_mobile=True)
 errors=[];v.on('pageerror',lambda e:errors.append(str(e)))
 v.goto(Path('Night-Shift-Pulse25.html').resolve().as_uri())
 v.tap('#launch')
 v.wait_for_function('city.timing.samples>=107')
 assert v.evaluate('city.timing.updates>=4 && r("ride")===1')
 v.wait_for_function('city.timing.samples>=424')
 print(v.evaluate('city.timing'))
 assert v.evaluate('r("arrests")===1 && city.timing.updates===52')
 v.tap('#split');assert v.evaluate('!live')
 v.tap('#rate');assert v.evaluate('budget===17200')
 v.tap('#rate');assert v.evaluate('budget===0')
 v.tap('#rate');assert v.evaluate('budget===19700')
 v.tap('#split');assert v.evaluate('live')
 assert not errors,errors
 print('Tour, arrest, comparison, rate and restoration passed.')
 b.close()
