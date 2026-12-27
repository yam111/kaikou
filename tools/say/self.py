# 整理 self.mjs 的結果：平均幾分、哪幾個音最常被冤枉
import json, collections, math, sys
sys.stdout.reconfigure(encoding='utf-8')
only, name = (sys.argv[1:] + ['', ''])[:2]                               # python tools/say/self.py [en 名稱]
for lang,c,w in (('ja',-3,1.5),('en',-4,2)):
    if only not in ('', lang): continue
    D=[x for x in json.load(open('C:/tmp/kaikou/pron/cal_%s%s.json'%(lang, name and '_' + name),encoding='utf-8')) if x[2]]
    q=lambda s:1/(1+math.exp(-max(-60,min(60,(s-c)/w))))
    pts=[]; red=n=ur=un=0; W=collections.defaultdict(lambda:[0,0,collections.Counter()])
    for h,t,ph,each,al,u in D:
        us=[o for o in u if o]; pts.append(100*(sum(o[0] for o in us)/len(us) if lang=='ja' else al)); un+=len(us); ur+=sum(o[0]<.3 for o in us)
        ws=[x.strip('.,?!"<>').lower().replace('<','').replace('>','') for x in t.replace('’',"'").split()] if lang=='en' else None
        for i,((k,p),(s,g)) in enumerate(zip(ph,each)):
            n+=1; r=q(s)<.3; red+=r
            key=(ws[k] if ws and k<len(ws) else '', p.split('|')[0], ph[i-1][1].split('|')[0] if i and lang=='ja' else '', ph[i+1][1].split('|')[0] if i+1<len(ph) and lang=='ja' else '')
            W[key][0]+=1
            if r: W[key][1]+=1; W[key][2][g]+=1
    pts.sort(); print(lang,len(D),'句，平均 %.1f'%(sum(pts)/len(pts)),'最低一成 %.0f'%pts[len(pts)//10],'最低 5%% %.0f'%pts[len(pts)//20],'｜標紅的音 %.2f%%、標紅的格 %.2f%%'%(100*red/n,100*ur/un), '低於 75 分的 %.1f%%'%(100*sum(p<75 for p in pts)/len(pts)))
    for p, x in sorted(((100*(sum(o[0] for o in x[5] if o)/max(1,sum(1 for o in x[5] if o)) if lang=='ja' else x[4]), x) for x in D), key=lambda y:y[0])[:25]:
        if p<75: print('   低分 %.0f %s %s'%(p,x[0],x[1]))
    for k,v in sorted(W.items(), key=lambda x:-x[1][1])[:45 if name else 28]:
        if v[1]>1: print('   ',k,'%d/%d'%(v[1],v[0]),dict(v[2].most_common(4)))
