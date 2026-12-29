# 用真的聲音檔當麥克風，看手機裡的語音辨識整條路通不通。
# python test/hear.py ja|en [幾句]　　一句一句聽
# python test/hear.py ja|en say 201-245 [幾句]　　場合裡他要講的句子（骨架、回答、講清楚），抽幾句來聽
# python test/hear.py cases　　沒講話、有雜音、講到一半停下來、講錯這些狀況
# python test/hear.py ja|en scene 1-3　　一個場合從頭到尾，每一句都用聲音講
# python test/hear.py ja|en tell 201-245　　進階場合的「把這件事講清楚」：一口氣講完、中間停下來想、只講一點、倒著講
# python test/hear.py ja|en lesson 101-103 [shot]　　真的從畫面上課，每一句都用聲音回答；shot＝截圖拼成總覽圖
import base64, json, os, random, re, subprocess, sys
from shot import App, data

# 假麥克風：getUserMedia 給一條聲音線，過 0.5 秒開始放 window.__say 那個聲音檔（後面都是很小的沙沙聲）
MIC = """
window.__mics = 0;
if (!navigator.mediaDevices) Object.defineProperty(navigator, 'mediaDevices', { value: {} });
navigator.mediaDevices.getUserMedia = async () => {
  window.__mics++;
  const c = window.__mc ||= new AudioContext(), out = c.createMediaStreamDestination();
  await c.resume();
  const n = c.createBuffer(1, c.sampleRate * 2, c.sampleRate), d = n.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = (Math.random() - .5) * .002;
  const s = c.createBufferSource(); s.buffer = n; s.loop = true; s.connect(out); s.start();
  const u = typeof window.__say === 'function' ? await window.__say() : window.__say;
  if (u) { let b = u.buf; if (b) { /* 好幾句接好的 */ } else if (u.pcm) { b = c.createBuffer(1, u.pcm.length, 16000); b.copyToChannel(u.pcm, 0); } else b = await c.decodeAudioData(await (await fetch(u)).arrayBuffer()); const g = c.createGain(), a = c.createBufferSource(); g.gain.value = window.__gain || .5; a.buffer = b; a.playbackRate.value = window.__slow || 1; a.connect(g); g.connect(out); a.start(c.currentTime + .5); window.__endAt = performance.now() + 500 + b.duration * 1000 / (window.__slow || 1); }
  return out.stream;
};
"""

# Windows 的 Safari 核心沒有 Web Audio：做一個假的，照真的速度把 window.__pcm（48000）一塊一塊餵進去。順便測到 mic.js 的備用路線
RAW = """
window.__mics = 0;
if (!navigator.mediaDevices) Object.defineProperty(navigator, 'mediaDevices', { value: {} });
navigator.mediaDevices.getUserMedia = async () => { window.__mics++; const t = { stop() {}, onended: null }; return { getAudioTracks: () => [t], getTracks: () => [t] }; };
window.AudioContext = class {
  constructor() { this.state = 'suspended'; this.sampleRate = 48000; this.destination = {}; }
  async resume() { this.state = 'running'; } async suspend() { this.state = 'suspended'; } async close() { this.state = 'closed'; }
  createMediaStreamSource() { return { connect(n) { n._go(); }, disconnect() {} }; }
  createGain() { return { gain: { value: 1 }, connect() {}, disconnect() {} }; }
  createScriptProcessor(n) {
    let t = 0, at = 0, t0 = performance.now();
    const node = { onaudioprocess: null, connect() {}, disconnect() { clearInterval(t); }, _go() {
      const pcm = window.__pcm || new Float32Array(0), lead = 24000;
      window.__endAt = t0 + 500 + pcm.length / 48;
      t = setInterval(() => { while (at / 48 < performance.now() - t0) { const x = new Float32Array(n); for (let i = 0; i < n; i++) x[i] = (pcm[at + i - lead] || 0) * .5 + (Math.random() - .5) * .002; at += n; node.onaudioprocess?.({ inputBuffer: { getChannelData: () => x } }); } }, 20);
    } };
    return node;
  }
};
"""


# 等語音模型載入好。載入失敗（記憶體不夠之類）就再試，三次都不行才停，並說出原因
READY = """import('./js/ear.js').then(E => new Promise((r, no) => { let n = 0, was = ''; const f = () => { const s = E.EAR.s; if (s === 'ok') r(); else if (s === 'bad' && was !== 'bad') { if (++n > 3) no(new Error('語音模型載入失敗：' + E.EAR.why)); else setTimeout(() => E.warm(E.EAR.lang), 6000); } was = s; }; E.onEar(f); f(); }))"""


