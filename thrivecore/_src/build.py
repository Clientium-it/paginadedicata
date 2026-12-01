#!/usr/bin/env python3
"""Thrive Core M2 pages: one spec JSON -> <out>/<slug>/index.html + <out>/assets/.
Usage: python3 build.py specs/*.json --out <folder outside the repo>
Spec: slug, company, first (optional), fact, idea, evidence [{claim,url,quote}], revenue_m (F, M EUR, optional).
Benefit estimate = Gabriele Romoli formula (~/linkedin-campaigns/thrivecore-li/FORMULA_BENEFICIO_THRIVECORE.md).
No revenue_m -> the estimate slide shows no number."""
import html, json, os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ASSETS = os.path.join(HERE, '..', 'assets')
TPL = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()
TPL2 = open(os.path.join(HERE, 'template_v2.html'), encoding='utf-8').read()
CAL = 'https://api.leadconnectorhq.com/widget/booking/zTrHcP8y35AufO0QuBFO'
BAD = re.compile(r'[—–:!;]| - ')
SHARED = ('logo-thrivecore.svg', 'og.jpg', 'gabriele-romoli.jpg', 'gabriele-romoli-circle.jpg', 'tc-cantiere.jpg')
E = lambda s: html.escape(s, quote=False); A = lambda s: html.escape(s, quote=True)
fin = lambda s: s if s.endswith(('.', '?')) else s + '.'
eu = lambda x: f"{int(round(x)):,}".replace(',', '.')
k = lambda x: eu(round(x / 1000) * 1000)
pc = lambda x, d=1: f"{x:.{d}f}".replace('.', ',') + '%'
def art(x):
    p = pc(x); ip = int(x)
    return ('allo ' if ip == 0 else "all'" if ip in (1, 11) or p.startswith('8') else 'al ') + p
num = lambda x: (f"{x:g}").replace('.', ',')
def benefit(F):
    P = F * 1e6; G = round(13.75 + 0.75 * F); C = round(0.25 + F / 4)
    lo = dict(gare=G*88*35*.25, acq=P*.699*.005, tempo=P*.065*.75*.01, capi=C*220*(32/60)*15)
    hi = dict(gare=G*88*35*.50, acq=P*.699*.015, tempo=P*.065*.75*.03, capi=C*220*(32/60)*30)
    lo['tot'] = sum(lo.values()); hi['tot'] = sum(hi.values())
    assert abs(lo['tot'] - (770*G + .0039825*P + 1760*C)) < 1 and abs(hi['tot'] - (1540*G + .0119475*P + 3520*C)) < 1
    return P, G, C, lo, hi
BANDS = [(1, 2.5, 17000, 24000), (2.5, 5, 24000, 37000), (5, 10, 37000, 61000), (10, 20, 61000, 111000), (20, 50, 111000, 261000), (50, 100, 261000, 511000)]
def est_band(c, F):
    b = next(((lo, hi) for a, z, lo, hi in BANDS if F and a <= F < z), None)
    voci = ['Ore dell\'ufficio tecnico sulle gare', 'Acquisti e subappalti', 'Tempi di cantiere', 'Ore dei capicantiere']
    li = ''.join(f'<li>{E(v)}</li>' for v in voci)
    if not b:
        return f'''<div class="eyebrow">Il beneficio per {E(c)}</div>
  <h2>Quanto potreste recuperare ogni anno</h2>
  <div class="nonum"><p>Con i vostri numeri calcoliamo insieme quanto potreste recuperare ogni anno.</p><ul>{li}</ul></div>'''
    return f'''<div class="eyebrow">Il beneficio per {E(c)} <span class="tag">Stima prudente</span></div>
  <h2>Quanto potreste recuperare ogni anno</h2>
  <div class="band2"><div class="rng"><i>Recupero annuo stimato</i><b>da {eu(b[0])} a {eu(b[1])} €</b><span>Stima prudente sull'anno, da rifare insieme con i vostri numeri.</span></div>
  <div class="vv"><p>Dove si recupera</p><ul>{li}</ul><p class="how">La fascia dipende dal fatturato dell'ultimo bilancio. In call la ricalcoliamo con i vostri dati reali.</p></div></div>'''
