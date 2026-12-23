"""Reproducible static build. No network access and no implicit wall clock."""
from __future__ import annotations
import argparse
import hashlib
from copy import deepcopy
from datetime import date, datetime, time
from pathlib import Path
import shutil
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

ROOT = Path(__file__).resolve().parents[1]

def boundary(value, zone, end=False):
    if value is None:
        return None
    raw = str(value)
    if len(raw) == 10:
        return datetime.combine(date.fromisoformat(raw), time.max if end else time.min, zone)
    result = datetime.fromisoformat(raw)
    return result.replace(tzinfo=zone) if result.tzinfo is None else result.astimezone(zone)

def active(item, instant, zone):
    start, end = boundary(item.get('start'), zone), boundary(item.get('end'), zone, True)
    if start and end and end < start:
        raise ValueError('End date precedes start date')
    return (start is None or start <= instant) and (end is None or instant <= end)

def safe_url(value, external=False):
    if not isinstance(value, str) or not value:
        raise ValueError('Empty URL')
    parsed = urlsplit(value)
    if external:
        valid = parsed.scheme == 'https' and bool(parsed.netloc)
    else:
        valid = (parsed.scheme in ('https','tel','mailto') or value.startswith(('#','/'))) and not value.startswith('//')
    if not valid:
        raise ValueError(f'Unsupported URL: {value}')

def build(output=None, as_of=None):
    data = {p.stem: yaml.safe_load(p.read_text(encoding='utf-8')) for p in sorted((ROOT/'content').glob('*.yaml'))}
    practice, hours, seo = data['practice'], data['opening_hours'], data['seo']
    zone = ZoneInfo(practice['timezone'])
    if hours['timezone'] != practice['timezone']:
        raise ValueError('Timezone mismatch')
    instant = boundary(as_of or seo['build_date'], zone)
    data['active_announcements'] = [a for a in data['announcements']['items'] if active(a, instant, zone)]
    data['schedule_notices'] = []
    periods = hours['closures'] + hours.get('regular_periods', [])
    for period in sorted(periods, key=lambda item: str(item.get('start'))):
        active(period, instant, zone)  # validate date order
        if not period.get('start') or not period.get('end'):
            raise ValueError('Schedule notices require start and end dates')
        if boundary(period['end'], zone, True) >= instant:
            data['schedule_notices'].append(period)
        for substitute in period.get('substitutes', []):
            safe_url(substitute['phone_uri'])
    for link in data['navigation']['main'] + data['navigation']['legal']:
        safe_url(link['href'])
    safe_url(practice['phone_uri'])
    safe_url(practice['directions_url'])
    if practice['appointment_url']:
        safe_url(practice['appointment_url'], True)
    for service in practice['patient_services']:
        if service['url']:
            safe_url(service['url'], service['icon'] != 'pin')
    for a in data['announcements']['items']:
        safe_url(a['link'])
    specifications = []
    for day in hours['days']:
        last_end = None
        for start, end in day['slots']:
            if time.fromisoformat(start) >= time.fromisoformat(end) or (last_end and start < last_end):
                raise ValueError('Invalid or overlapping opening hours')
            last_end = end
            specifications.append({'@type':'OpeningHoursSpecification','dayOfWeek':'https://schema.org/'+day['schema'],'opens':start,'closes':end})
    schema = {'@context':'https://schema.org','@type':'MedicalClinic','name':practice['name'],'url':seo['url'],'telephone':practice['phone_uri'][4:],'address':{'@type':'PostalAddress','streetAddress':practice['street'],'postalCode':practice['postal_code'],'addressLocality':practice['city'],'addressCountry':'DE'},'openingHoursSpecification':specifications}
    if hours['closures']:
        schema['specialOpeningHoursSpecification'] = [{'@type':'OpeningHoursSpecification','validFrom':str(c['start'])[:10],'validThrough':str(c['end'])[:10],'opens':'00:00','closes':'00:00'} for c in hours['closures']]
    env = Environment(loader=FileSystemLoader(ROOT/'templates'),autoescape=select_autoescape(['html','xml']),undefined=StrictUndefined,trim_blocks=True,lstrip_blocks=True)
    env.filters['german_date'] = lambda value: boundary(value, zone).strftime('%d.%m.%Y')
    def asset_url(path):
        digest = hashlib.sha256((ROOT / path.lstrip('/')).read_bytes()).hexdigest()[:16]
        return f'{path}?v={digest}'
    env.globals['asset_url'] = asset_url
    data['schema'] = schema
    data['site_url'] = seo['url']
    data['current_path'] = '/'
    target = Path(output) if output else ROOT/'dist'
    target.mkdir(parents=True, exist_ok=True)
    (target/'index.html').write_text(env.get_template('index.html').render(**data),encoding='utf-8')
    for page in data['pages']['items']:
        page_data = deepcopy(data)
        slug = page['slug']
        page_data['page'] = page
        page_data['current_path'] = '/' + slug + '/'
        page_data['seo'].update(title=page['label'] + ' | ' + practice['name'],
                                description=page['description'],
                                url=seo['url'].rstrip('/') + '/' + slug + '/')
        (target/slug).mkdir(exist_ok=True)
        (target/slug/'index.html').write_text(
            env.get_template('page.html').render(**page_data), encoding='utf-8')
    for slug in ('impressum', 'datenschutz', 'bfsg'):
        legal_data = deepcopy(data)
        legal_data['legal_page'] = data[slug]
        legal_data['current_path'] = '/' + slug + '/'
        legal_data['seo'].update(title=data[slug]['title'] + ' | ' + practice['name'],
                                 description=data[slug]['description'],
                                 url=seo['url'].rstrip('/') + '/' + slug + '/',
                                 og_image='')
        for link in legal_data['navigation']['main']:
            if link['href'].startswith('#'):
                link['href'] = '/' + link['href']
        (target/slug).mkdir(exist_ok=True)
        (target/slug/'index.html').write_text(
            env.get_template(slug + '.html').render(**legal_data), encoding='utf-8')
    if (target/'assets').exists():
        shutil.rmtree(target/'assets')
    shutil.copytree(ROOT/'assets', target/'assets')
    (target/'sitemap.xml').write_text(env.get_template('sitemap.xml').render(**data),encoding='utf-8')
    (target/'robots.txt').write_text('User-agent: *\n'+('Disallow: /\n' if seo['preview'] else 'Allow: /\nSitemap: '+seo['url'].rstrip('/')+'/sitemap.xml\n'),encoding='utf-8')
    return target

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--as-of', help='Explicit ISO date/time; defaults to seo.yaml build_date, Europe/Berlin')
    args = parser.parse_args()
    print(f'Site generated: {build(as_of=args.as_of)}')
