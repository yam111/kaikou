# 產生 credits.html：課文用到的 Tatoeba 例句是誰寫的（CC BY 2.0 FR 要標作者）。打包時會自動跑。
import bz2, glob, html, json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = 'C:/tmp/lang_method/corpus_native/%s_sentences_detailed.tsv.bz2'
DB = os.path.join(ROOT, 'tools', 'authors.json')                       # 句子編號 → 作者，查過就記著


def main():
    db = json.load(open(DB, encoding='utf-8')) if os.path.exists(DB) else {}
    use = {}
    for lang in ('ja', 'en'):
        use[lang] = {}
        for f in glob.glob(os.path.join(ROOT, 'content', lang, '[0-9bc]*.txt')):
            for m in re.finditer(r'\|\s*(~?)T(\d+)\s*$', open(f, encoding='utf-8').read(), re.M):
                use[lang][m.group(2)] = use[lang].get(m.group(2), True) and bool(m.group(1))   # True＝只有改寫過
        need = {i for i in use[lang] if i not in db}
        if need:
            with bz2.open(SRC % {'ja': 'jpn', 'en': 'eng'}[lang], 'rt', encoding='utf-8') as fp:
                for l in fp:
                    p = l.rstrip('\n').split('\t')
                    if p[0] in need:
                        db[p[0]] = p[3] if len(p) > 3 and p[3] not in ('', '\\N') else ''
    json.dump(db, open(DB, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
    out, tot = [], 0
    for lang, name in (('ja', '日文'), ('en', '英文')):
        by = {}
        for i in sorted(use[lang], key=int):
            by.setdefault(db.get(i) or '（沒有署名）', []).append(i)
        tot += len(use[lang])
        out.append('<h2>%s例句　%d 句</h2>' % (name, len(use[lang])))
        for a in sorted(by, key=lambda a: (-len(by[a]), a.lower())):
            out.append('<p><b>%s</b> %s</p>' % (html.escape(a), ' '.join('<a href="https://tatoeba.org/zh-tw/sentences/show/%s">%s%s</a>' % (i, i, '＊' if use[lang][i] else '') for i in by[a])))
    page = '''<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>開口・例句作者</title><meta name="theme-color" content="#0e131c">
<style>body{margin:0;background:#0e131c;color:#cfd6e2;font:15px/1.7 system-ui,"PingFang TC","Noto Sans TC",sans-serif;padding:max(22px,env(safe-area-inset-top)) 20px 60px;max-width:760px;margin:auto}
h1{font-size:22px;color:#fff;margin:0 0 6px}h2{font-size:17px;color:#fff;margin:34px 0 8px}p{margin:6px 0;color:#8b95a7;font-size:13px;word-break:break-word}b{color:#cfd6e2;font-size:14px;margin-right:4px}a{color:#8b95a7;text-decoration:none}.i{font-size:15px;color:#cfd6e2}.i a{color:#ffb84d}</style></head><body>
<h1>例句作者</h1>
<p class="i">課程裡的例句選自 <a href="https://tatoeba.org">Tatoeba</a>，由下面這些母語者寫成或認領，照 <a href="https://creativecommons.org/licenses/by/2.0/fr/">CC BY 2.0 FR</a> 授權使用。數字是句子編號，後面有＊的表示課程裡換過字。中文意思和情境是另外寫的。</p>
<p class="i">英文音標取自 CMU Pronouncing Dictionary（BSD 授權）。招牌字型來自 Google Fonts（SIL OFL 1.1）。</p>
<p class="i">插圖是用 AI 畫的，再自己重新上色、剪裁。小圖示來自 <a href="https://phosphoricons.com">Phosphor Icons</a>（MIT）。</p>
<p class="i">課文、故事、短劇、考題的聲音都是電腦合成的。短劇裡敲打、開門這些音效來自 <a href="https://kenney.nl">Kenney</a>（CC0），電話鈴、雨聲這些是用程式做的。</p>
<p class="i">考日檢的題目是自己出的，不是考古題。題數和時間照<a href="https://jlpt.jp/e/topics/202009091599642827.html">日本語能力試驗官網的公告</a>；主辦單位沒有公布單字表，考哪些字是照 <a href="https://github.com/jamsinclair/open-anki-jlpt-decks">open-anki-jlpt-decks</a>（MIT 授權，原本是 Jonathan Waller 整理的）。考英檢的題目也是自己出的，題數、時間、給分的方式照<a href="https://www.gept.org.tw/Exam_Intro/t01_introduction.asp">全民英檢官網</a>，會考的字照它公布的<a href="https://www.lttc.ntu.edu.tw/tw/vocabulary">初級、中級參考字表</a>，中文和例句是另外寫的。每個假名從哪個漢字變來的，照<a href="https://en.wikipedia.org/wiki/Man%%27y%%C5%%8Dgana">維基百科的對照表</a>。</p>
<p class="i">語音辨識在手機裡執行：日文是 <a href="https://huggingface.co/reazon-research">ReazonSpeech</a> 的模型，英文是 <a href="https://github.com/k2-fsa/icefall">k2-fsa icefall</a> 用 GigaSpeech 訓練的模型，都是 <a href="https://www.apache.org/licenses/LICENSE-2.0">Apache 2.0</a> 授權，辨識的內容沒有改，只重新打包、多拿中間一層的結果出來。執行的程式是 <a href="https://github.com/microsoft/onnxruntime">ONNX Runtime Web</a>（Copyright (c) Microsoft Corporation，<a href="https://github.com/microsoft/onnxruntime/blob/main/LICENSE">MIT</a> 授權）。</p>
<p class="i">發音準確度是另外訓練的小模型。日文用 <a href="https://commonvoice.mozilla.org">Common Voice 17</a>（CC0）的真人錄音，每個音由 <a href="https://huggingface.co/prj-beatrice/japanese-hubert-base-phoneme-ctc-v4">japanese-hubert-base-phoneme-ctc-v4</a>（Apache 2.0）標出；英文用 <a href="https://www.openslr.org/12/">LibriSpeech</a>（Vassil Panayotov 等）和 <a href="https://www.openslr.org/101/">speechocean762</a>（Junbo Zhang 等）的真人錄音，兩個都是 <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> 授權，App 裡沒有放這些錄音。</p>
%s
</body></html>
''' % '\n'.join(out)
    open(os.path.join(ROOT, 'credits.html'), 'w', encoding='utf-8', newline='\n').write(page)
    print('credits.html：%d 句、%d 位作者' % (tot, len({db.get(i) for l in use for i in use[l]})))


if __name__ == '__main__':
    main()
