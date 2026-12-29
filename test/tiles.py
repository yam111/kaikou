# 不出聲：用點的把句子排出來，App 說對不對。用法：python test/tiles.py ja|en
#   先檢查每一句都拆得開、拼得回來；再用真的手指點：排對、多一塊、少一塊、順序錯、換個順序也對、提示、再排一次、排到一半換成出聲、考一考、對話、場合、聽力看字
import json, sys
from shot import App
from walk import EAR, FAST, RATE, sheet, walk
sys.stdout.reconfigure(encoding='utf-8')
lang, got, bad = sys.argv[1], [], 0
ST = {'v': 1, 'lang': lang, 'set': {'quiet': True, 'zi': True}, 'seen': {'hi': 1, 'how': 1, 'mic': 1, 'sc': 9}, lang: {'lv': {str(n): {'end': 1} for n in range(101, 121)}, 'item': {}, 'mine': []}}
a = App(lang, ear=FAST + EAR + RATE, state=ST)
p = a.p


def ok(t, x):
    global bad
    bad += not x
    print('✓' if x else '✗', t, flush=True)


text = lambda q: p.evaluate("q=>(document.querySelector(q)?.innerText||'').replace(/\\s+/g,' ').trim()", q)
count = lambda q: p.locator(q).count()
tray = lambda: p.evaluate("[...document.querySelectorAll('.tray .tl')].map(e=>+e.dataset.t)")
want = lambda: p.evaluate('window.__put')
more = lambda: p.evaluate("[...document.querySelectorAll('.bank .tl')].map(e=>+e.dataset.t).filter(i=>!window.__put.includes(i))")


def shot(n):
    p.wait_for_timeout(300); a.shot('tl_' + n); got.append('tl_' + n)


def put(*ids):
    for i in ids:
        p.locator('.bank [data-t="%d"]' % i).tap(timeout=2000)
        p.wait_for_timeout(40)


def check():
    p.wait_for_timeout(380)                                                # 剛換上來 0.35 秒內點的不算
    p.locator('[data-a=check]').tap(timeout=2000)
    p.wait_for_timeout(450)


def one(s, two=None):
    """直接開一句「看中文自己排」。s：課文裡的一句（t、r、zh、a）；two：後面再接一句，前一句沒排好的會在它前面再考一次"""
    p.evaluate("""async([s,no,two])=>{const m=await import('./js/lesson.js'),u=await import('./js/ui.js');document.querySelector('#nav').hidden=true;document.querySelector('.pg').remove();const r=document.createElement('div');r.className='pg';document.querySelector('#view').append(r);
      window.__out='還沒';m.runSteps(r,two?[s,two]:[s],{own:u.taught(),dict:kk.C().dict,no,who:'店員'}).then(x=>window.__out=x===null?'離開':x.map(y=>y.t))}""", [s, s.get('no', 120), two])
    p.wait_for_selector('.bank .tl', timeout=5000)
    p.wait_for_timeout(420)


