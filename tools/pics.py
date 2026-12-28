# 課文用到的圖示（Phosphor Icons，MIT）→ js/pics.js。課文寫圖名，打包時會自己抓進來。
# 圖檔來源：在 C:/tmp/kaikou/phos 跑 npm pack @phosphor-icons/core 再解開。
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = 'C:/tmp/kaikou/phos/package/assets/duotone/%s-duotone.svg'
OUT = os.path.join(ROOT, 'js', 'pics.js')
# 畫面自己要用的（不在課文裡）
UI = '''ear microphone puzzle-piece chats-circle hand-waving bowl-food shopping-bag train bed first-aid
calendar-dots map-pin-line lifebuoy coffee music-notes lightbulb flag-checkered translate storefront users-three heart phone television-simple exam newspaper'''.split()


def main(names=()):
    old = {}
    if os.path.exists(OUT):
        old = dict(re.findall(r"^  '([\w-]+)': '(.*)',$", open(OUT, encoding='utf-8').read(), re.M))
    out, miss = {}, []
    for n in sorted(set(names) | set(UI)):
        f = SRC % n
        if os.path.exists(f):
            s = open(f, encoding='utf-8').read()
            out[n] = re.sub(r'^<svg[^>]*>|</svg>\s*$', '', s).replace("'", '"')
        elif n in old:
            out[n] = old[n]
        else:
            miss.append(n)
    head = '// 圖示：Phosphor Icons（MIT，https://phosphoricons.com）。由 tools/pics.py 產生。\nexport const PIC = {\n'
    open(OUT, 'w', encoding='utf-8', newline='\n').write(head + ''.join("  '%s': '%s',\n" % kv for kv in out.items()) + '};\n')
    print('圖示 %d 個%s' % (len(out), '，找不到：' + '、'.join(miss) if miss else ''))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1:])
