# 語氣：他要講的每一句，對店員、陌生人講會不會太直接；對主管、客戶、長輩講夠不夠客氣。改過的句子才會重問。
#   python tools/tone.py run  [ja|en]     問還沒問過的（gpt、sonnet 各問一次，兩個講的不一樣再問 opus）
#   python tools/tone.py show [ja|en]     列出對店員、陌生人就已經太直接的，和還沒有「對主管換一句」的
#   python tools/tone.py boss [ja|en]     對主管、客戶要換一句的，請 GPT 寫換成哪一句 → content/<語言>/_boss.txt（寫過的不動，可以手改）
#   python tools/tone.py gate             上線前：每一句都問過；對店員、陌生人太直接的不能有（兩票以上算數）；要換一句的都寫好了
# 短劇是很熟的人在講話，本來就有對店員、陌生人太直接的：標成「只對熟的朋友講」，而且一定要寫好對別人換哪一句。
# 三個 AI 的分數在 tools/tone.json（進 git）。_boss.txt 對不對由 tools/check.py 再請四個 AI 查。
import concurrent.futures as cf, hashlib, json, os, re, subprocess, sys, threading, time
import course as C, show as H, zero as Z

W = 'C:/tmp/kaikou/check/'
ASK = 'C:/tmp/lang_method/test/ask.py'
DB = os.path.join(C.ROOT, 'tools', 'tone.json')                            # 句子 → {模型: [對店員, 對主管, 換成哪句, 為什麼]}
lock = threading.Lock()
TRAP = '提醒用的句子'
# 課文故意教「只對朋友講」的，不算太直接（課裡有講是跟朋友）
FRIEND = {'ごめん、明日はちょっと…。', 'お水、飲む？', '歌、上手！', 'ありがとう。', 'ラーメン食べる？', 'うん、食べる。', '昨日は行かなかった。', '行かなかった。', 'うん！'}

