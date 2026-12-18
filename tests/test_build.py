from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import tempfile
import unittest
from zoneinfo import ZoneInfo
import yaml
from generator.build import active, boundary, build, safe_url

class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.ids=set(); self.links=[]; self.assets=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:self.ids.add(a['id'])
        if tag=='a':self.links.append(a.get('href',''))
        if tag in ('img','script') and a.get('src'):self.assets.append(a['src'])
        if tag=='link' and a.get('href','').startswith('/assets/'):self.assets.append(a['href'])

class BuildTests(unittest.TestCase):
    def test_deterministic_and_links(self):
        with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
            build(a);build(b)
            files=lambda root:{str(p.relative_to(root)):p.read_bytes() for p in Path(root).rglob('*') if p.is_file()}
            self.assertEqual(files(a),files(b))
            parser=Links();parser.feed((Path(a)/'index.html').read_text())
            for link in parser.links:
                if link.startswith('#'):self.assertIn(link[1:],parser.ids)
            for asset in parser.assets:self.assertTrue((Path(a)/urlsplit(asset).path.lstrip('/')).is_file(),asset)
    def test_all_pages_have_resolving_internal_navigation(self):
        appointment_url = yaml.safe_load((Path(__file__).resolve().parents[1] / 'content/practice.yaml').read_text())['appointment_url']
        with tempfile.TemporaryDirectory() as output:
            root = build(output)
            for page in root.rglob('*.html'):
                parsed = Links()
                parsed.feed(page.read_text())
                if appointment_url:
                    self.assertIn(appointment_url, parsed.links, page)
                for href in parsed.links:
                    url = urlsplit(href)
                    if url.scheme in ('tel', 'mailto') or href == appointment_url:
                        continue
                    self.assertFalse(url.scheme or url.netloc, (page, href))
                    self.assertTrue(href, page)
                    destination = root / url.path.lstrip('/') if url.path else page
                    if destination.is_dir():
                        destination /= 'index.html'
                    self.assertTrue(destination.is_file(), (page, href))
                    if url.fragment:
                        target = Links()
                        target.feed(destination.read_text())
                        self.assertIn(url.fragment, target.ids, (page, href))

    def test_dates_berlin_and_inclusive_end(self):
        zone=ZoneInfo('Europe/Berlin')
        item={'start':'2026-10-25','end':'2026-10-25'}
        self.assertTrue(active(item,datetime(2026,10,25,23,59,tzinfo=zone),zone))
        self.assertFalse(active(item,datetime(2026,10,26,tzinfo=zone),zone))
        self.assertFalse(active(item,datetime(2026,10,24,23,59,tzinfo=zone),zone))
        self.assertEqual(boundary('2026-07-01T22:30:00+00:00',zone).day,2)
        self.assertTrue(active({'start':None,'end':None},datetime(2026,1,1,tzinfo=zone),zone))
        with self.assertRaises(ValueError):active({'start':'2026-11-03','end':'2026-11-01'},datetime.now(zone),zone)
    def test_external_services_require_https(self):
        for url in ['javascript:alert(1)','http://example.com','//example.com','#','']:
            with self.assertRaises(ValueError):safe_url(url,external=True)
        safe_url('https://example.com/secure',external=True)

if __name__=='__main__':unittest.main()
