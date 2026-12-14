#!/usr/bin/env python3
"""build.py: spec JSON + brand.json + template.html -> <slug>/index.html
Usage:  python3 build.py specs/<slug>.json [more specs]      (run from _src)
Spec fields (written by auto/deck.py, or by hand):
  slug, company, first_name, domain            required
  shot        file name in assets/shots/ (optional; missing or absent file = no picture layout, nothing else)
  logo        file name in assets/leadlogos/ (optional; absent = company name as text)
  market      {count, label, chips, sectors} from runs/<slug>/market.json, points: exactly 2 [headline, text] pairs (slide 2)
  email       {from, to, subject, body} the first message we would send for them (slide 3)
  cover_sub   one sentence under the cover headline (optional, from the model or a default)
  offer_tail  one sentence specific to the lead under the offer body (optional)
"""
import hashlib, json, os, re, sys, html, urllib.parse
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
B = json.load(open(os.path.join(HERE, 'brand.json'), encoding='utf-8'))
E = html.escape
REQUIRED = ('slug', 'company', 'first_name', 'domain')   # everything else is optional: a slide shows only when its data is verified

def steps_html():
    return ''.join(f'<div class="step"><i>0{i+1}</i><div><b>{E(h)}</b><p>{E(t)}</p></div></div>' for i, (h, t) in enumerate(B['steps']))

GEO = json.load(open(os.path.join(HERE, 'geo', 'italy_regions_web.json'), encoding='utf-8'))   # simplified copy of italy_regions.json (geo/simplify_map.py, tol 0.8): same picture, 8x lighter
CAL_URL = f"https://api.leadconnectorhq.com/widget/booking/{B['calendar_widget']}" if B.get('calendar_widget') else ''
MAP_CSS = 'path{fill:rgba(255,255,255,.05);stroke:rgba(245,245,242,.14);stroke-width:1.4;stroke-linejoin:round;vector-effect:non-scaling-stroke}path.on{fill:#02c3c1;fill-opacity:.92;stroke:#0a0f1c;stroke-width:1.6}'

def map_file(on):
    """one shared SVG per set of lit regions in assets/maps: pages link it instead of carrying 360 KB of inline paths (site limit 1 GB)"""
    key = hashlib.md5('|'.join(sorted(on)).encode()).hexdigest()[:10]
    f = os.path.join(ROOT, 'assets', 'maps', key + '.svg')
    if not os.path.exists(f):
        os.makedirs(os.path.dirname(f), exist_ok=True)
        w, h = GEO['viewBox'].split()[2:]
        cls = lambda n: ' class="on"' if n in on else ''
        paths = ''.join(f'<path{cls(n)} d="{d}"><title>{E(n)}</title></path>' for n, d in GEO['regions'].items())
        open(f, 'w', encoding='utf-8', newline='\n').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{GEO["viewBox"]}" width="{w}" height="{h}"><style>{MAP_CSS}</style>{paths}</svg>')
    return key

def map_html(mk):
    """Italy as inline SVG, the market regions lit. Regions come from market.json, so the picture is as true as the data."""
    on = set(mk.get('regions') or [])
    if not on: return ''
    unknown = on - set(GEO['regions']); assert not unknown, f'unknown region {unknown}'
    n = len(on); where = 'in tutta Italia' if n == len(GEO['regions']) else 'in ' + (f'{n} regioni' if n > 1 else next(iter(on)))
    return (f'<figure class="map"><img src="../assets/maps/{map_file(on)}.svg" alt="{E(mk["count"])} decisori {E(where)}">'
            f'<figcaption class="tag"><b>{E(mk["count"])}</b>decisori {E(where)}</figcaption><span class="credit">Confini ISTAT via openpolis, CC BY 4.0</span></figure>')

def pick_cases(sectors, n=3, first='', allow=None):
    """the n cases closest to the lead's sectors (tag overlap), ties keep the brand.json order; spec.cases_first puts one named case in front"""
    want = {x.lower() for x in (sectors or [])}
    pool = [c for c in B['cases'] if not allow or c['name'] in allow]   # spec.cases_allow: only these cases on the page
    ranked = sorted(enumerate(pool), key=lambda ic: (ic[1]['name'] != first, -len(want & {t.lower() for t in ic[1].get('sectors', [])}), ic[0]))
    return [c for _, c in ranked[:n]]

