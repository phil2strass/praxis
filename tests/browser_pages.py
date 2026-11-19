from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from pathlib import Path
import os
import yaml
from playwright.sync_api import sync_playwright
site_url=yaml.safe_load(Path('content/seo.yaml').read_text())['url'].rstrip('/')
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory='dist'))
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=os.environ.get('PRAXIS_BROWSER'),args=['--no-sandbox'])
  page=browser.new_page();errors=[];remote=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('request',lambda r:remote.append(r.url) if not r.url.startswith(base) else None)
  for slug in ['', 'praxis','leistungen','ihr-besuch','kontakt','impressum','datenschutz','bfsg']:
   path='/'+slug+'/' if slug else '/'
   assert page.goto(base+path).status==200
   assert page.locator('h1').count()==1
   assert page.locator('link[rel="canonical"]').get_attribute('href')==site_url+path
   if slug in ['','praxis','leistungen','ihr-besuch','kontakt']:
    assert page.locator('#navigation [aria-current="page"]').get_attribute('href')==path
   for w in [320,390,768,1024,1440,1920]:
    page.set_viewport_size({'width':w,'height':1000})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(slug,w)
   page.set_viewport_size({'width':1440,'height':1000});page.evaluate('document.fonts.ready')
   if slug in ['','praxis','leistungen','ihr-besuch','kontakt']:
    name='preview' if not slug else slug
    page.screenshot(path=f'docs/{name}-desktop.png',full_page=True)
    page.set_viewport_size({'width':390,'height':844});page.screenshot(path=f'docs/{name}-mobile.png',full_page=True)
   if os.environ.get('PRAXIS_AXE'):
    page.add_script_tag(path=os.environ['PRAXIS_AXE'])
    r=page.evaluate("async () => await axe.run(document, {runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}})")
    assert not r['violations'],(slug,[(v['id'],[n['target'] for n in v['nodes']]) for v in r['violations']])
  page.set_viewport_size({'width':390,'height':844});page.goto(base)
  page.get_by_role('button',name='Menü',exact=True).click()
  page.locator('#navigation').get_by_role('link',name='Leistungen',exact=True).click()
  assert page.url==base+'/leistungen/'
  assert page.get_by_role('button',name='Menü',exact=True).get_attribute('aria-expanded')=='false'
  page.goto(base+'/leistungen/#leistung-3');assert page.locator('#leistung-3').get_attribute('open') is not None
  page.locator('.quick-access a[href="/kontakt/#anfahrt"]').click();assert page.url==base+'/kontakt/#anfahrt'
  page.locator('.quick-access a[href="/#sprechzeiten"]').click();assert page.url==base+'/#sprechzeiten'
  assert not errors,errors
  assert all(url.startswith('https://maps.ideesdesorties.eu/') for url in remote),remote
  browser.close()
 print('PASS: 8 pages, 6 widths each, unique h1/canonical, active navigation, mobile page changes, service deep links, quick access, optional axe, only expected map requests and no JS errors')
finally:server.shutdown();server.server_close()
