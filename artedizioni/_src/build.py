"""Artedizioni per-lead pages. Usage: python3 build.py specs/*.json --out <folder outside the repo>
Spec: slug, company, first, fatto (after "Ho visto che", no final dot), prob, t1, t2, evidence. Text only from copy_artedizioni_li_v1.txt."""
import json,sys,os,re,html
H=os.path.dirname(os.path.abspath(__file__)); TPL=open(f'{H}/template.html').read()
BAD=re.compile(r'[—–:!;]| - ')
CAL=''  # booking link from Steven; until then the page shows a placeholder box
def render(sp):
    g=lambda k:(sp.get(k) or '').strip()
    c,first,slug=g('company'),g('first'),sp['slug']; fatto=g('fatto').rstrip('.'); prob=g('prob'); t1,t2=g('t1').strip('"«»“”'),g('t2').strip('"«»“”')
    if not sp.get('evidence') and not sp.get('sample'): raise ValueError(f'{slug}: claim with no evidence')
    for t in (c,first,fatto,prob,t1,t2):
        if not t: raise ValueError(f'{slug}: empty field')
        if BAD.search(t): raise ValueError(f'{slug}: copy rule broken in {t!r}')
    if first.lower() in slug.split('-'): raise ValueError(f'{slug}: slug holds the first name')
    E=html.escape
    cal=(f'<a class="bk" href="{E(CAL)}" target="_blank" rel="noopener">Prenota la call</a>' if CAL else '<div class="calph">Qui va il calendario di Arianna</div>')
    v={'CO':E(c),'PREP':E(f'{first} di {c}'),'FATTO':E(fatto[0].lower()+fatto[1:] if fatto[:2].istitle() and not fatto.startswith(c) else fatto),'PROB':E(prob if prob.endswith(('.','?')) else prob+'.'),'T1':E(t1),'T2':E(t2),'SLUG':slug,'CAL':cal}
    return re.sub(r'\{\{(\w+)\}\}',lambda m:v[m.group(1)],TPL)
def main():
    a=sys.argv[1:]; i=a.index('--out'); out=os.path.abspath(a[i+1]); specs=a[:i]+a[i+2:]; n=0
    for f in specs:
        sp=json.load(open(f))
        try: p=render(sp)
        except ValueError as e: print('REFUSED',e); continue
        os.makedirs(f"{out}/{sp['slug']}",exist_ok=True); open(f"{out}/{sp['slug']}/index.html",'w').write(p); n+=1
    print(n,'pages in',out)
main()
