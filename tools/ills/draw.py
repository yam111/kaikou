# 用 Codex（ChatGPT 訂閱，內建的產圖）畫原圖，存到原圖資料夾。畫好再跑 tools/ills.py 變成 App 用的圖。
#   python tools/ills/draw.py               清單裡還沒有原圖的都畫
#   python tools/ills/draw.py ramen excuse  只畫這幾張。要重畫：先把舊的原圖搬走
# 清單 list.json：{名稱: {"k": thing 東西|person 人|act 四格動作|scene 現場|place 沒有人的現場, "d": 英文內容, "r": [照著誰畫…]}}
# 畫風 style.json。原圖資料夾：環境變數 KK_ART，沒設就是跟這個專案同一層的 kaikou-art/raw；人物的定裝照在 kaikou-art/ref。
# "r" 可以寫 you、sato、emma（定裝照），也可以寫別張圖的名字（同一課裡的店員要長得一樣）。N=同時畫幾張。
import glob, json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RAW = os.environ.get('KK_ART') or os.path.join(os.path.dirname(ROOT), 'kaikou-art', 'raw')
REF = os.path.join(os.path.dirname(RAW), 'ref')
TMP = os.path.join(os.path.dirname(RAW), 'tmp')
S = json.load(open(os.path.join(HERE, 'style.json'), encoding='utf-8'))
STYLE = {'thing': 'station', 'person': 'slowly', 'act': 'slowly', 'scene': 's_konbini', 'place': 's_konbini'}      # 每一種都拿一張畫好的當畫風樣本，不然會越畫越不像


def codex():
    p = glob.glob(os.path.expanduser('~/.vscode/extensions/openai.chatgpt-*/bin/*/codex.exe'))
    return max(p, key=lambda x: [int(n) for n in re.findall(r'\d+', x.replace('\\', '/').split('openai.chatgpt-')[1].split('/')[0])])


def ref(n):
    p = os.path.join(REF, n + '.png')
    if os.path.exists(p):
        return p
    q = os.path.join(TMP, 'ref_%s.png' % n)
    if not os.path.exists(q):
        Image.open(os.path.join(RAW, n + '.webp')).save(q)
    return q


def run(a):
    n, j = a
    k, d = j['k'], j['d']
    refs = [ref(r) for r in j.get('r', []) + [STYLE[k]]]
    you = S['you'] + '\n' if re.search(r'\bYOU\b', d) and k not in ('scene', 'place') else ''
    prompt = S['look'] + '\n\n' + S[k].replace('{desc}', d) + '\n' + you + '\n' + S['never']
    full = ('Use your built-in image generation tool to generate exactly ONE image (%s). The attached image is the reference for the hand of the illustrator (line, colour, way of drawing faces and hands)%s: '
            'use it as an input image, keep exactly that hand, but draw the new subject and a new composition. Pass the prompt below to the tool word for word, do not embellish it.\nPrompt:\n%s\n\n'
            'Then save the PNG into the current directory as %s.png (copy the generated file, do not redraw, resize or edit it with code). Reply with the file name only.') % (
        'landscape 3:2, 1536x1024' if k in ('scene', 'place') else 'square 1:1, 1024x1024', ' and for how the people look' if j.get('r') else '', prompt, n)
    args = [codex(), 'exec', '--skip-git-repo-check', '-s', 'workspace-write', '-c', 'model_reasoning_effort="low"', full]
    for r in refs:
        args += ['-i', r]
    t, r, out = time.time(), None, os.path.join(TMP, n + '.png')
    for _ in range(3):
        try:
            r = subprocess.run(args, cwd=TMP, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600, creationflags=0x08000000)
        except subprocess.TimeoutExpired:
            continue
        if os.path.exists(out):
            Image.open(out).convert('RGB').save(os.path.join(RAW, n + '.webp'), 'WEBP', quality=96, method=4)
            os.remove(out)
            return '好了 %s %.0f 秒' % (n, time.time() - t)
    return '沒成功 %s：%s' % (n, ((r.stdout + r.stderr)[-300:] if r else '逾時').replace('\n', ' '))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    for d in (RAW, TMP):
        os.makedirs(d, exist_ok=True)
    L, want = json.load(open(os.path.join(HERE, 'list.json'), encoding='utf-8')), set(sys.argv[1:])
    if want - set(L):
        sys.exit('list.json 裡沒有：' + '、'.join(sorted(want - set(L))))
    jobs = [(n, j) for n, j in L.items() if (not want or n in want) and not os.path.exists(os.path.join(RAW, n + '.webp'))]
    print('要畫 %d 張' % len(jobs))
    with ThreadPoolExecutor(int(os.environ.get('N', '6'))) as ex:
        for m in ex.map(run, jobs):
            print(m, flush=True)
