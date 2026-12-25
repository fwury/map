#!/usr/bin/env python3
"""Root banks: for each family, a proto-root for every meaning old enough to be inherited.
Attested proto words (sound-changes/Fnn/proto.tsv) are kept; the rest are generated from the family's own
syllable parts, so that no writer's habits enter. Usage: bank.py [family numbers]  -> roots/Fnn.tsv"""
import os,re,random,sys,unicodedata,glob,collections
H=os.path.dirname(os.path.abspath(__file__)); D=os.path.join(H,'..'); SC=os.path.join(D,'..','sound-changes')
W=[l.rstrip('\n').split('\t') for l in open(D+'/wordlist.tsv')][1:]
VERBDOM={'body actions and states','movement and position','handling and work','mind and speech','being and becoming','farm work','workings of magic'}
def norm(s): return re.sub(r'^(a|the|to|be) ','',re.sub(r'\(.*?\)','',s).strip().lower())
ALIAS={'great moon':'the great moon','small moon':'the small moon','he, she':'he, she, it','i':'i','we':'we (with you)','you':'you (one)','god':'power, god','temple':'temple','river':'river','sheep':'sheep','earth':'earth, ground','ghost':'remnant, ghost','oil tree':'oil tree','oil-fruit':'oil tree','cold':'cold','breath':'breath','mana':'mana, as common people name it','pine':'the main timber tree here','stranger':'stranger','forebear':'ancestor','grandparent':'grandparent','chief':'ruler','fog':'fog, mist','big':'big','great':'big','bow':'bow','old':'old (of things)','spouse':'husband','skin':'skin, hide','cow':'cow','be':'be, exist','burn':'burn (something)'}
idx={}
for r in W:
    idx[norm(r[1])]=r[0]
    for p in re.split(r'[,;]',r[1]): idx.setdefault(norm(p),r[0])
def meaning(g):
    g=re.sub(r'["“”]','',g)
    for p in [g]+re.split(r'[;,/]',g):
        q=norm(p); q=norm(ALIAS.get(q,q))
        if q in idx: return idx[q]
VOW='aeiouyəɨʉøœæɑɔɛɪʊɯɤʌıɵɐ'
nfd=lambda s:unicodedata.normalize('NFD',s); nfc=lambda s:unicodedata.normalize('NFC',s)
def split(w):  # -> list of alternating (C,V) runs
    out=[]; cur='';t=None
    for g in re.findall(r'.[\u0300-\u036fʰʷʲːˤⁿ·¹²³⁴⁵˥˦˧˨˩]*',nfd(w)):
        k='V' if g[0].lower() in VOW else 'C'
        if k!=t and cur: out.append((t,cur)); cur=''
        cur+=g; t=k
    if cur: out.append((t,cur))
    return out
def build(n):
    rng=random.Random(9000+n); f=f'{SC}/F{n:02d}/proto.tsv'; att={}; words=[]
    src=[f]+([f'{D}/../languages/F03/lexicon.tsv'] if n==3 else [])
    for fn in src:
        for l in open(fn):
            if l.startswith('#') or '\t' not in l: continue
            w,g=l.rstrip('\n').split('\t')[:2]; words.append((w,g)); m=meaning(g)
            if m and m not in att: att[m]=(w,g)
    for p in glob.glob(D+'/../../../encyclopedia/lore/languages/families/langfam-*.md'):   # words only in the article's proto tables
        t=open(p).read()
        if not re.search(r'title: Family %d\b'%n,t): continue
        b=re.split(r'\n## The branches|\n### Branch ',t.split('/languages -->')[1])[0]
        for w,g in re.findall(r'\n\| \\\*\*([^*|]+)\* \| ([^|]+) \|',b):
            m=meaning(g)
            if m and m not in att and len(w.split())==1 and len(g)<40 and not w.startswith('-') and w[0].islower()|(n in(7,14,37)): att[m]=(w,g); words.append((w,g))
    mono=[(w,g) for w,g in words if not re.search(r'[ (+]',w) and '-' not in w.strip('-')]
    pat={'v':[],'n':[]}; ini=[];med=[];fin=[]
    hy=any(w.endswith('-') for w,_ in mono)
    for w,g in mono:
        s=split(w.strip('-'))
        if not any(k=='V' for k,_ in s) or len(s)>6: continue
        pat['v' if w.endswith('-') else 'n'].append(s)
        ini.append(s[0][1] if s[0][0]=='C' else ''); 
        if s[-1][0]=='C': fin.append(s[-1][1])
        med+=[c for k,c in s[1:-1] if k=='C']
    if len(pat['v'])<8: pat['v']=pat['n']
    if len(pat['n'])<8: pat['n']=pat['v']
    used={nfc(w.strip('-').lower()) for w,_ in words}; rows=[]
    # flatten consonant frequencies a little so that common segments do not dominate
    def soft(L):
        c=collections.Counter(L); k=sorted(c); return k,[c[x]**.6 for x in k]
    I,M,Fi=soft(ini),soft(med or ini),soft(fin or [''])
    SIB=[set('sz'),set('šž'),set('ṣẓ')]
    for r in W:
        i,mean,dom,tier,bor,cond=r
        if i in att: rows.append((i,mean,att[i][0],'attested: '+att[i][1])); continue
        if tier in('faith','species') or bor=='very high' or 'here' in mean.split() or ' own ' in mean or '(own row' in mean or 'learned' in dom or dom.startswith('new things') or dom.startswith('words that finish') or dom=='peoples of the world': continue
        v=dom in VERBDOM
        for _ in range(500):
            s=rng.choice(pat['v' if v else 'n']); w=''
            for j,(k,x) in enumerate(s):
                if k=='V': w+=x
                else:
                    P=I if j==0 else Fi if j==len(s)-1 else M
                    if j==0 and '' in P[0]:
                        P=([a for a in P[0] if a],[b for a,b in zip(*P) if a])
                    w+=rng.choices(P[0],P[1])[0]
            w=nfc(w)
            sib=[q for q in range(3) if set(w)&SIB[q] or (q==1 and re.search('sh|zh',w))]
            if n==16 and len(sib)>1: continue
            if n==3 and re.search('[ıaou]',w) and re.search('[eöü]',w): continue
            if w.lower() in used or len(split(w))<2: continue
            break
        used.add(w.lower()); rows.append((i,mean,w+('-' if v and hy else ''),'bank'))
    fix={}   # roots replaced by the writers of finished languages: sister languages follow them
    for q in sorted(glob.glob(f'{D}/../languages/F{n:02d}/*.newroots.tsv')):
        for l in open(q):
            c=l.rstrip('\n').split('\t')
            if len(c)>2 and c[0].isdigit() and c[2].strip() and c[0] not in fix: fix[c[0]]=c[2].strip().lstrip('*')
    rows=[(r[0],r[1],fix[r[0]],'attested: fixed by '+'a finished language') if r[0] in fix else r for r in rows]
    with open(f'{D}/roots/F{n:02d}.tsv','w') as o:
        o.write('id\tmeaning\tproto\tsource\n'); [o.write('\t'.join(x)+'\n') for x in rows]
    return len(att),len(words),len(rows)
if __name__=='__main__':
    ns=[int(x) for x in sys.argv[1:]] or [int(p[-2:]) for p in sorted(glob.glob(SC+'/F??'))]
    for n in ns: a,b,c=build(n); print(f'F{n:02d} attested {a}/{b} rows {c}',end=' | ')
