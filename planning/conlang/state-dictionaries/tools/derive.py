#!/usr/bin/env python3
"""Builds a language's dictionary from the dealt roots, the writer's choices and the sound laws.
Usage: derive.py CODE
Reads  ../languages/Fnn/CODE.rules        ordered sound laws, branch -> local language
       ../languages/Fnn/CODE.choices.tsv  id, form, stage, class, origin, note   (one line per word that is not plain inheritance;
                                          id may be several joined by '+': one word for several meanings;
                                          extra words not on the list: id 'x1', 'x2' ... with 'meaning = ...' at the start of the note)
         stage: proto  = form is in the family's proto-language (all laws apply)
                branch = form as it stood in the branch language (the CODE.rules apply)
                late   = form as it is today (no laws)
                same   = another word already in the dictionary covers it; form = that word's id
                gap    = no word; the note says what people say instead
       ../languages/Fnn/CODE.states.tsv   state, id, form, note   (words that differ in one state's standard; id 'x..' allowed)
       ../languages/Fnn/states/Snnn.rules sound differences of that standard, applied to today's forms
Writes ../languages/Fnn/CODE.dict.tsv and ../languages/Fnn/states/Snnn.tsv, and prints a check."""
import sys,os,subprocess,tempfile,re,collections,glob,unicodedata
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
from deal import brules,bank,D,C
CL={'qualities':'quality','colours':'quality','body actions and states':'verb','movement and position':'verb','handling and work':'verb','mind and speech':'verb','being and becoming':'verb','farm work':'verb','workings of magic':'verb','pronouns and small words':'small word','numbers and measure':'number'}
NOUN={'plough (noun)','hoe','sickle','harvest','millstone','sack','furrow','scarecrow, field guard'}
def run(rules,L):
    if not L: return []
    with tempfile.NamedTemporaryFile('w',suffix='.tsv',delete=False) as f: f.write(''.join(f'{w}\tk{i}\n' for i,w in enumerate(L)))
    o=subprocess.run([sys.executable,C+'/sca.py',rules,f.name],capture_output=True,text=True); os.unlink(f.name)
    if o.returncode: sys.exit(rules+': '+o.stderr)
    d={}
    for x in o.stdout.split('\n'):
        p=x.split('\t')
        if len(p)>2: d[p[2]]=p[1]
    return [d[f'k{i}'] for i in range(len(L))]