HEAD = {
    'ja': '''你是日文母語者，也專門教外國人「看場合講話」。你很清楚哪些話日本人聽了會覺得失禮、被命令、被質問、被瞧不起，或覺得太隨便。
下面是台灣人正在學的日文，他會照著講給日本人聽。他最怕的是：講出去對方覺得被冒犯，自己卻不知道。
''',
    'en': '''你是英文母語者（美國長大，也在英國住過），專門教外國人「看場合講話」。你很清楚哪些話人家聽了會覺得失禮、被命令、被質問、被瞧不起，或覺得太隨便。
下面是台灣人正在學的英文，他會照著講給母語者聽。他最怕的是：講出去對方覺得被冒犯，自己卻不知道。
'''}
TAIL = '''
每一句給兩個分數：
s＝照這一句寫的場合，對店員、站務員、陌生人、剛認識的人講：
  1 剛好，有禮貌
  2 不算失禮，但有點直接或有點隨便，換個講法會更好
  3 失禮，對方可能會不舒服
b＝同一句話拿去對主管、客戶、年紀大很多的長輩講：
  0 這句話不會對他們講（例如點餐、買票、跟櫃台辦事）
  1 不失禮
  2 不夠客氣，最好換個講法
  3 失禮
照真的母語者的感覺打，不要為了保險就打 2，也不要因為是學習者就放水。

s 是 2 或 3、b 是 2 或 3 的，再寫：
up＝換成哪一句比較好（完整一句、真的有人這樣講的；s 有問題就給對店員講的，只有 b 有問題就給對主管、客戶講的）
why＝對方聽了會有什麼感覺、為什麼，一句繁體中文，白話，不要寫文法名稱
其他的不要寫 up 和 why。

每一條都要有結果，不能漏。只輸出 JSON 陣列，一條一行，不要別的字：
{"id":編號,"s":1,"b":0}
{"id":編號,"s":1,"b":2,"up":"…","why":"…"}
'''
BOSS = {
    'ja': '''你是日文母語者，在日本的公司上過班，也專門教外國人「對主管、客戶怎麼講才得體」。
下面每一句，對店員、朋友、剛認識的人講剛剛好，可是對主管、客戶、年紀大很多的長輩講就不夠客氣。學習者是台灣人，程度很初級。
請寫出「對主管、客戶、長輩，換成這一句」：
1. 現在的日本人在公司、對客戶真的會這樣講的。不要過度敬語（二重敬語、させていただく亂用），也不要書信、廣播才有的講法。
2. 越接近原句越好：能只換一塊，就只換那一塊；意思跟原句一樣，不要多加事情；越短越好，初學者念得完。
3. 原句是「問對方的事」「約對方」的，對主管、客戶本來就比較少這樣問；給一句真的會這樣問的。
4. t 的寫法：漢字後面用半形方括號寫讀音，詞跟詞中間空一格，助詞分開。例：恐[おそ]れ入[い]ります、 少[すこ]し よろしい でしょう か？　每個漢字都要有讀音，讀音只寫平假名。
5. zh：這一句的中文（台灣口語）。跟原句意思一樣就照抄原句的中文。
6. why：一句繁體中文，25 個字以內，講換掉的是哪個字、差在哪裡。要老實，不要嚇人；提到日文就用羅馬拼音寫。例：把 kudasai 換成 itadakemasu ka，變成問對方方不方便。
7. 這句話其實對主管、客戶照原句講也完全沒問題的，寫 "same":true，不用寫別的。
後面附的「參考」是別人的建議，可以用，也可以不用。
''',
    'en': '''你是英文母語者，在美國和英國的公司上過班，也專門教外國人「對主管、客戶怎麼講才得體」。
下面每一句，對店員、朋友、剛認識的人講剛剛好，可是對主管、客戶、年紀大很多的長輩講就不夠客氣。學習者是台灣人，程度很初級。
請寫出「對主管、客戶、長輩，換成這一句」：
1. 現在的人在公司、對客戶真的會這樣講的。不要過度客氣，也不要書信才有的講法。
2. 越接近原句越好：能只換一塊，就只換那一塊；意思跟原句一樣，不要多加事情；越短越好，初學者念得完。
3. 原句是「問對方的事」「約對方」的，給一句對主管、客戶真的會這樣問的。
4. t：完整一句英文，標點用半形。
5. zh：這一句的中文（台灣口語）。跟原句意思一樣就照抄原句的中文。
6. why：一句繁體中文，25 個字以內，講換掉的是哪個字、差在哪裡。要老實，不要嚇人。例：把 Can you 換成 Could you，聽起來更客氣。
7. 這句話其實對主管、客戶照原句講也完全沒問題的，寫 "same":true，不用寫別的。
後面附的「參考」是別人的建議，可以用，也可以不用。
'''}
BOSS_PLAY = {
    'ja': '''
場合寫「短劇」的，是短劇裡很熟的人（朋友、同事、家人）之間講的話，對剛認識的人、店員講就已經太隨便。這些請換成「對剛認識的人、主管、長輩都可以講」的一句：
a. 用普通的 desu、masu 就好，不要把敬語堆得很重；劇本裡省掉的助詞、縮短的字（miteru、jan 這種）要補回完整的。
b. 站在同一個情境想：對方換成剛認識的人或主管，這時候真的會怎麼講。
c. 吐槽、鬧脾氣、撒嬌、催人、開玩笑這種，本來就不會對他們講的，不要硬換，寫 {"id":編號,"no":true,"why":"…"}。why 講他們聽了會覺得怎樣，25 個字以內。
d. why 一樣講換掉的是哪個字、差在哪裡；提到日文用羅馬拼音，不要出現假名。
''',
    'en': '''
場合寫「短劇」的，是短劇裡很熟的人（朋友、家人）之間講的話，對剛認識的人、店員講就已經太隨便或太冷淡。這些請換成「對剛認識的人、主管、長輩都可以講」的一句：
a. 平常的客氣就好，不要變成書信；劇本裡縮短的字（gonna、kinda、dunno 這種）要寫回完整的。
b. 站在同一個情境想：對方換成剛認識的人或主管，這時候真的會怎麼講。
c. 吐槽、鬧脾氣、開玩笑、大叫這種，本來就不會對他們講的，不要硬換，寫 {"id":編號,"no":true,"why":"…"}。why 講他們聽了會覺得怎樣，25 個字以內。
'''}
BOSS_TAIL = '''
每一條都要有結果，不能漏。只輸出 JSON 陣列，一條一行，不要別的字：
{"id":編號,"t":"…","zh":"…","why":"…"}
{"id":編號,"same":true}
'''


def zi(lang, t):
    return re.sub(r'[<>]', '', t).strip() if lang == 'en' else re.sub(r'\[[^\]]+\]|[<>\s]', '', t)


def code(lang, s):
    return hashlib.sha1((lang + s).encode()).hexdigest()[:12]