def pcm(lang, h):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'audio/%s/%s.mp3' % (lang, h), '-f', 's16le', '-ac', '1', '-ar', '48000', '-'], capture_output=True).stdout
    return base64.b64encode(b).decode()


def cases():
    """各種狀況：沒講話、只有雜音、講到一半停下來想、講錯、按燈提早結束、按跳過"""
    import numpy as np
    rng = np.random.default_rng(3)
    d = json.load(open('data/ja.json', encoding='utf-8'))
    A = {re.sub(r'\[[^\]]*\]|[<>。、？]|\s', '', x['t']): x['a'] for l in d['zero'] + d['man'] for s in l['steps'] for x in (s.get('lines') or s.get('items') or [s]) if x.get('t') and x.get('a')}

    def w(t, v=0):
        x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', 'audio/ja/%s.mp3' % A[t][v], '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'], capture_output=True).stdout, np.float32)
        on = np.where(np.abs(x) > .01)[0]
        return x[on[0]:on[-1]]
    z = lambda s: np.zeros(int(16000 * s), np.float32)
    click = lambda: (np.concatenate([rng.normal(size=300) * np.exp(-np.arange(300) / 60), np.zeros(int(16000 * rng.uniform(.2, .6)))]) * .5).astype(np.float32)
    fan = (np.convolve(rng.normal(size=16000 * 11), np.ones(40) / 40, 'same') * .25).astype(np.float32)
    cough = (rng.normal(size=5000) * np.exp(-np.arange(5000) / 1200) * .5).astype(np.float32)
    n = np.arange(11000)
    hum = (sum(np.sin(2 * np.pi * 125 * k * n / 16000) * g for k, g in ((1, .5), (2, .6), (3, .9), (4, 1), (5, .6), (9, .25), (10, .2), (20, .1))) * np.hanning(len(n)) * .08).astype(np.float32)      # 像「呃」的聲音
    T = 'すみません、 ラーメン、 お願[ねが]いします。'
    C = [
        ('完全沒講話', z(1), T, '沒聲音'),
        ('一直打鍵盤，沒講話', np.concatenate([click() for _ in range(20)]), T, '沒聲音'),
        ('電風扇很吵，沒講話', fan, T, '沒聲音'),
        ('咳嗽一聲，過兩秒才講', np.concatenate([cough, z(2), w('すみませんラーメンお願いします')]), T, '對'),
        ('先「呃」一聲，想兩秒才講', np.concatenate([hum, z(2), w('すみませんラーメンお願いします')]), T, '對'),
        ('電風扇很吵，有講', np.concatenate([fan[:16000], fan[:len(w('すみませんラーメンお願いします'))] + w('すみませんラーメンお願いします'), fan[:32000]]), T, '對'),
        ('講到一半停 1.2 秒想', np.concatenate([w('すみません'), z(1.2), w('ラーメンお願いします')]), T, '對'),
        ('每個詞都停 1 秒', np.concatenate([w('すみません'), z(1), w('ラーメン'), z(1), w('お願いします')]), T, '對'),
        ('該講兩句，講完第一句停 1.5 秒（第一句自己也是一種回答）', np.concatenate([w('すみません'), z(1.5), w('ラーメンお願いします')]), [T, 'すみません。'], '對'),
        ('只講一聲はい，後面都沒講', w('はい'), T, '不對'),
        ('該講いいえ，講成はい', w('はい'), 'いいえ', '不對'),
        ('先講錯一個再重講', np.concatenate([w('これ'), z(.5), w('ラーメンお願いします')]), 'ラーメン、 お願[ねが]いします。', '對'),
        ('講成別的東西', w('ビールお願いします'), 'ラーメン、 お願[ねが]いします。', '不對'),
        ('漏了最後半句', w('ラーメン'), 'ラーメン、 お願[ねが]いします。', '不對'),
        ('講成中文意思的別句', w('わかりました'), 'わかりません', '不對'),
        ('很小聲', w('トイレはどこですか') * .03, 'トイレ は どこ です か？', '對'),
        ('大聲到破音', np.clip(w('トイレはどこですか') * 6, -1, 1), 'トイレ は どこ です か？', '對'),
    ]
    a = App('ja', ear=MIC, state={'v': 1, 'lang': 'ja', 'seen': {'hi': 1}})
    a.p.set_default_timeout(120000)
    a.p.evaluate("async () => { window.E = await import('./js/ear.js'); window.M = await import('./js/match.js'); window.X = await import('./js/text.js'); E.warm('ja'); await new Promise(r => { const f = () => { if (E.EAR.s === 'ok') r(); }; E.onEar(f); f(); }); }")
    bad = 0
    for name, x, t, want in C:
        r = a.p.evaluate("""async ([b, ts]) => { const t = ts[0], u = Uint8Array.from(atob(b), c => c.charCodeAt(0)); window.__say = () => ({ pcm: Float32Array.from(new Int16Array(u.buffer), v => v / 32768) }); window.__gain = 1;
          const t0 = performance.now(), r = await E.listen({ lang: 'ja', wants: ts }).result, own = Object.assign({}, ...kk.C().zero.map(l => l.word), ...kk.C().man.map(l => l.word)), v = r.alts.length ? M.verdict('ja', { t }, X.chips('ja', { t }, own, kk.C().common), r.alts, { fit: r.fit[0], as: r.as[0] }).level : -1;
          return { v, alts: r.alts.slice(0, 2), fit: r.fit?.[0], silent: r.silent, some: r.some, err: r.err, 秒: +((performance.now() - t0) / 1000).toFixed(1), 過了講完: Math.round(performance.now() - window.__endAt) }; }""", [base64.b64encode((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()).decode(), t if isinstance(t, list) else [t]])
        got = '沒聲音' if r['v'] < 0 else '對' if r['v'] else '不對'
        bad += got != want
        print('✓' if got == want else '✗', name, '→', got, json.dumps(r, ensure_ascii=False))
    # 用真的聲音驗證思考時間、最後一段沒有被截斷、手動收音超時不評分。
    for mode, pause in [('自動', 3), ('手動', 5), ('超時', 1)]:
        x = np.concatenate([w('すみません'), z(pause), w('ラーメンお願いします')])
        r = a.p.evaluate("""async ([b, t, mode]) => {
          const u = Uint8Array.from(atob(b), c => c.charCodeAt(0)), pcm = Float32Array.from(new Int16Array(u.buffer), v => v / 32768);
          window.__say = () => ({ pcm });
          const h = E.listen({ lang:'ja', wants:[t], sil:2200, manual:mode !== '自動', max:mode === '超時' ? 1600 : 45000 });
          if (mode === '手動') setTimeout(h.finish, 800 + pcm.length / 16);
          const r = await h.result;
          return { fit:r.fit?.[0], timeout:r.timeout, alts:r.alts.slice(0,1), after:performance.now() - window.__endAt };
        }""", [base64.b64encode((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()).decode(), T, mode])
        ok = (r.get('timeout') and not r['alts']) if mode == '超時' else r['after'] >= 0 and r.get('fit', 99) <= 3
        bad += not ok
        print('✓' if ok else '✗', mode, r)
    print('全部照預期' if not bad else '有 %d 個不對' % bad, a.err[:3])
    a.close()
    assert not bad and not a.err


def saying(lang, d):
    """該講哪一句（window.__ok）就放那一句的錄音"""
    m = {}

    def dig(x):
        if isinstance(x, dict):
            if isinstance(x.get('t'), str) and isinstance(x.get('a'), list) and x['a'] and isinstance(x['a'][0], str):
                m.setdefault(re.sub(r'\[[^\]]*\]|[<>]|\s' if lang == 'ja' else r'[<>]', '', x['t']), x['a'][0])
            x = list(x.values())
        if isinstance(x, list):
            for y in x:
                dig(y)
    dig([d['zero'], d['man'], d['levels']])
    # 「從頭講到完」：正確答案是好幾句接起來，把每一句的錄音接成一段
    return """window.__map=%s;window.__say=async()=>{const m=window.__map,ok=window.__ok||'',f=k=>'audio/%s/'+m[k]+'.mp3';if(m[ok])return f(ok);
      const ks=Object.keys(m).sort((a,b)=>b.length-a.length),l=[];let s=ok;while(s){const k=ks.find(k=>s===k||s.startsWith(k+' '));if(!k)return null;l.push(k);s=s.slice(k.length+1)}
      if(!l.length)return null;const c=window.__mc||=new AudioContext(),bs=[];for(const k of l)bs.push(await c.decodeAudioData(await(await fetch(f(k))).arrayBuffer()));
      const b=c.createBuffer(1,bs.reduce((n,x)=>n+x.length,0),c.sampleRate);let at=0;for(const x of bs){b.copyToChannel(x.getChannelData(0),0,at);at+=x.length}return{buf:b}};""" % (json.dumps(m), lang)


def scenes(lang, part):
    """一個場合從頭到尾，每一句都用聲音講"""
    from flow import scene
    from walk import FAST
    d = data(lang)
    a = App(lang, ear=FAST + MIC + saying(lang, d), state={'v': 1, 'lang': lang, 'seen': {'hi': 1, 'how': 1}})
    a.lang, a.data, a.limit = lang, d, 1500                                  # 真的用聲音講，一頁要等好幾秒
    a.p.evaluate(READY)
    a.p.evaluate("()=>{const s=localStorage.setItem.bind(localStorage);window.__all=[];localStorage.setItem=(k,v)=>{if(k==='KKEAR')window.__all.push(JSON.parse(v)[0]);s(k,v)}}")
    lo, _, hi = part.partition('-')
    for no in range(int(lo), int(hi or lo) + 1):
        a.p.evaluate("window.__mics=0;window.__all=[]")
        r = scene(a, no, shots=False)[1]
        L = a.p.evaluate("window.__all.map(x=>[x.want,x.alts,x.fit,x.err||''])")
        print(lang, no, r or '✗ 沒走到結果頁', '開麥克風', a.p.evaluate('window.__mics'), '次', a.err[:3], flush=True)
        for x in L:
            if x[3] or not x[2] or min(x[2]) > 3:
                print('   ？', x)
        a.err.clear()
    a.close()


def tells(lang, part):
    """把一件事講清楚：幾點接起來的聲音當麥克風，看每一點有沒有打勾、要等多久"""
    import numpy as np
    from tell import END, IDLE, click, start, until
    lo, _, hi = part.partition('-')
    L = {l['no']: l for l in data(lang)['levels'] if l['no'] > 200}
    a = App(lang, ear=MIC, state={'v': 1, 'lang': lang, 'set': {'rate': 1.15}, 'seen': {'hi': 1, 'how': 1, 'mic': 1}})
    p, bad, late = a.p, 0, []
    p.evaluate("import('./js/ui.js').then(m=>m.later())")
    p.evaluate(READY)
    z = lambda s: np.zeros(int(16000 * s), np.float32)

    def w(h):
        x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', 'audio/%s/%s.mp3' % (lang, h), '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'], capture_output=True).stdout, np.float32)
        on = np.where(np.abs(x) > .01)[0]
        return x[on[0]:on[-1]]
    for no in [n for n in sorted(L) if int(lo) <= n <= int(hi or lo)]:
        S = [w(x['a'][0]) for x in L[no]['tell']['pts']]
        glue = lambda xs, gap: np.concatenate([y for x in xs for y in (x, z(gap))])
        for name, x, n in [('一口氣', glue(S, .45), len(S)), ('中間想 1.4 秒', glue(S, 1.4), len(S)), ('只講第一點', S[0], 1), ('倒著講', glue(S[::-1], .6), len(S))]:
            start(a, no)
            until(p, IDLE, '換他講', 30000)
            p.evaluate("b=>{const u=Uint8Array.from(atob(b),c=>c.charCodeAt(0));window.__say=()=>({pcm:Float32Array.from(new Int16Array(u.buffer),v=>v/32768)});window.__gain=1;window.__shut=0;window.__miss=0}", base64.b64encode((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()).decode())
            click(p, '.lamp')
            p.wait_for_timeout(1500)
            p.wait_for_function("(%s)||(%s)||!!document.querySelector('.foot .wait')" % (IDLE, END), timeout=90000)
            ms = p.evaluate("Math.round(performance.now()-window.__endAt)")
            until(p, '(%s)||(%s)' % (IDLE, END), '有結果', 30000)
            got = p.evaluate("document.querySelectorAll('.tellbox .bub.me').length")
            pts = p.evaluate("[...document.querySelectorAll('.tellbox .bub.me')].map(b=>b.querySelector('.mn b')?.textContent||'-').join(' ')")
            log = p.evaluate("(x=>[x.alts,x.fit,x.info])(JSON.parse(localStorage.KKEAR||'[{}]')[0])")
            ok = got == n
            bad += not ok
            late.append(ms)
            print('✓' if ok else '✗', lang, no, name, '聲音 %.1f 秒' % (len(x) / 16000), '講到 %d 點（該有 %d）' % (got, n), '準確度', pts, '講完到有結果 %.1f 秒' % (ms / 1000), '' if ok and '-' not in pts else log, a.err[:2] or '', flush=True)
            a.err.clear()
    print('全部照預期' if not bad else '有 %d 個不對' % bad, '｜等最久 %.1f 秒' % (max(late) / 1000))
    a.close()


def lesson(lang, part, shot):
    from walk import FAST, sheet, walk
    d = data(lang)
    a = App(lang, ear=FAST + MIC + saying(lang, d), state={'v': 1, 'lang': lang, 'set': {'zi': True}, 'seen': {'hi': 1}})
    a.p.evaluate(READY)
    lo, _, hi = part.partition('-')
    for no in range(int(lo), int(hi or lo) + 1):
        a.p.evaluate("localStorage.removeItem('KKEAR');window.__mics=0;kk.go('lesson',{no:%d})" % no)
        g, n = walk(a, 'hear_%s%d' % (lang, no), shots=shot, limit=1500)
        L = a.p.evaluate("(JSON.parse(localStorage.KKEAR||'[]')).map(x=>[x.want,x.alts,x.fit,x.err||''])")
        print(lang, no, '開麥克風', a.p.evaluate('window.__mics'), '次、會講', a.p.locator('.mine .it').count(), '句、走了', n, '拍', a.err[:3], flush=True)
        for x in L:
            if x[3] or not x[2] or x[2][0] > 3:
                print('   ？', x)
        if shot:
            print(sheet(g, 'hear_%s%d' % (lang, no)))
        a.err.clear()
    a.close()


if __name__ == '__main__' and sys.argv[1] == 'cases':
    sys.stdout.reconfigure(encoding='utf-8')
    cases()
elif __name__ == '__main__' and sys.argv[2:3] == ['scene']:
    sys.stdout.reconfigure(encoding='utf-8')
    scenes(sys.argv[1], sys.argv[3])
elif __name__ == '__main__' and sys.argv[2:3] == ['tell']:
    sys.stdout.reconfigure(encoding='utf-8')
    tells(sys.argv[1], sys.argv[3])
elif __name__ == '__main__' and sys.argv[2:3] == ['lesson']:
    sys.stdout.reconfigure(encoding='utf-8')
    lesson(sys.argv[1], sys.argv[3], 'shot' in sys.argv)
elif __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    say = sys.argv.pop(2) and sys.argv.pop(2).split('-') if sys.argv[2:3] == ['say'] else None
    lang, n = sys.argv[1], int((sys.argv + ['60' if say else '12'])[2])
    wk = bool(os.environ.get('KK_WEBKIT'))
    a = App(lang, ear=RAW if wk else MIC, state={'v': 1, 'lang': lang, 'seen': {'hi': 1}})
    a.p.set_default_timeout(120000)
    print(a.p.evaluate("""async l => { const E = await import('./js/ear.js'), t = performance.now(); E.warm(l); await new Promise(r => { const f = () => { if (['ok', 'bad'].includes(E.EAR.s)) r(); }; E.onEar(f); f(); }); window.E = E; return { ...E.EAR, 花了: Math.round(performance.now() - t) }; }""", lang))
    d = data(lang)
    L = list({s['t']: s for l in d['levels'] if int(say[0]) <= l['no'] <= int(say[-1]) for s in [x for k in l['say'] for x in k['s']] + [x for t in l['sim']['turns'] for x in t['ans']] + l.get('tell', {}).get('pts', [])}.values()) if say else list({s['t']: s for l in d['zero'] + d['man'] for s in l['steps'] if s['k'] in ('block', 'join', 'swap')}.values())
    random.seed(4)
    ok = 0
    for s in (L[:4] + random.sample(L[4:], n - 4)) if n < len(L) else L:
        if wk:
            a.p.evaluate("b => { const u = Uint8Array.from(atob(b), c => c.charCodeAt(0)); window.__pcm = Float32Array.from(new Int16Array(u.buffer), v => v / 32768); }", pcm(lang, s['a'][0]))
        r = a.p.evaluate("""async ([l, s]) => { window.__say = 'audio/' + l + '/' + s.a[0] + '.mp3'; let live = 0, txt = []; const t = performance.now(), h = E.listen({ lang: l, wants: [s.t], onLive: on => { if (on) live = performance.now() - t; }, onText: x => txt.push(x) }), r = await h.result; return { fit: r.fit, as: r.as, alts: r.alts?.slice(0, 3), err: r.err, why: r.why, silent: r.silent, 開麥: Math.round(live), 講完到有結果: Math.round(performance.now() - window.__endAt), 邊聽邊寫: txt.length, info: r.info }; }""", [lang, s])
        good = bool(r.get('fit')) and (r['fit'][0] if r['fit'][0] is not None else 99) <= 3
        ok += good
        print('✓' if good else '✗', s['t'], json.dumps(r, ensure_ascii=False))
    print('對了', ok, a.err[:4])
    a.close()