def cases_html(sectors=None, prefix='../', first='', allow=None):
    """case cards: a video plays in place when the case has one (case.video = YouTube id or assets/...mp4, case.thumb = image), otherwise the number is the picture"""
    out = []
    for c in pick_cases(sectors, first=first, allow=allow):
        if c.get('img') and not c.get('video'):   # v7 card: rows on a subgrid, so logo, number and lines align across cards
            logo = (f'<img class="clogo" src="{prefix}{E(c["logo_img"])}" alt="{E(c["name"])}" style="--lh:{int(c.get("logo_h", 32))}px" loading="lazy">' if c.get('logo_img') else f'<span class="cname">{E(c["name"])}</span>')
            out.append(f'<a class="vc img" href="{E(c["url"])}" target="_blank" rel="noopener"><div class="vis" role="img" aria-label="{E(c["name"])}" style="background-image:url({prefix}{E(c["img"])})"></div>'
                       f'<span class="lrow">{logo}</span><span class="kl"><span class="k2 cu{" long" if len(c["kpi"]) > 6 else ""}">{E(c["kpi"])}</span><span class="lb">{E(c["label"])}</span></span>'
                       f'<span class="s2">{E(c.get("stat2", ""))}</span><span class="rc">{"Raggiunte: " + E(c["reached"]) if c.get("reached") else ""}</span></a>')
            continue
        v = c.get('video', '')
        src = prefix + v if v.endswith('.mp4') else v
        bg = f' style="background-image:url({prefix}{E(c["thumb"])})"' if c.get('thumb') else ''
        vis = (f'<div class="vis" data-v="{E(src)}" role="button" aria-label="Video di {E(c["name"])}"{bg}><span class="play"></span></div>' if v else
               f'<div class="vis"><span class="kpi cu{" long" if len(c["kpi"]) > 6 else ""}">{E(c["kpi"])}</span></div>')
        tag, href = ('div', '') if v else ('a', f' href="{E(c["url"])}" target="_blank" rel="noopener"')
        out.append(f'<{tag} class="vc{" hasv" if v else ""}"{href}>{vis}<span class="tag">{E(first_sentence(c["text"]).rstrip("."))}</span>'
                   f'<h3>{E(c["name"])}</h3><span class="k2">{E(c["kpi"])}</span><span class="lb">{E(c["label"][:1].upper() + c["label"][1:])}</span></{tag}>')
    return ''.join(out)

def logo_mask(name):
    """the lead logo as a one-colour mask (alpha = ink), trimmed, so the page paints it in its own text colour.
    Transparent logos keep their shape; opaque ones (white or dark box) are keyed on contrast with the corners."""
    src = os.path.join(ROOT, 'assets', 'leadlogos', name)
    im = Image.open(src).convert('RGBA'); w, h = im.size
    L = im.convert('L'); A = im.getchannel('A')
    if A.getextrema()[0] < 250:                        # has transparency: the shape is the alpha
        m = A
    else:
        corners = [L.getpixel(xy) for xy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))]
        bg = sum(corners) / 4
        m = L.point(lambda v: max(0, min(255, int((abs(v - bg) - 28) * 255 / 120))))   # below 28 = paper noise, gone; 148+ = full ink
    box = m.getbbox()
    if not box: return None
    m = m.crop(box); ar = m.size[0] / m.size[1]
    d = os.path.join(ROOT, 'assets', 'leadlogos', 'mask'); os.makedirs(d, exist_ok=True)
    base = os.path.splitext(name)[0]
    try:                                               # vector when potrace is installed: sharp at any zoom, like the map
        import potrace
        big = m.resize((m.size[0] * 4, m.size[1] * 4), Image.LANCZOS)
        def trace(cut):                                # potrace fills the dark pixels: ink goes dark
            bm = potrace.Bitmap(big.point(lambda v: 0 if v > cut else 255))
            segs = []
            for c in bm.trace(turdsize=8, alphamax=1.0, opticurve=True, opttolerance=0.2):
                s = c.start_point; segs.append(f'M{s.x:.1f} {s.y:.1f}')
                for sg in c.segments:
                    segs.append(f'L{sg.c.x:.1f} {sg.c.y:.1f}L{sg.end_point.x:.1f} {sg.end_point.y:.1f}' if sg.is_corner else
                                f'C{sg.c1.x:.1f} {sg.c1.y:.1f} {sg.c2.x:.1f} {sg.c2.y:.1f} {sg.end_point.x:.1f} {sg.end_point.y:.1f}')
                segs.append('Z')
            return ''.join(segs)
        # two tones keep the logo readable in one colour: the strong ink (lettering) full, the lighter ink (coloured marks) at half
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {big.size[0]} {big.size[1]}">'
               f'<path fill="#000" fill-opacity=".45" fill-rule="evenodd" d="{trace(60)}"/><path fill="#000" fill-rule="evenodd" d="{trace(200)}"/></svg>')
        fn = base + '.svg'; open(os.path.join(d, fn), 'w').write(svg)
    except ImportError:
        out = Image.new('RGBA', m.size, (0, 0, 0, 0)); out.putalpha(m)
        fn = base + '.png'; out.save(os.path.join(d, fn))
    return fn, ar