def rows(lang):
    """[(場合說明, [(代號, 句子, 中文, 情境)])]，一模一樣的句子只留第一次出現的。情境是 TRAP 的：提醒用的（多半是對方會講的），不用標能對誰講"""
    seen, out, trap = set(), [], []

    def pack(head, ls):
        got = []
        for t, zh, cue in ls:
            s = zi(lang, t)
            k = code(lang, s)
            if k not in seen and len(s) > 1:
                seen.add(k)
                got.append((k, s, zh or '', cue or ''))
        if got:
            out.append((head, got))
    for d in Z.load(lang):
        ls = []
        for s in d['steps'] + d['more']:
            if s['k'] in ('join', 'swap', 'recall', 'versus', 'pick'):
                ls.append((s['t'], s['zh'], s.get('cue')))
            elif s['k'] == 'talk':
                prev = ''
                for x in s['lines']:
                    if x['who'] == 'npc':
                        prev = zi(lang, x['t'])
                    if x['who'] not in ('act', 'npc'):
                        zh = x['zh'] or next((y['zh'] for y in d['steps'] if y.get('t') and Z.key(lang, y['t']) == Z.key(lang, x['t']) and y.get('zh')), '')
                        ls.append((x['t'], zh, '對方剛說「%s」' % prev if prev else s['open']))
        pack('%s第 %s 課：%s。對方是%s' % ({400: '怎麼講才禮貌　', 500: '文法　'}.get(d.get('base'), ''), d['no'], d['title'], d['who']), ls)
    for no, f in C.scenes(lang):
        d = C.parse(f)
        ls = [(s['t'], s['zh'], s['cue']) for sk in d['say'] for s in sk['s']]
        ls += [(x['t'], x['zh'], '') for x in (d['tell']['pts'] if d['tell'] else [])]
        for t in d['sim']['turns']:
            q = zi(lang, t['npc'][0]['t']) if t['npc'] else ''
            ls += [(a['t'], a['zh'], '對方剛說「%s」' % q if q else t['cue']) for a in t['ans']]
        head = '%s：%s。對方是%s' % (no, d['title'], d['npc'])
        trap.append((head, [(x['t'], x.get('zh') or '', TRAP) for x in d['trap']]))
        pack(head, ls)
    for d in H.load(lang):                                                  # 短劇：他演的那個人講的話，前面是誰講了什麼一起給
        zh = lambda w: d['cast'][w]['zh']
        for me in d['me']:
            ls, prev = [], ''
            for x in [x for g in d['pages'] for x in g['x'] if x.get('who')]:
                if x['who'] == me:
                    ls.append((x['t'], x['zh'], prev and prev + '，他回這句'))
                else:
                    prev = '%s剛說「%s」' % (zh(x['who']), zi(lang, x['t']))
            pack('短劇第 %s 集：%s。他演%s，都是很熟的人在講話' % (d['no'], d['zh'], zh(me)), ls)
    for x in trap:                                                         # 提醒句放最後：同一句別的地方有教他講的，就照教的那次算
        pack(*x)
    return out


def load():
    return json.load(open(DB, encoding='utf-8')) if os.path.exists(DB) else {}


def votes(v):
    return [v[m] for m in ('gpt', 'sonnet', 'opus') if m in v]


def hard(v):
    """對店員、陌生人就太直接：兩票以上"""
    return sum((x[0] or 0) >= 2 for x in votes(v)) >= 2


def up(v):
    """對主管、客戶要換一句：兩票以上"""
    return sum((x[1] or 0) >= 2 for x in votes(v)) >= 2


def play(head):
    """短劇的台詞：很熟的人之間講的"""
    return head.startswith('短劇')


def swap(head, v):
    """這一句要不要寫「換成哪一句」"""
    return up(v) or (play(head) and hard(v))


def apart(v):
    """只有兩家問過，而且講的不一樣"""
    g, o = v.get('gpt'), v.get('sonnet')
    return bool(g and o and 'opus' not in v and any(((g[i] or 0) >= 2) != ((o[i] or 0) >= 2) for i in (0, 1)))


# ---------- 對主管、客戶換一句：content/<語言>/_boss.txt ----------
def path(lang):
    return os.path.join(C.ROOT, 'content', lang, '_boss.txt')


def boss(lang):
    """原句（沒有讀音、空格）→ {t, zh, why}。「原句 | =」是查過、照原句講就可以的 → None；「原句 | x | 為什麼」是這件事先不要對他們講 → {no, why}"""
    out = {}
    for i, l in enumerate(open(path(lang), encoding='utf-8-sig') if os.path.exists(path(lang)) else [], 1):
        l = l.strip()
        if not l or l.startswith('//'):
            continue
        p = [x.strip() for x in l.split('|')]
        if len(p) == 2 and p[1] == '=':
            out[p[0]] = None
        elif len(p) == 3 and p[1] == 'x':
            out[p[0]] = {'no': 1, 'why': p[2], 'ln': i}
        elif len(p) == 4:
            out[p[0]] = {'t': p[1], 'zh': p[2], 'why': p[3], 'ln': i}
        else:
            sys.exit('_boss.txt 第 %d 行：要寫「原句 | 換成 | 中文 | 差在哪裡」或「原句 | x | 為什麼」：%s' % (i, l))
    return out


