# 用真的語音辨識聽示範聲音，拿聽寫出來的字去比對，看「講對了卻被判錯」的有多少。
#   python tools/asr_check.py ja|en [zero]    聽過的會記住（C:/tmp/kaikou/tts/asr_*.json），最後自動比對：場合用 test/asr_match.mjs，加 zero 是從零開始的課，用 test/asr_zero.mjs
import json, os, subprocess, sys
ROOT, W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'C:/tmp/kaikou/tts/'

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    lang = sys.argv[1]
    d = json.load(open(os.path.join(ROOT, 'data', lang + '.json'), encoding='utf-8'))
    for n in '23':                                                        # 進階的場合另外打包
        g = os.path.join(ROOT, 'data', lang + n + '.json')
        d['levels'] += json.load(open(g, encoding='utf-8'))['levels'] if os.path.exists(g) else []
    zero = 'zero' in sys.argv
    mine = [x for l in d['zero'] + d['man'] for s in l['steps'] + [{**m, 'k': 'talk'} for m in l.get('more', [])] for x in ([y for y in s['lines'] if y['who'] == 'me'] if s['k'] == 'talk' else [s] if s['k'] in ('block', 'join', 'swap', 'recall') else [])]
    hs = [h for x in mine for h in x['a']] if zero else [h for l in d['levels'] for x in [s for k in l['say'] for s in k['s']] + [a for t in l['sim']['turns'] for a in t['ans']] + l.get('tell', {}).get('pts', []) for h in x['a']]
    f = W + 'asr_%s.json' % lang
    got = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
    todo = [h for h in dict.fromkeys(hs) if h not in got]
    print('要聽 %d 個' % len(todo), flush=True)
    if todo:
        import torch
        lib = os.path.join(os.path.dirname(torch.__file__), 'lib')
        os.add_dll_directory(lib)
        os.environ['PATH'] = lib + os.pathsep + os.environ['PATH']
        from faster_whisper import WhisperModel
        m = WhisperModel('large-v3', device='cuda', compute_type='int8_float16')
        for i, h in enumerate(todo):
            seg, _ = m.transcribe(os.path.join(ROOT, 'audio', lang, h + '.mp3'), language=lang, beam_size=3, condition_on_previous_text=False)
            got[h] = ''.join(s.text for s in seg).strip()
            if i % 200 == 199:
                print(i + 1, flush=True)
                json.dump(got, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        json.dump(got, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    subprocess.run(['node', os.path.join(ROOT, 'test', 'asr_zero.mjs' if zero else 'asr_match.mjs'), lang, f])
