#!/usr/bin/env python3
"""Deals out the choices for one state language before anyone writes it.
Usage: deal.py CODE   (settings in tools/languages.json)  -> deal/CODE.tsv and deal/CODE.md"""
import json,os,sys,random,subprocess,tempfile,zlib,collections
H=os.path.dirname(os.path.abspath(__file__));D=os.path.join(H,'..');C=os.path.join(D,'..')
sys.path.insert(0,H)
W=[l.rstrip('\n').split('\t') for l in open(D+'/wordlist.tsv')][1:]
INH={'sheltered':(.96,.85,.7,.5),'ordinary':(.95,.76,.45,.2),'heavy':(.9,.5,.16,.06),'two-storey':(.93,.68,.3,.1),'conquerors':(.8,.6,.35,.2),'coiner':(.96,.8,.6,.35),'mixed':(.7,.35,.15,.05)}
MIX={'sheltered':(.4,.4,.2),'ordinary':(.28,.34,.38),'heavy':(.12,.16,.72),'two-storey':(.18,.27,.55),'conquerors':(.2,.2,.6),'coiner':(.3,.55,.15),'mixed':(.05,.1,.85)} # drift, coin, loan
VH={'sheltered':.45,'ordinary':.8,'heavy':.93,'two-storey':.85,'conquerors':.85,'coiner':.3,'mixed':.95}
def bank(n): return {r[0]:r for r in (l.rstrip('\n').split('\t') for l in open(f'{D}/roots/F{int(n):02d}.tsv')) if r[0]!='id'}
def forms(n,rules):
    """proto -> branch forms for a whole bank"""
    b=bank(n)
    if not rules or not os.path.exists(rules): return b,{}
    with tempfile.NamedTemporaryFile('w',suffix='.tsv',delete=False) as f:
        for r in b.values(): f.write(r[2]+'\t'+r[0]+'\n')
    o=subprocess.run([sys.executable,C+'/sca.py',rules,f.name],capture_output=True,text=True); os.unlink(f.name)
    if o.returncode: sys.exit(o.stderr)
    return b,{x.split('\t')[2]:x.split('\t')[1] for x in o.stdout.split('\n') if x.count('\t')>1}
def brules(br):
    n=int(br.split('.')[0]); return f'{C}/sound-changes/F{n:02d}/{br}.rules'
def main(code):
    cfg=json.load(open(H+'/languages.json'))[code]; fam,br=code.split('.')[0],'.'.join(code.split('.')[:2])
    b,f=forms(fam,brules(br)); pr=cfg['profile']; rng=random.Random(zlib.crc32(code.encode()))
    lend={}
    def lender(dom,mean):
        w=dict(cfg['lenders'].get('*',{}))
        for k,v in cfg['lenders'].items():
            if k!='*' and (dom in k.split('|') or mean in k.split('|')): w={a:c*.25 for a,c in w.items()}; w.update(v)
        k=list(w); return rng.choices(k,[w[x] for x in k])[0]
    def lform(l,i):
        if not l.replace(".","").isdigit(): return ''
        if l not in lend: lend[l]=forms(l.split('.')[0],brules('.'.join(l.split('.')[:2])))
        B,Fm=lend[l]; return (f"{l} {Fm.get(i,'')} (< *{B[i][2]})" if i in B else l+' (coin a form in its sounds)')
    out=[];cnt=collections.Counter()
    for r in W:
        i,mean,dom,tier,bor,cond=r
        if cond in('sea','sea or river','dry','cold','rainforest','volcanic') and not (set(cond.replace(' or ',' ').split())&set(cfg['land'])): continue
        if cond=='non-human speakers' and not cfg.get('species'): continue
        if tier=='species' or dom.startswith('state religion') or dom.startswith('second faith'): d='from file'; h=''
        elif tier in('everyday','society') and rng.random()<cfg.get('skip',.12) and bor!='very low': continue
        else:
            cls=['very low','low','mid','high'].index(bor) if bor!='very high' else 4
            brng=random.Random(zlib.crc32((br+i).encode())); x=brng.random()  # shared by all sisters in the branch
            y=rng.random(); p=INH[pr][cls] if cls<4 else 0
            keep=(x<p**.65 and y<p**.35) and i in b
            if b.get(i,['','','',''])[3].startswith('attested'): keep=x<max(p,.88) or cfg.get('fixed')
            h=''
            if keep: d='inherit'
            else:
                z=rng.random(); m=MIX[pr]
                if cls==4: d='loan' if z<VH[pr] else 'coin'
                elif cls==0: d='drift' if z<.55 else 'coin' if z<.8 else 'loan'
                else: d='drift' if z<m[0] else 'coin' if z<m[0]+m[1] else 'loan'
                if d=='loan': l=lender(dom,mean); d='loan '+l; h=lform(l,i)
        cnt[d.split()[0]]+=1
        out.append((i,mean,dom,tier,d,b[i][2] if i in b else '',f.get(i,''),h))
    with open(f'{D}/deal/{code}.tsv','w') as o:
        o.write('id\tmeaning\tdomain\ttier\tdeal\tfamily root\tbranch form\tlender form\n'); [o.write('\t'.join(x)+'\n') for x in out]
    cx=[l.rstrip('\n') for l in open(D+'/colex.tsv')]; dr=[l.rstrip('\n').split('\t') for l in open(D+'/drift.tsv')][1:]
    use=json.load(open(D+'/deal/used.json')) if os.path.exists(D+'/deal/used.json') else {}
    use={k:v for k,v in use.items() if k!=code}; seen=collections.Counter(x for v in use.values() for x in v)
    def pick(L,n,key): return sorted(sorted(L,key=key),key=lambda x:(seen[str(x)],rng.random()))[:n]
    A=pick(cx,26,str); B=pick(dr,34,str); use[code]=[str(x) for x in A+B]; json.dump(use,open(D+'/deal/used.json','w'),ensure_ascii=False)
    with open(f'{D}/deal/{code}.md','w') as o:
        o.write(f'# Dealt choices for {code}\n\nProfile: {pr}. Rows: {len(out)}. '+', '.join(f'{k} {v}' for k,v in cnt.most_common())+'\n\n## One word for both\n\n')
        o.write('\n'.join('- '+x.replace('\t',' = ') for x in A)+'\n\n## Paths of drift to use\n\n'+'\n'.join(f'- {x[0]} > {x[1]} ({x[2]})' for x in B)+'\n')
    print(code,len(out),dict(cnt),collections.Counter(x[4] for x in out if x[4].startswith('loan')))
if __name__=='__main__': [main(c) for c in sys.argv[1:]]
