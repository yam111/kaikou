# 把 content/ 打包成 App 用的 data/*.json，並列出需要的聲音檔（data/voice_list.json，不上線）。
import hashlib, json, os, re, subprocess, sys
import course as C
import exam
import gept
import extra
import gloss
import kk
import pics
import story
import show
import mix
import tiles
import tone
import zero

# 聲音：代號 → (edge-tts 聲音, 音高, 語速)
VOICE = {
    'ja': {'f': ('ja-JP-NanamiNeural', 0, 0), 'm': ('ja-JP-KeitaNeural', 0, 0), 'of': ('ja-JP-NanamiNeural', -22, -8), 'om': ('ja-JP-KeitaNeural', -14, -8),
           'f2': ('ja-JP-NanamiNeural', 14, 6), 'k': ('ja-JP-NanamiNeural', 38, 2), 'om2': ('ja-JP-KeitaNeural', 12, 10),                             # 後面這三個是故事裡的人：美紀、小孩、講話又快又大聲的川島先生
           # 聽短劇的人
           'miki': ('ja-JP-NanamiNeural', 16, 8), 'lin': ('ja-JP-NanamiNeural', -4, 0), 'oyama': ('ja-JP-KeitaNeural', -22, -10), 'kawashima': ('ja-JP-KeitaNeural', 10, 10), 'yuta': ('ja-JP-NanamiNeural', 40, 4), 'ekicho': ('ja-JP-KeitaNeural', 0, -2),
           'ekicho_hoarse': ('ja-JP-KeitaNeural', -6, -12), 'kyaku': ('ja-JP-KeitaNeural', 16, 6), 'hoso': ('ja-JP-NanamiNeural', -10, -10), 'clock': ('ja-JP-NanamiNeural', 60, 14), 'duo': ('ja-JP-KeitaNeural', -4, 8)},
    'en': {'us-f': ('en-US-AvaNeural', 0, 0), 'us-m': ('en-US-AndrewNeural', 0, 0), 'us-f2': ('en-US-EmmaNeural', 0, 0), 'us-m2': ('en-US-BrianNeural', 0, 0),
           'uk-f': ('en-GB-HollieNeural', 0, 0), 'uk-m': ('en-GB-OliverNeural', 0, 0), 'au-f': ('en-AU-NatashaNeural', 0, 0), 'au-m': ('en-AU-WilliamMultilingualNeural', 0, 0),
           'in-f': ('en-IN-NeerjaNeural', 0, 0), 'in-m': ('en-IN-PrabhatNeural', 0, 0), 'sg-f': ('en-SG-LunaNeural', 0, 0), 'sg-m': ('en-SG-WayneNeural', 0, 0),
           'ie-m': ('en-IE-ConnorNeural', 0, 0), 'ca-f': ('en-CA-ClaraNeural', 0, 0),
           'us-of': ('en-US-MichelleNeural', -14, -8), 'us-om': ('en-US-ChristopherNeural', -12, -8),                                                  # 故事裡的奶奶、聲音很低的圖書館員
           # 聽短劇的人
           'lin': ('en-US-AvaNeural', 0, 0), 'jo': ('en-US-EmmaNeural', 6, 6), 'marcus': ('en-US-ChristopherNeural', -6, -4), 'danny': ('en-US-AndrewNeural', 0, 4), 'rose': ('en-US-MichelleNeural', -14, -4), 'bob': ('en-US-RogerNeural', 0, 4),
           'bell': ('en-US-EricNeural', -10, -6), 'driver': ('en-US-SteffanNeural', -4, 2), 'man': ('en-US-GuyNeural', 0, 6), 'woman': ('en-US-JennyNeural', -4, 4), 'reporter': ('en-US-AriaNeural', 0, 4), 'mom': ('en-HK-YanNeural', -8, -10)},
}
MODEL = {'ja': ('f', 'm'), 'en': ('us-f', 'us-m')}               # 他要學的句子：兩個人各念一次
FIX = os.path.join(C.ROOT, 'tools', 'tts_fix.json')                # 合成語音會念錯的句子，改餵這個寫法
CUT = os.path.join(C.ROOT, 'tools', 'tts_cut.json')                # 單獨念音調怎麼寫都不對的字（飴 會念成 雨）：放進這句裡念，再把前面那個字剪出來。{"聲音|字": "句子"}