# ---- 每一句都拆得開、拼得回來 ----
R = p.evaluate("""async()=>{
  const T=await import('./js/tiles.js'),U=await import('./js/ui.js'),X=await import('./js/text.js'),d=kk.C(),out=[],big={};let n=0,snd=0,none=0;
  const look=(x,o,where)=>{n++;const q=T.pieces(x,o),want=q.want.flatMap(t=>t.k).join(' ');
    if(want!==q.seqs[0].join(' '))out.push(where+' 拼不回來：'+x.t+' → '+want);
    if(q.want.length>8)big[q.want.length]=(big[q.want.length]||0)+1;
    if(q.want.some(t=>!t.h||(kk.st().lang==='ja'&&!t.r)))out.push(where+' 有一塊沒有字或沒有念法：'+x.t+' ｜ '+x.r);
    if(kk.st().lang==='ja'&&q.want.map(t=>t.r).join(' ').replace(/[,.?! ]/g,'')!==x.r.replace(/[,.?! ]/g,''))out.push(where+' 念法對不起來：'+x.t+' ｜ '+q.want.map(t=>t.r).join(' ')+' ｜ '+x.r);
    if(q.more.some(m=>q.want.some(t=>t.h===m.h)))out.push(where+' 多的跟要用的一樣：'+x.t);
    for(const s of q.seqs)if([...s].sort().join(' ')!==[...q.seqs[0]].sort().join(' '))out.push(where+' 另一種排法的塊不一樣：'+s.join(' '));
    if(!q.more.length)none++;return q};
  for(const l of [...d.zero,...d.man]){const o={own:U.taught(l.no),dict:d.dict};
    for(const s of l.steps){if(['block','join','swap','recall'].includes(s.k))look(s,o,l.no+'');if(s.k==='talk')s.lines.filter(x=>x.who==='me').forEach(x=>look(x,o,l.no+' 對話'));
      if(s.k==='block'&&kk.st().lang==='ja'){snd++;const q=T.sounds(s,l.no,o),r=q.want.map(t=>t.r).join('').replace(/[,.?! ]/g,'');if(r!==s.r.replace(/[,.?! ]/g,''))out.push(l.no+' 照音拆念法不對：'+s.t+' '+r+' ｜ '+s.r);if(q.want.length>9)out.push(l.no+' 音太多：'+s.t+' '+q.want.length);if(q.want.some(t=>t.beats&&t.beats.length===1&&!t.a))out.push(l.no+' 有音沒有聲音：'+s.t+' '+q.want.filter(t=>!t.a).map(t=>t.h));if(q.sound&&!q.more.length)out.push(l.no+' 沒有多的音：'+s.t)}}
    for(const m of l.more||[])m.lines.filter(x=>x.who==='me').forEach(x=>look(x,o,l.no+' 情境'))}
  for(const l of d.levels){const o={own:U.taught(999,l.word),dict:d.common};for(const k of l.say)for(const s of k.s)look(s,o,'場合'+l.no)}
  return {out,n,snd,none,big}}""")
print('看了 %d 句，照音拆 %d 個詞；沒有多的塊 %d 句；超過 8 塊的 %s' % (R['n'], R['snd'], R['none'], R['big'] or '沒有'))
ok('每一句都拆得開、拼得回來、念法對得上 %s' % R['out'][:6], not R['out'])

Z = p.evaluate("[...kk.C().zero,...kk.C().man].flatMap(l=>l.steps.filter(s=>['join','swap','recall'].includes(s.k)).map(s=>({...s,no:l.no,k:'recall',tag:'用'+(kk.st().lang==='ja'?'日文':'英文')+'講講看',cue:''})))")
D = p.evaluate('kk.C().tiles')
key = lambda s: p.evaluate("async s=>(await import('./js/tiles.js')).pieces(s,{}).seqs[0].join(' ')", s)
size = lambda s: len(key(s).split())
S = next(s for s in Z if 3 <= size(s) <= 5 and len(D.get(key(s), [[], []])[1]) >= 2 and not D[key(s)][0])

# 排對
one(S)
ok('標題是「%s」，下面是「%s」，還沒排的時候不能按' % (text('.tag'), text('[data-a=check]')), '排排看' in text('.tag') and p.locator('[data-a=check]').is_disabled())
ok('有多的塊（%d 塊要用、%d 塊用不到）' % (len(want()), len(more())), len(more()) >= 2)
shot('還沒排')
put(*want())
ok('照順序點，上面就是那個順序', tray() == want())
shot('排好')
check()
ok('排對了：「%s」' % text('.sc b'), text('.tag') == '排對了' and text('.sc b') == '一次就排對')
ok('兩顆按鈕：%s' % text('.foot .two'), count('.foot [data-a=again]') == 1 and '再排一次' in text('.foot .two'))
shot('排對了')
p.wait_for_timeout(1500)
ok('沒有自己往下跳', text('.tag') == '排對了')
a.tap('.foot [data-a=again]', 500)
ok('再排一次：清空重來', count('.bank .tl') > 0 and not tray())
put(*want()); check(); a.tap('.foot [data-a=next]', 400)
ok('下一步：算會了 %s' % p.evaluate('window.__out'), p.evaluate('window.__out') == [])