def wrong(lang, x):
    """這一句的寫法有沒有問題"""
    if x.get('no'):
        return [] if x['why'] and len(x['why']) < 40 and not re.search(r'[ぁ-んァ-ヶ]', x['why']) else ['說明有問題']
    t, bad = x['t'], []
    if lang == 'ja':
        left = re.sub(r'[ぁ-んァ-ヶー、。，．！？!?…「」\s・0-9〜～A-Za-z]', '', C.RUBY.sub('', t))
        if left:
            bad.append('沒標讀音：' + left)
        if re.search(r'[A-Za-z]', C.RUBY.sub('', t)):
            bad.append('混到英文字母')
        if re.search(r'[、。？！](?=[^\s、。？！…」』）])', t):
            bad.append('標點後面要空一格（不然羅馬拼音會黏在一起）')
        if len(C.plain(t)) > 34:
            bad.append('太長（%d 字）' % len(C.plain(t)))
    elif len(t.split()) > 15:
        bad.append('太長（%d 個字）' % len(t.split()))
    if not x['zh'] or not x['why']:
        bad.append('少了中文或說明')
    if len(x['why']) > 46:
        bad.append('說明太長（%d 字）' % len(x['why']))
    if re.search(r'[ぁ-んァ-ヶ]', x['why'] + x['zh']):
        bad.append('中文裡混到假名')
    return bad


def judge(lang):
    """每一句能對誰講：{對誰都可以的句子}、{句子: 換成的那句}、{只對熟的朋友講的句子}"""
    db, bs, ok, sw, pal = load(), boss(lang), set(), {}, set(FRIEND)
    for head, ls in rows(lang):
        for k, s, _, cue in ls:
            v = db.get(k, {})
            if len(votes(v)) < 2 or cue == TRAP:
                continue
            if bs.get(s):
                sw[s] = bs[s]
                if play(head) and hard(v):
                    pal.add(s)
            elif not swap(head, v) or s in bs:
                ok.add(s)
    return ok, sw, pal