def first_sentence(s):
    return re.split(r'(?<=\.)\s', s, 1)[0]

def logos_html(prefix):
    return ''.join(f'<img src="{prefix}{E(l)}" alt="">' if l.startswith('assets/') else f'<span class="tl">{E(l)}</span>' for l in B['trusted_logos'])

def render(sp, prefix='../', fallback=False):
    """prefix = path from the deck folder to the repo root ('../' for <slug>/index.html, '/' for 404.html)."""
    for k in REQUIRED:
        if k == 'domain' and sp.get('level') == 2: continue   # level 2: no verified site, so no domain
        assert sp.get(k) not in (None, '', []), f'{sp.get("slug")}: missing {k}'
    if sp.get('cover_note') or sp.get('market_note'):   # rule Steven 02/11: a claim about the lead goes on the page only with url + quote from its site (check: auto/evidence.py)
        assert sp.get('evidence') and all(e.get('claim') and e.get('url') and e.get('quote') for e in sp['evidence']), f'{sp["slug"]}: lead claims without evidence'
    mk = sp.get('market') or {}
    B = {**globals()['B'], **(globals()['B'].get('lei', {}) if sp.get('register') == 'lei' else {})}   # spec.register = 'lei': formal copy from brand.json lei
    pf = os.path.join(HERE, 'sectors', (mk.get('sector') or '_') + '.json')
    pk = json.load(open(pf, encoding='utf-8')) if os.path.exists(pf) else {}   # sector pack: written once, checked by hand, 0 tokens per lead
    shot = sp.get('shot') if sp.get('shot') and os.path.exists(os.path.join(ROOT, 'assets', 'shots', sp['shot'])) else ''
    logo = sp.get('logo') if sp.get('logo') and os.path.exists(os.path.join(ROOT, 'assets', 'leadlogos', sp['logo'])) else ''
    lm = logo_mask(logo) if logo and B.get('lead_logo') else None   # default: the lead's name in the brand font, always sharp, no logo hunting per lead
    mark = (f'<span class="ll" role="img" aria-label="{E(sp["company"])}" style="--m:url({prefix}assets/leadlogos/mask/{E(lm[0])});--ar:{lm[1]:.3f}"></span>'
            if lm else f'<span class="co">{E(sp["company"])}</span>')
    co = sp['company']
    slots = {
        'THEME': B.get('theme', 'dark'), 'ACCENT': B['accent'], 'INK': B['ink'], 'PAPER': B['paper'], 'FONT': B['font'], 'FONT_Q': urllib.parse.quote(B['font']),
        'BRAND': E(B['brand']), 'BRAND_DOMAIN': E(B['brand_domain']), 'CASES_DOMAIN': E(B['cases_domain']),
        'COMPANY': E(co), 'FIRST': E(sp['first_name']), 'PREPARED': E(f"{sp['first_name']} · {co}") if not fallback else E(f'the {co} team'),
        'DOMAIN': E(sp['domain']), 'CO_MARK': mark,
        'COVER_VISUAL': map_html(mk) if mk.get('count') else '', 'COVER_CLASS': '' if mk.get('count') and mk.get('regions') else ' noshot',   # map of the market or text only, never a placeholder
        'COVER_LINE': E(B['cover_line'].replace('{company}', co)), 'COVER_SUB': E(sp.get('cover_sub') or B.get('cover_sub', '')),
        'OFFER_HEAD': E(B['offer_head']), 'OFFER_BODY': E(B['offer_body']), 'OFFER_TAIL': E(sp.get('offer_tail', '')), 'STEPS': steps_html(),
        'MKT_COUNT': E(mk.get('count', '')), 'MKT_LABEL': E(mk.get('label', '')), 'MKT_CHIPS': ''.join(f'<span>{E(c)}</span>' for c in mk.get('chips', [])),
        'MKT_LINE': E(sp.get('market_line', '')),
        'SEGMENTS': ''.join(f'<div class="seg"><i>0{i+1}</i><div><b>{E(h)}</b><p>{E(x)}</p></div></div>' for i, (h, x) in enumerate(pk.get('segments', []))),
        'INS_HEAD': E(pk.get('insights_head', '')), 'INS_SUB': E(pk.get('insights_sub', '')), 'INS_SOURCE': E(pk.get('insights_source', '')),
        'INSIGHTS': ''.join(f'<div class="irow"><span class="kpi">{E(c["kpi"])}</span><div><b>{E(c["label"])}</b></div></div>' for c in pk.get('insights', [])),
        'OG_IMAGE': f"https://{B['cases_domain']}/assets/og/{E(sp['slug'])}.png" if os.path.exists(os.path.join(ROOT, 'assets', 'og', sp['slug'] + '.png')) else f"https://{B['cases_domain']}/assets/og.png",
        'PROOF_HEAD': E(B['proof_head']), 'CASES': cases_html(pk.get('sectors') or mk.get('sectors') or sp.get('sectors'), prefix, sp.get('cases_first', ''), sp.get('cases_allow')), 'OFFER_POINTS': ''.join(f'<li>{E(x)}</li>' for x in B['offer_points']), 'REFS': ''.join(f'<img src="{prefix}{E(r)}" alt="">' for r in B.get('refs', [])), 'LOGOS': logos_html(prefix),
        'TALK_HEAD': E(B['talk_head'].replace('{company}', co)), 'TALK_TEXT': E(B['talk_text']), 'BOOKING_URL': E(CAL_URL or B['booking_url']), 'BOOKING_HOST': E('leadconnectorhq.com/widget/booking' if CAL_URL else B['booking_host']),   # the open-apart link goes to the same calendar as the slide
        'CAL_WIDGET': E(B.get('calendar_widget') or ''), 'SENDER_NAME': E(B['sender_name']), 'SENDER_TITLE': E(B['sender_title']), 'TEAM_PHOTO': prefix + E(B['team_photo']),
        'TRACK_URL': E(B['track_url']), 'SLUG': E(sp['slug']), 'CLARITY_ATTR': clarity_attr(sp),
        'COVER_NOTE': E(sp.get('cover_note') or sp.get('base_note', '')), 'MARKET_NOTE': E(sp.get('market_note') or sp.get('base_market_note', '')),   # base_*: our plan only, no claim about the lead (level 2, no site)
    }
    out = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()
    if not (sp.get('cover_note') or sp.get('base_note')): out = re.sub(r'\s*<!--CNOTE-->.*?<!--/CNOTE-->', '', out, flags=re.S)
    if not (sp.get('market_note') or sp.get('base_market_note')): out = re.sub(r'\s*<!--MNOTE-->.*?<!--/MNOTE-->', '', out, flags=re.S)
    if not mk.get('count'):                            # no verified market number: no market slide, no map, never a placeholder
        out = re.sub(r'<!--MARKET-->.*?<!--/MARKET-->', '', out, flags=re.S)
    elif not pk.get('insights'):                       # market known, sector data not yet: the number alone
        out = re.sub(r'<div class="irows">.*?</div>\n', '', out, count=1, flags=re.S).replace('<div class="mgrid">', '<div class="mgrid solo">', 1)
    for k, v in slots.items():
        out = out.replace('{{' + k + '}}', v)
    assert '{{' not in out, 'unfilled slot: ' + out[out.index('{{'):out.index('{{') + 30]
    return out