def speak_text(lang, t, fix):
    s = C.plain(t) if lang == 'ja' else re.sub(r'[<>]', '', t).strip()
    return fix.get(s, s).replace('あはは', 'アハハ')              # 平假名會被念成 a wa wa


def whom(lang, zs, ds, au, plays=()):
    """每一句標上能對誰講：u 是 1 對誰都可以、2 對長輩主管客戶要換一句、3 先不要對他們講、4 只對熟的朋友講。
    回傳 {第幾段: {句子: 換成的那句}}，跟那一段的課文放在同一包"""
    ok, sw, pal = tone.judge(lang)
    out = {i: {} for i in [*ds, 't']}

    def put(x, i):
        s = tone.zi(lang, x['t'])
        k = re.sub('[‘’]', "'", re.sub('[“”]', '"', s))                    # 短劇的引號是彎的
        w = sw.get(k)
        if not w:
            if k in ok:
                x['u'] = 1
            return
        x['u'] = 4 if k in pal else 3 if w.get('no') else 2
        if s not in out[i]:
            y = out[i][s] = {a: w[a] for a in ('t', 'zh', 'why') if w.get(a)}
            if y.get('t'):
                y['a'] = [au(y, MODEL[lang][0])]
                if lang == 'ja':
                    y['r'] = C.romaji(y['t'])
    for e in plays:                                                         # 短劇：他演的那個人的台詞，也標能對誰講
        for x in [x for g in e['pages'] for x in g['x'] if x.get('who') in e['me']]:
            put(x, 't')
    for l in zs:
        for s in l['steps'] + l.get('more', []):
            for x in [s] if s.get('k') in ('join', 'swap', 'recall', 'versus', 'pick') else [x for x in s.get('lines', []) if x['who'] == 'me']:
                put(x, 0)
    for i, ls in ds.items():
        for d in ls:
            for x in [s for k in d['say'] for s in k['s']] + (d['tell']['pts'] if d.get('tell') else []) + [a for t in d['sim']['turns'] for a in t['ans']]:
                put(x, i)
    return out