# ---------- 問 AI ----------
def talk(name, model, text, n):
    pf, of = W + name + '.txt', W + name + '.out'
    open(pf, 'w', encoding='utf-8').write(text)
    for go in range(3):
        try:
            subprocess.run([sys.executable, ASK, model, pf, of], capture_output=True, timeout=1600, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            rs = {}
            for m in re.finditer(r'\{[^{}]*\}', open(of, encoding='utf-8').read()):
                try:
                    r = json.loads(m.group())
                    rs[int(r['id'])] = r
                except Exception:
                    pass
            if len(rs) >= n * .8:
                return rs
            raise ValueError('只回 %d/%d' % (len(rs), n))
        except Exception as e:
            print('  %s 第 %d 次沒成功：%s' % (name, go + 1, str(e)[:90]), flush=True)
            time.sleep(15 * (go + 1))
    print('  %s 放棄' % name, flush=True)
    return {}


def ask(job):
    lang, model, part = job
    ids, body = [], []
    for head, ls in part:
        body.append('【%s】' % head)
        for k, s, zh, cue in ls:
            ids.append(k)
            body.append('%d. %s ＝ %s%s' % (len(ids), s, zh, '　情境：' + cue if cue else ''))
    rs = talk('tone_%s_%s_%s' % (lang, model, hashlib.sha1(''.join(ids).encode()).hexdigest()[:8]), model, HEAD[lang] + TAIL + '\n' + '\n'.join(body) + '\n', len(ids))
    with lock:
        db = load()
        for i, k in enumerate(ids, 1):
            if i in rs:
                db.setdefault(k, {})[model] = [rs[i].get('s'), rs[i].get('b'), rs[i].get('up', ''), rs[i].get('why', '')]
        json.dump(db, open(DB, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0, sort_keys=True)
    print('%s %-6s %d/%d' % (lang, model, len(rs), len(ids)), flush=True)


def jobs(lang, model, want, size=90):
    db, out, part, n = load(), [], [], 0
    for head, ls in rows(lang):
        todo = [x for x in ls if want(db.get(x[0], {}))]
        while todo:
            take, todo = todo[:size - n], todo[size - n:]
            part.append((head, take))
            n += len(take)
            if n >= size:
                out.append((lang, model, part))
                part, n = [], 0
    return out + ([(lang, model, part)] if part else [])


def run(langs):
    for step in (('gpt', 'sonnet'), ('opus',)):
        js = [j for l in langs for m in step for j in jobs(l, m, apart if m == 'opus' else lambda v: m not in v)]
        print('要問 %d 次' % len(js), flush=True)
        with cf.ThreadPoolExecutor(int(os.environ.get('N', 5))) as ex:
            list(ex.map(ask, js))


def write_boss(langs):
    for lang in langs:
        db, have = load(), boss(lang)
        todo = [(head, k, s, zh, cue) for head, ls in rows(lang) for k, s, zh, cue in ls if cue != TRAP and swap(head, db.get(k, {})) and s not in have]
        print('%s 要寫 %d 句' % (lang, len(todo)), flush=True)

        def one(part):
            body = []
            for i, (head, k, s, zh, cue) in enumerate(part, 1):
                ref = [x[2] for x in votes(db[k]) if max(x[0] or 0, x[1] or 0) >= 2 and x[2]]
                body.append('%d. %s ＝ %s　場合：%s%s　參考：%s' % (i, s, zh, head, '，' + cue if cue else '', '／'.join(dict.fromkeys(ref)) or '（沒有）'))
            rs = talk('boss_%s_%s' % (lang, hashlib.sha1(''.join(x[1] for x in part).encode()).hexdigest()[:8]), 'gpt', BOSS[lang] + (BOSS_PLAY[lang] if any(play(x[0]) for x in part) else '') + BOSS_TAIL + '\n' + '\n'.join(body) + '\n', len(part))
            with lock, open(path(lang), 'a', encoding='utf-8', newline='\n') as f:
                for i, (_, k, s, zh, _) in enumerate(part, 1):
                    r = rs.get(i)
                    if r:
                        f.write('%s | =\n' % s if r.get('same') else '%s | x | %s\n' % (s, r['why'].strip().rstrip('。')) if r.get('no') else '%s | %s | %s | %s\n' % (s, r['t'].strip(), (r.get('zh') or zh).strip(), r.get('why', '').strip().rstrip('。')))
            print('%s 寫好 %d/%d' % (lang, len(rs), len(part)), flush=True)
        with cf.ThreadPoolExecutor(int(os.environ.get('N', 5))) as ex:
            list(ex.map(one, [todo[i:i + 40] for i in range(0, len(todo), 40)]))


def check(langs):
    """(還沒問過的, 太直接的, 還沒寫換哪句的, 寫法有問題的, 課文裡已經沒有的)"""
    db, wait, bad, miss, ill, old = load(), [], [], [], [], []
    for lang in langs:
        bs, seen = boss(lang), set()
        for head, ls in rows(lang):
            for k, s, zh, cue in ls:
                if cue != TRAP:
                    seen.add(s)
                v = db.get(k, {})
                if len(votes(v)) < 2 or apart(v):
                    wait.append((head, s))
                elif hard(v) and s not in FRIEND and not play(head):
                    bad.append((head, s, [x for x in votes(v) if (x[0] or 0) >= 2]))
                elif swap(head, v) and s not in bs and cue != TRAP:
                    miss.append((head, s))
        for s, x in bs.items():
            if s not in seen:
                old.append((lang, s))
            elif x and wrong(lang, x):
                ill.append((lang, s, x.get('t', 'x'), wrong(lang, x)))
    return wait, bad, miss, ill, old


if __name__ == '__main__':
    if sys.prefix == sys.base_prefix:
        sys.exit(subprocess.run([C.VENV, os.path.abspath(__file__)] + sys.argv[1:]).returncode)
    sys.stdout.reconfigure(encoding='utf-8')
    a = sys.argv[1:]
    langs = [x for x in a if x in ('ja', 'en')] or ['ja', 'en']
    if a[0] == 'run':
        run(langs)
    elif a[0] == 'boss':
        write_boss(langs)
    else:
        r = check(langs)
        for name, ls in zip(('還沒問完', '對店員、陌生人太直接', '還沒寫對主管換哪一句', '寫法有問題', '課文裡已經沒有的'), r):
            print('%s：%d 句' % (name, len(ls)))
            for x in ls if a[0] == 'show' else ls[:5]:
                print('   ', *x)
        if a[0] == 'gate':
            sys.exit(1 if any(r[:4]) else 0)
