# 日文辨識原文、發音提示與對照。只使用獨立的練習進度。
import sys
from shot import App
from practice import EAR, FAST, RATE, exercise


def say(a, raw, score=.12):
    a.p.evaluate('([text,n])=>{window.__text=text;window.__pts=n}', [raw, score])
    a.tap('.lamp', 650)


def transcript(a):
    p = a.p
    start, wait, snap = exercise(a)
    p.set_viewport_size({'width': 390, 'height': 664})
    start('join')
    say(a, 'らーめんおねがいします', .8)
    wait('.sc.pass')
    text = p.inner_text('.sc')
    assert '手機聽成' in text and 'らーめんおねがいします' in text, text
    assert 'お願いします' in text and 'す」' in text, text
    assert not p.locator('.cp .ro').first.is_visible()
    snap('日文發音')
    start('recall')
    say(a, '𠮷野家<em>読み方</em>')
    assert '𠮷野家<em>読み方</em>' in p.inner_text('.heard')
    assert not p.locator('.heard em,.cp:not(.off)').count()
    print('✓ 辨識日文保留原文、罕見字與符號，拼音關閉時用日文標出要重聽的音')


if __name__ == '__main__':
    a = App('ja', ear=EAR + FAST + RATE, state={'v': 1, 'lang': 'ja', 'set': {'quiet': False, 'roma': False}, 'seen': {'hi': 1, 'how': 1, 'mic': 1, 'sc': 9}})
    try:
        {'base': transcript}[sys.argv[1] if len(sys.argv) > 1 else 'base'](a)
        assert not a.err, a.err
    except BaseException:
        print(a.err[:2], a.p.locator('.pg').first.inner_text(timeout=2000)[-400:])
        raise
    finally:
        a.close()