def main():
    os.makedirs(os.path.join(C.ROOT, 'data'), exist_ok=True)
    fix = json.load(open(FIX, encoding='utf-8')) if os.path.exists(FIX) else {}
    cut = json.load(open(CUT, encoding='utf-8'))
    groups = json.load(open(os.path.join(C.ROOT, 'content', 'groups.json'), encoding='utf-8'))
    later = json.load(open(os.path.join(C.ROOT, 'content', 'more.json'), encoding='utf-8'))      # 進階場合分兩段，各自一包，用到才下載
    voices, stat, names = {}, [], set()
    subprocess.run(['python', os.path.join(C.ROOT, 'tools', 'signs.py')], check=True)      # 招牌字型（要系統的 python，那邊有 fonttools）
    signs = json.load(open(os.path.join(C.ROOT, 'tools', 'signs.json'), encoding='utf-8'))
    for lang in ('ja', 'en'):
        ds = {0: [], 2: [], 3: []}                                        # 0 初階、2 和 3 進階

        def au(x, v, rate=0):
            """這句用這個聲音念 → 聲音檔代號"""
            name, pitch, r = VOICE[lang][v]
            text = fix.get(x['say'], x['say']) if x.get('say') else speak_text(lang, x['t'], fix)
            by = cut.get(name[6:-6] + '|' + text)
            h = hashlib.sha1(('%s|%d|%d|%s%s' % (name, pitch, r + rate, text, '|' + by if by else '')).encode()).hexdigest()[:10]
            voices[h] = {'lang': lang, 'v': name, 'pitch': pitch, 'rate': r + rate, 'text': text, **({'cut': by} if by else {})}
            if lang == 'ja':
                voices[h]['r'] = x.get('r') or C.romaji(x['t'])       # 該怎麼念、原句：tts_check 拿來對有沒有念錯字
                voices[h]['src'] = x['say'] if x.get('say') else re.sub(r'[<>]', '', x['t'])
            return h

        for no, f in C.scenes(lang):
            d, err, warn = C.lint(f)
            if err:
                print('✗ %s 有錯，跳過：%s' % (f, err[:3]))
                continue
            v = d['voice'] if d['voice'] in VOICE[lang] else MODEL[lang][0]
            a, b = MODEL[lang]
            hv, tv = d.pop('hear_voice', v), d.pop('tell_voice', v)          # 廣播、轉告的朋友：跟對方不同的聲音
            if hv not in VOICE[lang] or tv not in VOICE[lang]:
                sys.exit('✗ %s 沒有這個聲音：%s %s' % (f, hv, tv))
            for sk in d['say']:
                for s in sk['s']:
                    s['a'] = [au(s, a), au(s, b)]
                    s.pop('ln', None)
                sk.pop('core', None)
            for h in d['hear']:
                h['a'] = [au(h, hv, 5)]
                h.pop('ln', None); h.pop('src', None)
            other = lambda v: b if v[-1:] == 'f' or v in ('of', 'us-f2') else a      # 他的示範回答用跟對方不同的聲音，聽得出誰在講
            mine = other(v)
            for t in d['sim']['turns']:
                for x in t['npc'] + [r for rs in t['react'].values() for r in rs] + t['info']:
                    x['a'] = [au(x, v, 6)]
                if t['easy']:
                    t['easy']['a'] = [au(t['easy'], v, -8)]
                for x in t['ans']:
                    x['a'] = [au(x, mine)]
                    x.pop('pat', None)
                for x in t['npc'] + [r for rs in t['react'].values() for r in rs] + t['info'] + t['ans'] + ([t['easy']] if t['easy'] else []):
                    x.pop('ln', None); x.pop('src', None)
                t.pop('ln', None)
            for z in d['sim']['end']:
                z['a'] = [au(z, v, 6)]; z.pop('ln', None)
            if d['tell']:
                tl = d['tell']
                for x in (tl['ask'], tl['end'], *(p['q'] for p in tl['pts'])):
                    x['a'] = [au(x, tv, 6)]
                    x.pop('ln', None); x.pop('src', None)
                for x in tl['pts']:
                    x['a'] = [au(x, other(tv))]
                    x.pop('ln', None); x.pop('src', None); x.pop('pat', None)
            else:
                d.pop('tell')
            for x in d['trap']:
                x['a'] = [au(x, a)]; x.pop('ln', None)
            g = [x for x in C_generic(lang)]
            for x in g:
                x['a'] = [au(x, v, 4)]
            d['generic'] = g
            d['word'] = {C.key_of(lang, k): z for k, z in d['word'].items()}
            d['no'] = no
            d['sg'] = signs[lang][str(no)]
            stat.append((lang, d['no'], d['title'], d.pop('_src')))
            for k in ('lang', 'persona'):
                d.pop(k, None)
            ds[no // 100].append(d)
        zs = zero.pack(lang, au, names)                                   # 從零開始的課、怎麼講才禮貌的課
        ts = show.pack(lang, au, lambda d, pages: mix.ask(lang, d, pages, voices), lambda x, r: mix.both(lang, [au(x, v, r) for v in ('oyama', 'kawashima')], voices))      # 聽短劇：自成一包
        bs = whom(lang, zs, ds, au, ts)
        zs, ms = [z for z in zs if z['no'] < 400], [z for z in zs if z['no'] > 400]
        print('%s：格子的中文照句子換過的 %d 句' % (lang, gloss.pack(lang, zs, ms, *ds.values())))
        ss = story.pack(lang, au, names)                                  # 讀故事：自成一包，用到才下載
        story.learned(lang, ss, {k for z in zs + ms for k in z['word']} | {story.norm(lang, w) for l in ds.values() for d in l for k in d['say'] for s in k['s'] for w in s['t'].split()})
        lex = C.lexicon(ds[0]) if lang == 'ja' else {}
        if lang == 'ja':
            zero.lexicon(lex)
        more = os.path.join(C.ROOT, 'tools', 'kana_lex.json')          # 手機可能寫出來的其他漢字；同一個字有兩種念法就用 | 併在一起
        if lang == 'ja' and os.path.exists(more):
            for k, v in json.load(open(more, encoding='utf-8')).items():
                lex[k] = '|'.join(dict.fromkeys((lex[k].split('|') if k in lex else []) + v.split('|')))
        out = {'lang': lang, 'groups': groups, 'common': C.common(lang), 'lex': lex, 'zero': zs, 'man': ms, 'levels': ds[0], 'boss': bs[0]}
        have = {d['no'] for i in (2, 3) for d in ds[i]}                  # 首頁先看得到有哪幾組、各幾個；課文在另外那兩包
        out['more'] = [{**s, 'groups': [{**g, 'nos': [n for n in g['nos'] if n in have]} for g in s['groups'] if have & set(g['nos'])]} for s in later if ds[s['id']]]
        out['story'] = story.books(lang, ss)
        story.learned(lang, ts, {k for z in zs + ms for k in z['word']} | {story.norm(lang, w) for l in ds.values() for d in l for k in d['say'] for s in k['s'] for w in s['t'].split()})
        out['show'] = show.shows(lang, ts)
        # 隨身：聽數字（每題換一個人念）、五十音
        who = {'ja': ('f', 'm', 'of', 'om'), 'en': ('us-f', 'uk-m', 'us-m', 'au-f', 'uk-f', 'in-f', 'us-m2', 'au-m')}[lang]
        out['num'] = extra.ja() if lang == 'ja' else extra.en()
        for i, x in enumerate(out['num']):
            x['a'] = [au(x, who[(i * 3 + i // len(who)) % len(who)], 4)]
            x.pop('say', None)
        if lang == 'ja':
            out['things'] = json.load(open(os.path.join(C.ROOT, 'content', 'ja', 'things.json'), encoding='utf-8'))
            for x in out['things']:
                x['r'], x['a'] = C.romaji(x['t']), [au(x, 'f')]
                x['v'] = [{'t': t, 'zh': zh, 'r': C.romaji(t), 'a': [au({'t': t}, 'm')]} for t, zh in x['v']]
            out['kana'] = {x['c']: {'r': x['r'], 'a': au({'t': x['c'], **x}, 'f', -10)} for x in extra.kana()}
        tl, own = tiles.pack(lang), {k: int(name.split('-')[2][:1]) if name[:3] == 'adv' else 's' if name[:5] == 'story' else 't' if name[:4] == 'show' else name.split('-')[1] if name[:4] == 'exam' else 0 for name, ls, _ in tiles.rows(lang, '') for k, _, _ in ls}
        out['tiles'] = {k: v for k, v in tl.items() if not own.get(k)}   # 不出聲排句子：每一句還有哪些排法也對、多放哪幾塊用不到的
        no = []
        if lang == 'en':                                                 # 音標：一打開就要的跟課文放一起，進階場合才用到的字放在那一包
            out['kk'], no = kk.table(out)
        out['exams'] = []
        for lv, m in {'ja': [('n5', exam), ('n4', exam), ('n3', exam)], 'en': [('g1', gept), ('g2', gept)]}[lang]:      # 考日檢、考英檢：一級一包，閒著的時候才抓
            m.use(lv)
            if not os.path.exists(m.SRC):
                continue
            x = m.pack(lang, au, voices)
            x['tiles'] = {k: v for k, v in tl.items() if own.get(k) == lv}
            if lang == 'en':
                x['kk'], n = kk.table(x, out['kk'])
                x['kk'].update(kk.digits(y['t'] for q in x['items'].values() for y in ([q] if q['k'] in ('repeat', 'aloud1') else q['x'] if q['k'] == 'aloud2' else q['ans'] if q['k'] == 'reply' else sum(q['ans'], []) if q['k'] == 'reply2' else [s for z in q['q'] for s in z['a']] if q['k'] == 'photo' else [])))      # 要他念的句子裡的數字
                no += n
            f = os.path.join(C.ROOT, 'data', '%s_%s.json' % (lang, lv))
            json.dump(x, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            out['exams'].append({'id': lv, 'n': len(x['items']), 'kinds': len(x['kinds']), 'mock': len(x['mock'])})
            if lv == 'n3':
                out['exams'][-1]['questions'] = sum(len(item.get('q') or [item]) for item in x['items'].values())
            print('%s：考試 %s %d 題、模擬考 %d 回、會考的字 %d 個、檔案 %.0f KB' % (lang, x['lv'], len(x['items']), len(x['mock']), sum(len(s['ws']) for s in x['words']), os.path.getsize(f) / 1024))
        for i in (2, 3):
            f = os.path.join(C.ROOT, 'data', '%s%d.json' % (lang, i))
            if ds[i]:
                lx = C.lexicon(ds[i]) if lang == 'ja' else {}
                p = {'levels': ds[i], 'boss': bs[i], 'tiles': {k: v for k, v in tl.items() if own.get(k) == i}, 'lex': {k: v for k, v in lx.items() if v not in lex.get(k, '').split('|')}}
                if lang == 'en':
                    p['kk'], n = kk.table(p, out['kk'])
                    no += n
                json.dump(p, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
                print('%s：進階第 %d 段 %d 個場合、檔案 %.0f KB' % (lang, i - 1, len(ds[i]), os.path.getsize(f) / 1024))
            elif os.path.exists(f):
                os.remove(f)
        for i, ls, m, name in (('s', ss, story, '故事 %d 話'), ('t', ts, show, '短劇 %d 集')):
            lx = {}
            if lang == 'ja':
                m.lexicon(lx, m.load(lang))
            p = {'story': ls, 'tiles': {k: v for k, v in tl.items() if own.get(k) == i}, 'lex': {k: v for k, v in lx.items() if v not in lex.get(k, '').split('|')}}
            if bs.get(i):
                p['boss'] = bs[i]
            if lang == 'en':
                p['kk'], n = kk.table(p, out['kk'])
                no += n
            f = os.path.join(C.ROOT, 'data', '%s_%s.json' % (lang, i))
            json.dump(p, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            print('%s：%s、檔案 %.0f KB' % (lang, name % len(ls), os.path.getsize(f) / 1024))
        if no:
            print('⚠ 字典沒有的字 %d 個，有這些字的句子不會打分數，到 tools/kk.py 的 FIX 補：%s' % (len(no), ' '.join(no)))
        json.dump(out, open(os.path.join(C.ROOT, 'data', lang + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        n = sum(len(k['s']) for l in ds.values() for d in l for k in d['say'])
        print('%s：從零開始 %d 課、怎麼講才禮貌 %d 課、文法 %d 課、場合 %d 個、句型句 %d、檔案 %.0f KB' % (lang, len(zs), sum(m['no'] < 500 for m in ms), sum(m['no'] >= 500 for m in ms), sum(map(len, ds.values())), n, os.path.getsize(os.path.join(C.ROOT, 'data', lang + '.json')) / 1024))
    pics.main(names)
    json.dump(voices, open(os.path.join(C.ROOT, 'tools', 'voice_list.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('需要的聲音 %d 個' % len(voices))


def C_generic(lang):
    for l in open(os.path.join(C.ROOT, 'content', lang, '_generic.txt'), encoding='utf-8-sig'):
        l = l.strip()
        if l and not l.startswith('//'):
            t, zh = [x.strip() for x in l.split('|')]
            x = {'t': t, 'zh': zh}
            if lang == 'ja':
                x['r'] = C.romaji(t)
            yield x