def est_placeholder(c, F):
    X = lambda t: f'<mark class="phd">{t}</mark>'
    rows = [('Gare', "ore dell'ufficio tecnico risparmiate sulle gare studiate in un anno"), ('Acquisti', 'risparmio sugli acquisti di commessa'),
            ('Tempo', 'tempo recuperato nel ribattere e controllare i dati'), ('Capicantiere', 'tempo dei capicantiere recuperato ogni giorno')]
    tr = ''.join(f'<tr><td><b>{a}</b><small>{E(b)}</small></td><td class="n">{X("[XX.XXX €]")}</td><td class="n">{X("[XX.XXX €]")}</td></tr>' for a, b in rows)
    return f'''<div class="eyebrow">Il beneficio per {E(c)} <span class="tag">Stima</span></div>
  <h2>Circa {X("[XXX.XXX €]")} l'anno nella stima prudente, circa {X("[XXX.XXX €]")} in quella attesa</h2>
  <div class="est">
    <div class="tot">
      <div class="tb"><i>Stima prudente</i><b>{X("[XXX.XXX €]")}</b><span>l'anno, pari a {X("[X,X%]")} della produzione</span></div>
      <div class="tb a"><i>Stima attesa</i><b>{X("[XXX.XXX €]")}</b><span>l'anno, pari a {X("[X,X%]")} della produzione</span></div>
    </div>
    <div><table class="tbl"><tr><th>Come si calcola</th><th class="n">Prudente</th><th class="n">Attesa</th></tr>{tr}
    <tr class="sum"><td>Totale annuo</td><td class="n">{X("[XXX.XXX €]")}</td><td class="n">{X("[XXX.XXX €]")}</td></tr></table>
    <p class="how">È una stima, non un preventivo. Parte da una produzione di circa {num(round(F,1))} milioni di euro (fatturato dell'ultimo bilancio) e usa i valori della fascia di fatturato, che in call verifichiamo con i vostri numeri reali.</p></div>
  </div>'''
def est_html(c, F):
    if not F:
        return f'''<div class="eyebrow">Il beneficio per {E(c)}</div>
  <h2>Quanto vale per voi, calcolato sui vostri numeri</h2>
  <div class="nonum"><p>Per stimare il beneficio annuo partiamo dal fatturato dell'ultimo bilancio e guardiamo quattro voci, una per una.</p>
  <ul><li>Le ore dell'ufficio tecnico sulle gare</li><li>Gli acquisti di commessa</li><li>Il tempo che oggi va nel ribattere i dati</li><li>Il lavoro dei capicantiere</li></ul>
  <p>Se le interessa, la stima con i numeri di {E(c)} gliela preparo prima della call.</p></div>'''
    P, G, C, lo, hi = benefit(F)
    rows = [('Gare', f'{G} gare studiate in un anno, 88 ore ciascuna a 35 € l\'ora, con il 25% di tempo risparmiato (prudente) o il 50% (atteso)', 'gare'),
            ('Acquisti', 'il 69,9% della produzione in acquisti, con un risparmio dello 0,5% (prudente) o dell\'1,5% (atteso)', 'acq'),
            ('Tempo', 'il 6,5% della produzione per il 75%, con un recupero dell\'1% (prudente) o del 3% (atteso)', 'tempo'),
            ('Capicantiere', f'{C} capicantiere, 220 giorni l\'anno, 32 minuti al giorno a 15 € (prudente) o 30 € (atteso) l\'ora', 'capi')]
    tr = ''.join(f'<tr><td><b>{a}</b><small>{E(b)}</small></td><td class="n"><span class="ca">circa </span>{k(lo[x])} €</td><td class="n"><span class="ca">circa </span>{k(hi[x])} €</td></tr>' for a, b, x in rows)
    return f'''<div class="eyebrow">Il beneficio per {E(c)} <span class="tag">Stima</span></div>
  <h2>Circa {k(lo['tot'])} € l'anno nella stima prudente, circa {k(hi['tot'])} € in quella attesa</h2>
  <div class="est">
    <div class="tot">
      <div class="tb"><i>Stima prudente</i><b>circa {k(lo['tot'])} €</b><span>l'anno, pari {art(lo['tot']/P*100)} della produzione</span></div>
      <div class="tb a"><i>Stima attesa</i><b>circa {k(hi['tot'])} €</b><span>l'anno, pari {art(hi['tot']/P*100)} della produzione</span></div>
    </div>
    <div><table class="tbl"><tr><th>Come si calcola</th><th class="n">Prudente</th><th class="n">Attesa</th></tr>{tr}
    <tr class="sum"><td>Totale annuo</td><td class="n"><span class="ca">circa </span>{k(lo['tot'])} €</td><td class="n"><span class="ca">circa </span>{k(hi['tot'])} €</td></tr></table>
    <p class="how">È una stima, non un preventivo. Parte da una produzione di circa {num(round(F,1))} milioni di euro (fatturato dell'ultimo bilancio) e usa parametri medi del settore, che in call verifichiamo con i vostri numeri reali.</p></div>
  </div>'''