# 多一塊、少一塊、順序錯、提示
one(S, Z[0])
w, x = want(), more()
put(w[0], x[0], *w[1:]); check()
ok('多一塊：「%s」，紅框 %d 塊' % (text('.heard'), count('.tray .bad')), count('.tray .bad') == 1 and text('.heard') and tray() == [w[0], x[0], *w[1:]])
shot('多一塊')
p.locator('.tray [data-t="%d"]' % x[0]).tap(); p.wait_for_timeout(250)
ok('點一下就拿掉，紅框也沒了', tray() == w and not count('.tray .bad') and not text('.heard'))
p.locator('.tray [data-t="%d"]' % w[1]).tap(); p.wait_for_timeout(250)
ok('拿掉中間那塊，那裡有一條閃的線', count('.tray .at') == 1)
check()
ok('少中間一塊：「%s」' % text('.heard'), '還差 1 塊' in text('.heard') and not count('.tray .bad'))
put(w[1])
ok('補回去，剛好補在中間', tray() == w)
check()
ok('第二次對：「%s」' % text('.sc b'), text('.sc b') == '第 2 次排對')
a.tap('.foot [data-a=next]', 600)
ok('不是一次就對的，後面再考一次（標題：%s）' % text('.tag'), '不太順' in text('.tag'))
w = want()
p.wait_for_timeout(400); a.tap('[data-a=hint]', 500)
ok('提示：幫忙放第一塊', tray() == w[:1])
put(more()[0]); p.wait_for_timeout(400); a.tap('[data-a=hint]', 500)
ok('放錯再按提示：錯的拿掉、放上對的', tray() == w[:2])
put(*w[2:]); check()
ok('用了提示：「%s」' % text('.sc b'), '用了 2 次提示' in text('.sc b'))
a.tap('.foot [data-a=next]', 400)

# 順序錯
one(S, Z[0])
w = want(); put(w[1], w[0], *w[2:]); check()
ok('順序錯：「%s」，紅框 %d 塊' % (text('.heard'), count('.tray .bad')), '換個位置' in text('.heard') and count('.tray .bad') >= 1)
shot('順序錯')
a.tap('[data-a=skip]', 600)
ok('跳過：不擋他，後面再考一次', '不太順' in text('.tag'))

# 換個順序也對
A = [s for s in Z if D.get(key(s), [[]])[0] and size(s) == len(p.evaluate("async s=>(await import('./js/tiles.js')).pieces(s,{}).want", s))]
if A:
    s = A[0]; one(s)
    alt, k = D[key(s)][0][0].split(' '), key(s).split(' ')
    ids, w = [], want()
    for t in alt:
        ids.append(next(w[i] for i in range(len(k)) if k[i] == t and w[i] not in ids))
    put(*ids); check()
    ok('換個順序也對（%s）：「%s」' % (' '.join(alt), text('.sc p')), text('.tag') == '排對了' and '也對' in text('.sc p'))
    shot('換個順序也對')
print('  有別種順序也對的：%d 句' % len(A))

# 最長的一句，各種手機大小都要裝得下
one(max(Z, key=lambda s: len(s['t'])))
for full in ('還沒排', '排滿了'):
    if full == '排滿了':
        p.set_viewport_size({'width': 390, 'height': 844}); p.wait_for_timeout(200); put(*want())
    for wd, h in ((402, 778), (402, 660), (375, 553), (320, 454)):
        p.set_viewport_size({'width': wd, 'height': h}); p.wait_for_timeout(300)
        r = p.evaluate("""[...document.querySelectorAll('.tray .tl,.bank .tl,.foot [data-a]')].filter(e=>e.offsetParent).map(e=>[e.innerText.replace(/\\s+/g,' '),e.getBoundingClientRect()]).filter(([,r])=>!(r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight&&r.height>=40)).map(([t,r])=>t+' '+[r.left,r.top,r.right,r.bottom].map(Math.round))""")
        ok('最長的一句 %s %dx%d：塊和按鈕都在畫面裡 %s' % (full, wd, h, r[:3] or ''), not r)
        shot('長_%s_%d' % (full, h))
p.set_viewport_size({'width': 390, 'height': 844})

# 排到一半換成出聲、再換回來
one(S)
put(want()[0]); a.tap('.mode', 400)
ok('排到一半按右上角：變成麥克風，還在同一句', count('.foot .lamp') == 1 and not count('.bank') and count('.ls') == 1)
a.tap('.lamp', 900)
ok('講得出分數', count('.foot .ring[role=img]') == 1 and '再念一次' in text('.foot .two'))
a.tap('.mode', 300)
ok('停在結果的時候換成不出聲：結果還在，按鈕變「%s」' % text('.foot [data-a=again]'), text('.foot [data-a=again]') == '再排一次' and count('.foot .ring[role=img]') == 1)
a.tap('.foot [data-a=again]', 500)
ok('按了就是排的', count('.bank .tl') > 0)