def shared_css(page):
    """the <style> block is the same on every page: write it once to assets/css/<hash>.css and link it (a few KB per page instead of 26)"""
    m = re.search(r'<style>([\s\S]*?)</style>', page)
    if not m: return page
    key = hashlib.md5(m.group(1).encode()).hexdigest()[:10]
    f = os.path.join(ROOT, 'assets', 'css', key + '.css')
    if not os.path.exists(f):
        os.makedirs(os.path.dirname(f), exist_ok=True); open(f, 'w', encoding='utf-8', newline='\n').write(m.group(1))
    return shared_js(page[:m.start()] + f'<link rel="stylesheet" href="../assets/css/{key}.css">' + page[m.end():])

def shared_js(page):
    """the big inline <script> blocks (navigation, motion, tracking beacon) are the same on every page: write each once to
    assets/js/<hash>.js and load it in the same place, same order, not async (about 6.6 KB less per page).
    Small scripts stay inline (the phone class must run before the first paint)."""
    def sub(m):
        body = m.group(1)
        if len(body) < 500 or '{{' in body: return m.group(0)
        key = hashlib.md5(body.encode()).hexdigest()[:10]
        f = os.path.join(ROOT, 'assets', 'js', key + '.js')
        if not os.path.exists(f):
            os.makedirs(os.path.dirname(f), exist_ok=True); open(f, 'w', encoding='utf-8', newline='\n').write(body)
        return f'<script src="../assets/js/{key}.js"></script>'
    return re.sub(r'<script>([\s\S]*?)</script>', sub, page)

def clarity_attr(sp):
    """Analytics tags never carry a person's name: if the slug contains the lead's first name, /site.js sends the client tag only."""
    words = [w.lower() for w in re.split(r'\W+', sp.get('first_name') or '') if len(w) >= 3]
    return ' data-no-slug' if set(words) & set(sp['slug'].lower().split('-')) else ''

if __name__ == '__main__':
    for path in sys.argv[1:]:
        sp = json.load(open(path, encoding='utf-8'))
        out = shared_css(render(sp))
        d = os.path.join(ROOT, sp['slug']); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8', newline='\n').write(out)
        print('costruita', sp['slug'], '->', f"https://{B['cases_domain']}/{sp['slug']}/")