def main(code):
    n=int(code.split('.')[0]); br='.'.join(code.split('.')[:2]); P=f'{C}/languages/F{n:02d}/'; 
    deal=[l.rstrip('\n').split('\t') for l in open(f'{D}/deal/{code}.tsv')][1:]; M={r[0]:r for r in deal}
    b=bank(n); R=P+code+'.rules'; rows={}; warn=[]
    for r in (l.rstrip('\n').split('\t') for l in open(D+'/wordlist.tsv')):
        if r[0] not in M and r[0]!='id': M[r[0]]=[r[0],r[1],r[2],r[3],'skipped','','','']
    items=[]  # id, form, stage, class, origin, note
    chosen=set()
    for l in open(P+code+'.choices.tsv'):
        if l.startswith('#') or not l.strip() or l.startswith('id\t'): continue
        c=(l.rstrip('\n').split('\t')+['']*6)[:6]
        if c[2] not in('proto','branch','late','same','gap'): warn.append('bad stage: '+l.strip()[:90]); continue
        for i in c[0].split('+'):
            if i in chosen: warn.append('chosen twice: '+i)
            if not i.startswith('x') and i not in M: warn.append('unknown id '+i)
            chosen.add(i)
        items.append(c)
    miss=[]
    for r in deal:
        if r[0] in chosen: continue
        if r[4]=='inherit': items.append([r[0],r[5],'proto','','inherited from *'+r[5],''])
        else: miss.append(f'{r[0]} {r[1]} [{r[4]}]')
    a=[x for x in items if x[2]=='proto']; 
    ba=run(brules(br),[x[1] for x in a]) if os.path.exists(brules(br)) else [x[1] for x in a]
    for x,y in zip(a,ba): x.append(y)
    bb=[x for x in items if x[2]=='branch']; [x.append(x[1]) for x in bb]
    both=a+bb
    for x,y in zip(both,run(R,[x[6] for x in both])): x.append(y)
    for x in items:
        if x[2]=='late': x+=['',x[1]]
    F={}
    for x in items:
        if x[2] in('same','gap'): continue
        for i in x[0].split('+'): F[i]=x[7]
    out=[]
    for x in items:
        ids=x[0].split('+'); i0=ids[0]
        if i0.startswith('x'): m=re.match(r'meaning = ([^;]+)',x[5]); mean=m[1] if m else '?'; dom='extra'
        else: mean='; '.join(M[i][1] for i in ids if i in M); dom=M[i0][2] if i0 in M else ''
        form={'gap':'—'}.get(x[2]) or (F.get(x[1],'?') if x[2]=='same' else x[7])
        if form=='?': warn.append('same points nowhere: '+x[0]+' -> '+x[1])
        out.append([x[0],form,x[3] or ('noun' if mean in NOUN else CL.get(dom,'noun')),mean,dom,x[4],x[6] if len(x)>6 else '',x[5]])
    out.sort(key=lambda r:(r[0].startswith('x'),r[0]))
    with open(P+code+'.dict.tsv','w') as o:
        o.write('id\tword\tclass\tmeaning\tdomain\torigin\tolder form\tnote\n'); [o.write('\t'.join(r)+'\n') for r in out]
    # check
    print(f'{code}: {len(out)} entries, {len({r[1] for r in out})} different words')
    print('origins:',dict(collections.Counter((r[5].split() or ['none'])[0].strip(':;,').lower() for r in out).most_common(14)))
    if miss: print(f'NOT YET CHOSEN ({len(miss)}):',' | '.join(miss[:60]))
    hom=collections.defaultdict(set); [hom[r[1]].add(r[0]) for r in out if r[1]!='—' and 'same' not in r[7]]
    same={x[0]:x[1] for x in items if x[2]=='same'}
    H2={w:[(M[i.split('+')[0]][1] if i.split('+')[0] in M else i) for i in s if i not in same] for w,s in hom.items()}
    H2={w:s for w,s in H2.items() if len(s)>1}; print(f'homophones {len(H2)}:',' | '.join(f'{w}: '+', '.join(s) for w,s in list(H2.items())[:45]))
    if warn: print('WARN:',' | '.join(warn[:40]))
    seg=collections.Counter(unicodedata.normalize('NFC',''.join(r[1] for r in out)).lower()); print('letters:',' '.join(f'{k}{v}' for k,v in seg.most_common()))
    ln=[len(r[1]) for r in out if r[1]!='—']; print('mean length %.1f, longest:'%(sum(ln)/len(ln)),sorted((r[1] for r in out),key=len)[-8:])
    # states
    st=collections.defaultdict(dict); sx=collections.defaultdict(list)
    if os.path.exists(P+code+'.states.tsv'):
        for l in open(P+code+'.states.tsv'):
            c=(l.rstrip('\n').split('\t')+['']*4)[:4]
            if c[0].lower() in('state','') or c[0].startswith('#'): continue
            st[int(c[0].strip('S'))][c[1]]=(c[2],c[3])
    os.makedirs(P+'states',exist_ok=True)
    for f in glob.glob(P+'states/S*.rules'): 
        s=int(re.search(r'S(\d+)',f)[1]); st.setdefault(s,{}) if open(f).readline().find(code)>=0 else None
    base=[r for r in out if r[1]!='—']
    for s in sorted(st):
        f=P+f'states/S{s:03d}.rules'; L=run(f,[r[1] for r in base]) if os.path.exists(f) else [r[1] for r in base]
        ch=0;df=0
        with open(P+f'states/S{s:03d}.tsv','w') as o:
            o.write(f'# State {s}: standard of {code}\nid\tword\tclass\tmeaning\torigin\tnote\n')
            for r,w in zip(base,L):
                hit=next((st[s][i] for i in [r[0]]+r[0].split('+') if i in st[s]),None)
                if hit: w,df=hit[0],df+1
                elif w!=r[1]: ch+=1
                o.write('\t'.join([r[0],w,r[2],r[3],hit[1] if hit else r[5],'differs from the common word '+r[1] if hit else r[7]])+'\n')
            for i,(w,nt) in st[s].items():
                if not any(i in r[0].split('+') for r in base): o.write(f'{i}\t{w}\t\t{M[i][1] if i in M else (re.match(r"meaning = ([^;]+)",nt) or [0,""])[1]}\t{nt}\tonly here\n')
        print(f'  state {s}: {df} different words, {ch} words with another sound ({100*(ch)/len(base):.0f} %)')
if __name__=='__main__': [main(c) for c in sys.argv[1:]]