# 新詞：日文一個音一個音排、英文挑出那個字
B = p.evaluate("[...kk.C().zero,...kk.C().man].flatMap(l=>l.steps.filter(s=>s.k==='block').map(s=>({...s,no:l.no})))")
p.evaluate("""async s=>{const m=await import('./js/lesson.js'),u=await import('./js/ui.js');document.querySelector('#nav').hidden=true;document.querySelector('.pg').remove();const r=document.createElement('div');r.className='pg';document.querySelector('#view').append(r);m.runSteps(r,[s],{own:u.taught(s.no),dict:kk.C().dict,no:s.no})}""", B[4])
p.wait_for_timeout(900); shot('新詞_先看')
ok('新詞先看：「%s」' % text('.foot .cta'), text('.foot .cta') == '記住了，考考我')
a.tap('.foot .cta', 700); shot('新詞_排')
ok('蓋起來了，要自己排（%d 塊）' % len(want()), count('.bank .tl') > len(want()) and B[4]['t'] not in text('.mid'))
put(*want()); check(); shot('新詞_排對')
ok('排對了', text('.tag') == '排對了')

# 考一考：可以重排、沒有逐字提示
p.evaluate("kk.st()[kk.st().lang].lv={};kk.go('check')"); p.wait_for_timeout(500); a.tap('.foot .cta', 700)
ok('考一考：沒有提示，右邊是「%s」' % text('[data-a=skip]'), not count('[data-a=hint]') and text('[data-a=skip]') == '不會')
w = want(); put(*(reversed(w) if len(w) > 1 else more()[:1])); check()
ok('考一考排錯可以重排', count('.tray') and not count('[data-a=yes]'))
a.tap('[data-a=show]', 600)
ok('考一考排錯：看答案，亮的是「%s」' % text('.foot .cta'), text('.foot .cta') == '還不會' and '我會，只是點錯了' in text('.foot'))
shot('考一考_排錯')
a.tap('.foot .cta', 700); put(*want()); check()
ok('考一考排對：只有「%s」' % text('.foot .cta'), text('.foot .cta') == '下一句')
p.evaluate("Object.assign(kk.st()[kk.st().lang].lv,Object.fromEntries(Array.from({length:20},(_,i)=>[101+i,{end:1}])))")

# 對話：輪到他排、排滿了，對方說的那一句都還看得到底（以前會被下面的塊擠掉一截）
p.set_viewport_size({'width': 402, 'height': 660})
p.evaluate("kk.go('more',{no:120})"); p.wait_for_timeout(500)
end, low, turns = lambda: p.evaluate("(c=>Math.round(c.scrollHeight-c.clientHeight-c.scrollTop))(document.querySelector('.chat'))"), [], 0
for _ in range(60):
    if count('.res') or turns > 5:
        break
    if count('.bank .tl'):
        p.wait_for_timeout(900); low.append(end())
        if turns == 1:
            shot('對話_換你')
        put(*want()); p.wait_for_timeout(900); low.append(end())
        if turns == 1:
            shot('對話_排滿')
        check(); turns += 1
    elif count('.foot .cta:not([disabled]),.foot [data-a=next]'):
        p.wait_for_timeout(380); p.locator('.foot [data-a=next],.foot .cta').first.tap(); p.wait_for_timeout(500)
    else:
        p.wait_for_timeout(400)
ok('對話：輪到他、排滿的時候都停在最後一句（%d 回，離底 %s）' % (turns, low), turns > 3 and max(low) <= 2)
p.set_viewport_size({'width': 390, 'height': 844})