SECTOR = {
 'edilizia': dict(
  H1="L'AI dentro gare, commesse e cantieri di",
  RPANEL=[("Computi dai PDF di gara","pronti in Excel, totali riconciliati"),("Margine e SAL in corso d'opera","visibili mentre il cantiere lavora"),("Mezzi, noleggi, DDT, manutenzioni","in un unico sistema"),("Sul gestionale che usate già","senza cambiarlo")],
  CARDS=[("Gare","I computi estratti dai PDF di gara","Il computo metrico passa dal PDF a Excel in automatico, con i totali che tornano al centesimo e i prezzari che usate."),("Commesse","Margine e SAL visibili durante la commessa","Costi e avanzamento si leggono mentre il cantiere lavora, non a consuntivo."),("Cantieri","Parco mezzi, noleggi, DDT e manutenzioni","Un solo sistema per sapere dove sono i mezzi, cosa costano e quando vanno in officina.")],
  CLAIM2="Partiamo da come lavora oggi il vostro ufficio tecnico e costruiamo lo strumento intorno a quello, senza cambiare i programmi che avete.",
  CTA_H2="Partiamo da una vostra gara o da un vostro cantiere", CTA_Q="Le propongo una breve call in cui prendiamo una gara che state studiando o una commessa aperta e le mostro cosa cambierebbe, con i vostri documenti.", SIG="Software su misura e AI per l'edilizia · thrivecore.it"),
 'manifattura': dict(
  H1="L'AI dentro commesse, magazzino e manutenzioni di",
  RPANEL=[("Margine di commessa","visibile mentre la macchina è in produzione"),("DDT e documenti di trasporto","letti e registrati in automatico"),("Magazzino e ricambi","sempre allineati alle commesse"),("Sul gestionale che usate già","senza cambiarlo")],
  CARDS=[("Commesse","Il margine di ogni commessa durante la produzione","Costi di materiali, ore e varianti si leggono mentre la macchina è in officina, non a consuntivo."),("DDT e magazzino","DDT e movimenti di magazzino senza ribattitura","I documenti di trasporto entrano nel gestionale in automatico e il magazzino resta allineato alle commesse."),("Manutenzioni","Interventi e ricambi delle macchine installate","Un solo sistema per sapere quali interventi sono aperti, quali ricambi servono e cosa costano.")],
  CLAIM2="Partiamo da come lavorano oggi il vostro ufficio tecnico e il vostro magazzino e costruiamo lo strumento intorno a quello, senza cambiare i programmi che avete.",
  CTA_H2="Partiamo da una vostra commessa", CTA_Q="Le propongo una breve call in cui prendiamo una commessa aperta e le mostro cosa cambierebbe, con i vostri documenti.", SIG="Software su misura e AI · thrivecore.it"),
}
def sector_vals(k):
    x = SECTOR[k]
    rp = '\n'.join(f'    <div><b>{E(a)}</b><span>{E(b)}</span></div>' for a, b in x['RPANEL'])
    cards = '<div class="cols">' + ''.join(f'\n    <div class="card"><i>{E(a)}</i><b>{E(b)}</b><span>{E(c)}</span></div>' for a, b, c in x['CARDS']) + '\n  </div>'
    return {'H1': E(x['H1']), 'RPANEL': rp, 'CARDS': cards, 'CLAIM2': E(x['CLAIM2']), 'CTA_H2': E(x['CTA_H2']), 'CTA_Q': E(x['CTA_Q']), 'SIG': E(x['SIG'])}
