from playwright.sync_api import sync_playwright
import os
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get('PRAXIS_BROWSER'),headless=True,args=['--no-sandbox'])
 page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
 errors=[]; remote=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('request',lambda r:remote.append(r.url) if not r.url.startswith('http://127.0.0.1:8000') else None)
 assert page.goto('http://127.0.0.1:8000').status==200
 page.evaluate('document.fonts.ready')
 page.screenshot(path='docs/preview-desktop.png',full_page=True)
 for w in [320,375,390,768,1024,1440,1920]:
  page.set_viewport_size({'width':w,'height':900})
  page.wait_for_timeout(150)
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'Overflow at {w}'
 page.set_viewport_size({'width':390,'height':844})
 page.screenshot(path='docs/preview-mobile.png',full_page=True)
 toggle=page.get_by_role('button',name='Menü')
 toggle.click(); assert toggle.get_attribute('aria-expanded')=='true'
 page.keyboard.press('Escape'); assert toggle.get_attribute('aria-expanded')=='false'
 toggle.click();page.locator('#navigation').get_by_role('link',name='Leistungen',exact=True).click();assert toggle.get_attribute('aria-expanded')=='false'
 assert page.url.endswith('/leistungen/')
 details=page.locator('details').first
 details.locator('summary').focus();page.keyboard.press('Enter');assert details.get_attribute('open') is not None
 assert page.locator('form,input,textarea,iframe').count()==0
 assert not errors,errors
 assert not remote,remote
 print('PASS: 7 viewports, no overflow, mobile menu/Escape, keyboard accordion, no forms or remote requests, no JS errors')
 browser.close()