# 場合：選錯馬上說，可以重選
L = {l['no']: l for l in json.load(open('data/%s.json' % lang, encoding='utf-8'))['levels']}
p.evaluate("kk.go('sim',{no:11})"); p.wait_for_timeout(500); a.tap('.foot .cta', 300)
hit = None
for _ in range(12):
    p.wait_for_function("document.querySelector('.foot .opts button')||document.querySelector('.foot .cta')", timeout=20000); p.wait_for_timeout(450)
    if not count('.foot .opts [data-a^="k:"]'):
        if count('.foot .opts button'):
            p.evaluate("document.querySelectorAll('.foot .opts button').forEach(b=>{if(b.innerText.trim()===window.__info)window.__hit=b})"); p.evaluate_handle('window.__hit').as_element().tap()
        else:
            a.tap('.foot .cta', 200)
        continue
    w = p.evaluate('window.__turn'); ks = p.evaluate("[...document.querySelectorAll('.foot .opts button')].map(b=>b.dataset.a.slice(2))")
    if w.get('want') and len(ks) > 1:
        hit = w['want'], next(k for k in ks if k != w['want'])
        break
    p.locator('.foot .opts button').first.tap(); p.wait_for_timeout(500)
ok('場合：找到要選對的那一回', hit)
if hit:
    p.locator('.foot .opts [data-a="k:%s"]' % hit[1]).tap(); p.wait_for_timeout(500)
    ok('場合：選錯馬上說「%s：%s」，亮的是「%s」' % (text('.sc b'), text('.sc p'), text('.foot .cta')), text('.sc b') == '意思不一樣' and text('.foot .cta') == '重選')
    shot('場合_選錯')
    a.tap('.foot [data-a=again]', 600)
    p.locator('.foot .opts [data-a="k:%s"]' % hit[0]).tap(); p.wait_for_timeout(500)
    ok('場合：重選對了「%s」，泡泡只有一個' % text('.sc b'), text('.sc b') == '對，就是這個意思' and text('.foot .cta') == '繼續')
    shot('場合_選對')

# 聽力：不能放聲音可以看字
q = next(s for l in json.load(open('data/%s.json' % lang, encoding='utf-8'))['zero'] for s in l['steps'] if s['k'] == 'quiz')
p.evaluate("""async s=>{const m=await import('./js/lesson.js'),u=await import('./js/ui.js');document.querySelector('#nav').hidden=true;document.querySelector('.pg').remove();const r=document.createElement('div');r.className='pg';document.querySelector('#view').append(r);m.runSteps(r,[s,s],{own:u.taught(),dict:kk.C().dict,no:120,who:'店員'})}""", q)
p.wait_for_timeout(700); shot('聽力')
a.tap('[data-a=see]', 500)
ok('聽力改成看字：%s' % text('.see'), text('.see') and q['zh'] not in text('.mid'))
shot('聽力_看字')
p.locator('.opts button', has_text=q['zh']).first.tap(); p.wait_for_timeout(500); a.tap('.foot .cta', 700)
ok('下一題就直接看字', count('.see') == 1)
# 不出聲上完一課 → 結果頁、「練口說」叫他補念 → 開口念過就不見了
p.evaluate("const m=kk.my();m.lv={};m.item={};document.querySelector('#nav').hidden=false;kk.go('lesson',{no:101})")
walk(a, '', shots=False, limit=260)
ok('不出聲上完一課：%s' % text('.res p'), '排得出來' in text('.res p') and '補念' in text('.res p') and '準確度' not in text('.mine') and '一次就排對' in text('.mine'))
shot('上完了')
n = p.evaluate("Object.values(kk.my().item).filter(v=>v.q).length")
p.evaluate("kk.go('talk')"); p.wait_for_timeout(500)
ok('練口說：「%s」（記了 %d 句）' % (text('[data-read] b'), n), n > 2 and text('[data-read] b') == '補念 %d 句' % n)
shot('補念')
a.tap('[data-read]', 700)
ok('按了就是麥克風', count('.foot .lamp') == 1 and text('.mode') == '出聲')
walk(a, '', shots=False, limit=200)
ok('補念完：%s' % text('.res p'), '開口' in text('.res p') and '準確度' in text('.mine'))
shot('補念完')
ok('念過的就不用再補', p.evaluate("Object.values(kk.my().item).filter(v=>v.q).length") == max(0, n - 8))
ok('沒有錯誤 %s' % a.err[:3], not a.err)
print(sheet(got, 'tiles_' + lang, 6, 300))
a.close()
print('全部過' if not bad else '%d 項沒過' % bad)
sys.exit(1 if bad else 0)