def render(sp):
    c, first, slug = sp['company'].strip(), (sp.get('first') or '').strip(), sp['slug']
    fact, idea = (sp.get('fact') or '').strip(), (sp.get('idea') or '').strip()
    if not (fact and idea and sp.get('evidence')): raise ValueError(f'{slug}: needs fact, idea and evidence')
    for t in (c, first, fact, idea):
        if BAD.search(t): raise ValueError(f'{slug}: copy rule broken in {t!r}')
    prep = f'{first} di {c}' if first else c
    est = est_band(c, sp.get('revenue_m')) if sp.get('layout') == 'v2' else est_placeholder(c, sp.get('revenue_m')) if sp.get('placeholder') else est_html(c, sp.get('revenue_m'))
    body = re.sub(r'<[^>]+>', ' ', est + ' '.join(str(v) for v in sector_vals(sp.get('sector', 'edilizia')).values()))
    if BAD.search(html.unescape(body)): raise ValueError(f'{slug}: copy rule broken in estimate')
    vals = {'COMPANY': E(c), 'COMPANY_ATTR': A(c), 'PREP': E(prep), 'PREP_ATTR': A(prep), 'FACT': E(fin(fact)), 'IDEA': E(fin(idea)), 'EST': est,
            'LEAD_CSS': 'h1{font-size:40px}' if len(c) > 30 else '', 'CLARITY_ATTR': '', **sector_vals(sp.get('sector', 'edilizia'))}
    vals['CAL'] = CAL
    vals['COVER'] = sp.get('cover', 'cantiere')
    return re.sub(r'\{\{(\w+)\}\}', lambda m: vals[m.group(1)], TPL2 if sp.get('layout') == 'v2' else TPL)
def main():
    args = sys.argv[1:]; i = args.index('--out'); out = os.path.abspath(os.path.expanduser(args[i + 1])); specs = args[:i] + args[i + 2:]
    if os.path.realpath(out).startswith(os.path.realpath(os.path.expanduser('~/paginadedicata'))): sys.exit('out is inside the published repo: refused')
    os.makedirs(f'{out}/assets', exist_ok=True)
    for f in SHARED:
        if os.path.exists(os.path.join(ASSETS, f)): shutil.copy(os.path.join(ASSETS, f), f'{out}/assets/{f}')
    done, bad = [], 0
    for p in specs:
        sp = json.load(open(p, encoding='utf-8'))
        try: page = render(sp)
        except ValueError as e: print('REFUSED', e); bad += 1; continue
        os.makedirs(f"{out}/{sp['slug']}", exist_ok=True)
        open(f"{out}/{sp['slug']}/index.html", 'w', encoding='utf-8').write(page); done.append(sp['slug'])
    json.dump({'built': done}, open(f'{out}/result.json', 'w'))
    print(len(done), 'pages in', out, '|', bad, 'refused'); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
