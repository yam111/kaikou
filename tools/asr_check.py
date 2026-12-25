# 用真的語音辨識聽示範聲音，拿聽寫出來的字去比對，看「講對了卻被判錯」的有多少。
#   python tools/asr_check.py ja|en      聽過的會記住（C:/tmp/kaikou/tts/asr_*.json），最後自動跑 test/asr_match.mjs
import json, os, subprocess, sys
ROOT, W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'C:/tmp/kaikou/tts/'

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    lang = sys.argv[1]
    d = json.load(open(os.path.join(ROOT, 'data', lang + '.json'), encoding='utf-8'))
    hs = [h for l in d['levels'] for x in [s for k in l['say'] for s in k['s']] + [a for t in l['sim']['turns'] for a in t['ans']] for h in x['a']]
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
    subprocess.run(['node', os.path.join(ROOT, 'test', 'asr_match.mjs'), lang, f])
