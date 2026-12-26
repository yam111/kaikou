# 請 AI 把每一關隨機排出來的對話念一遍，找接不起來的地方（像道別了又繼續聊、前後矛盾）。
#   python tools/flow_check.py run [ja|en] [幾關…]    問（結果 C:/tmp/kaikou/flow/）
#   python tools/flow_check.py show [ja|en]
import concurrent.futures as cf, json, os, re, subprocess, sys
import check
import course as C
ROOT, W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'C:/tmp/kaikou/flow/'
MODELS = ['sonnet', 'gpt']
HEAD = '''下面是學語言 App 裡同一個場景隨機排出來的幾場對話。學習者（台灣人）照任務講話，對方由程式照劇本演，回合順序會打亂，標「突發」的會隨機插在任何位置。
請一場一場念過，找出「真人聽了會覺得接不起來」的地方，只找這幾種：
1. 對方講了像道別、結束的話（例：慢走、那我先走了），後面卻又繼續。
2. 前後矛盾：前面說沒有、後面又有；前面付完錢、後面又問要不要買；人已經離開那個地方、後面還在那裡。
3. 對方的反應跟學習者剛剛說的對不上（答非所問、當成另一個意思）。
4. 學習者的任務在那個時間點不合理（例：還沒坐下就要結帳）。
不要挑：文法用字（已經查過）、太短、不夠熱情、對方換話題比較突然但合理、學習者只講一句。沒有把握就不要列。
只回 JSON 陣列，沒有就回 []：[{"where":"第幾場、哪個回合","line":"有問題的那句原文","type":1,"why":"為什麼怪（繁體中文，一句話）","fix":"怎麼改（繁體中文，一句話）"}]
'''


def ask(j):
    lang, no, m = j
    t = subprocess.run(['node', os.path.join(ROOT, 'test', 'talks.mjs'), lang, str(no)], capture_output=True, creationflags=0x08000000).stdout.decode('utf-8')
    n = W + '%s%02d_%s' % (lang, no, m)
    open(n + '.txt', 'w', encoding='utf-8').write(HEAD + '\n' + t)
    for _ in range(3):
        try:
            subprocess.run([sys.executable, check.ASK, m, n + '.txt', n + '.out'], capture_output=True, timeout=1500, creationflags=0x08000000)
            r = json.loads(re.search(r'\[.*\]', open(n + '.out', encoding='utf-8').read(), re.S).group())
            json.dump(r, open(n + '.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print('%s%02d %s：%d 個' % (lang, no, m, len(r)), flush=True)
            return
        except Exception as e:
            print('%s 沒成功 %s' % (n, str(e)[:80]), flush=True)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    os.makedirs(W, exist_ok=True)
    langs = [a for a in sys.argv[2:] if a in ('ja', 'en')] or ['ja', 'en']
    nos = [n for n in map(C.no_of, sys.argv[2:]) if n] or [n for n, _ in C.scenes('ja')]
    if sys.argv[1] == 'run':
        ex = {m: cf.ThreadPoolExecutor(4 if m != 'gpt' else 3) for m in MODELS}
        list(cf.as_completed([ex[m].submit(ask, (l, n, m)) for l in langs for n in nos for m in MODELS]))
    else:
        for l in langs:
            for n in nos:
                for m in MODELS:
                    f = W + '%s%02d_%s.json' % (l, n, m)
                    for r in json.load(open(f, encoding='utf-8')) if os.path.exists(f) else []:
                        print('%s%02d %s〔%s〕%s\n      %s → %s' % (l, n, m, r.get('type'), r.get('where', '')[:30] + '：' + r.get('line', '')[:70], r.get('why', ''), r.get('fix', '')))
