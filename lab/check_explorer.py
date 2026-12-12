import os,tempfile,json
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    browser=pw.chromium.launch(executable_path=os.environ.get('BROWSER','/tmp/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    for w,h in [(1320,950),(390,850),(320,800),(780,920)]:
        p=browser.new_page(viewport={'width':w,'height':h},is_mobile=w<800,has_touch=w<800)
        p.set_default_timeout(4000)
        p.set_default_navigation_timeout(12000)
        errors=[]
        p.on('pageerror',lambda err:errors.append(str(err)))
        p.goto(Path('Night-Shift-Facet-Explorer.html').resolve().as_uri())
        assert not errors,errors
        p.screenshot(path=f'proof/uiExplorer{w}.png',full_page=True)
        assert p.locator('#plan option').count()==101
        print(w,p.locator('#how').inner_text(),p.locator('#steps').inner_text(),p.locator('#match').inner_text(),flush=True)
        p.locator('#column').fill('2')
        p.locator('#heading').fill('18')
        p.locator('#places button').nth(2).click()
        p.locator('#next').click();p.locator('#winner').click()
        with p.expect_download() as info:p.locator('#export').click()
        path=Path(tmp)/'spec.json'
        info.value.save_as(path)
        assert json.loads(path.read_text())==json.loads(Path('runs/facet/winner.json').read_text())
        assert not errors and p.evaluate('document.documentElement.scrollWidth')<=w,errors
        if w==1320:
            res=p.evaluate("""()=>{
             let count=0,max=0,shared=0,known=0
             for(let k=0;k<places.length;k++){
              place=k
              for(let h=0;h<64;h++){
               $('heading').value=h;view()
               if($('match').textContent!=='Pixels match')throw Error([k,h])
               if(rays.length!==40)throw Error('missing columns')
               for(const [i,r] of rays.entries()){
                if(r.from!==i){shared++;continue}
                if(!r.steps.length){known++;continue}
                if(r.steps.at(-1).v<128)throw Error('no terminal')
                max=Math.max(max,r.steps.length)
                let prev=(b.r('camx')>>3)+16*(b.r('camy')>>3)
                for(let e of r.steps){
                 if(free[e.src]!==prev)throw Error('incorrect origin')
                 let here=e.cell??free[e.v]
                 if(Math.abs(here-prev)!==(e.axis==='X'?1:16))throw Error('bad edge')
                 prev=here
                }
               }
               count++
              }
             }
             return {count,max,shared,known}
            }""")
            print('Explorer comparison',res,flush=True)
        p.close()
    browser.close()
