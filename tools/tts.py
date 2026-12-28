# 做聲音：照 tools/voice_list.json 把缺的補齊到 audio/<語言>/<代號>.mp3；沒用到的列出來（加 --clean 才刪）。
# 一條連線念很多句（每句都重新連線會被擋、也慢），同時只開幾條。
import asyncio, json, os, random, subprocess, sys, time
import aiohttp
import numpy as np
from edge_tts import communicate as E

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = json.load(open(os.path.join(ROOT, 'tools', 'voice_list.json'), encoding='utf-8'))
LINES = 4
path = lambda h: os.path.join(ROOT, 'audio', V[h]['lang'], h + '.mp3')
CONF = ('X-Timestamp:%s\r\nContent-Type:application/json; charset=utf-8\r\nPath:speech.config\r\n\r\n'
        '{"context":{"synthesis":{"audio":{"metadataoptions":{"sentenceBoundaryEnabled":"false","wordBoundaryEnabled":"false"},"outputFormat":"audio-24khz-48kbitrate-mono-mp3"}}}}\r\n')


async def say(ws, x):
    cfg = E.TTSConfig(x['v'], '%+d%%' % x['rate'], '+0%', '%+dHz' % x['pitch'], 'SentenceBoundary')
    await ws.send_str(E.ssml_headers_plus_data(E.connect_id(), E.date_to_string(), E.mkssml(cfg, E.escape(E.remove_incompatible_characters(x['text'])))))
    buf = b''
    while True:
        m = await asyncio.wait_for(ws.receive(), 25)
        if m.type == aiohttp.WSMsgType.TEXT:
            if 'Path:turn.end' in m.data:
                break
        elif m.type == aiohttp.WSMsgType.BINARY:
            n = int.from_bytes(m.data[:2], 'big')
            if b'Path:audio' in m.data[:n + 2]:
                buf += m.data[n + 2:]
        else:
            raise RuntimeError('斷線 %s' % m.type)
    if len(buf) < 2000:
        raise RuntimeError('太短 %d' % len(buf))
    return buf


def small(buf, p, i=()):
    """存檔順便壓小：變動位元率，聲音一樣、檔案是原來的六成五（整個網站只能放 1 GB）。要直接寫到檔案，檔頭才會寫對有幾秒"""
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *i, '-i', '-', '-map_metadata', '-1', '-id3v2_version', '0', '-ac', '1', '-c:a', 'libmp3lame', '-q:a', '7', '-compression_level', '0', '-f', 'mp3', p], input=buf, capture_output=True, check=True, creationflags=0x08000000)


def trim(buf, p, sr=24000):
    """「飴からね。」→ 只留「飴」：最後一段沒聲音的地方（か 前面閉住那一下）剪開，尾巴收掉"""
    raw = ['-f', 'f32le', '-ac', '1', '-ar', str(sr)]
    y, w = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', '-', *raw, '-'], input=buf, capture_output=True, check=True, creationflags=0x08000000).stdout, np.float32), sr // 200
    on = np.array([np.sqrt((y[i:i + w] ** 2).mean()) for i in range(0, len(y) - w, w)])
    on = np.where(on > .06 * on.max())[0]
    k = [a for a, b in zip(on, on[1:]) if b - a > 5 and on[-1] - b > 22]          # 沒聲音 0.025 秒以上，後面還有 0.11 秒以上的聲音
    if not k:
        raise RuntimeError('找不到剪的地方')
    z = y[:(k[-1] + 1) * w].copy()
    z[-sr // 50:] *= np.linspace(1, 0, sr // 50)
    small(np.concatenate([z, np.zeros(sr // 8, np.float32)]).tobytes(), p, raw)


async def worker(q, stat, ses):
    """q 裡是 (存到哪, 聲音設定, 第幾次)"""
    wait = 1
    while not q.empty():
        try:
            async with ses.ws_connect('%s&ConnectionId=%s&Sec-MS-GEC=%s&Sec-MS-GEC-Version=%s' % (E.WSS_URL, E.connect_id(), E.DRM.generate_sec_ms_gec(), E.SEC_MS_GEC_VERSION), compress=15, headers=E.WSS_HEADERS) as ws:
                await ws.send_str(CONF % E.date_to_string())
                while not q.empty():
                    p, x, k = q.get_nowait()
                    try:
                        buf = await say(ws, {**x, 'text': x.get('cut') or x['text']})
                        await asyncio.to_thread(trim if x.get('cut') else small, buf, p + '.tmp')
                    except Exception:
                        if k < 8:
                            q.put_nowait((p, x, k + 1))
                        else:
                            stat['bad'].append(p)
                        raise
                    os.replace(p + '.tmp', p)
                    stat['ok'] += 1
                    wait = 1
        except Exception as e:                                       # 被擋或斷線：退一步再連
            stat['retry'] += 1
            stat['why'] = repr(e)[:120]
            await asyncio.sleep(wait + random.random() * 2)
            wait = min(wait * 1.7, 25)


async def make(todo):
    """todo：[(存到哪, {v, rate, pitch, text})]"""
    stat, q, t = {'ok': 0, 'retry': 0, 'bad': [], 'why': ''}, asyncio.Queue(), time.time()
    for p, x in todo:
        q.put_nowait((p, x, 0))

    async def show():
        while True:
            await asyncio.sleep(30)
            print('%4d/%d 重連 %d 失敗 %d %.0f 秒 %s' % (stat['ok'], len(todo), stat['retry'], len(stat['bad']), time.time() - t, stat['why']), flush=True)
    s = asyncio.create_task(show())
    async with aiohttp.ClientSession() as ses:
        await asyncio.gather(*[worker(q, stat, ses) for _ in range(LINES)])
    s.cancel()
    print('做好 %d，重連 %d，失敗 %d：%s，%.0f 秒' % (stat['ok'], stat['retry'], len(stat['bad']), stat['bad'][:10], time.time() - t), flush=True)


def main():
    for l in ('ja', 'en'):
        os.makedirs(os.path.join(ROOT, 'audio', l), exist_ok=True)
    todo = [(path(h), V[h]) for h in V if V[h]['v'] != 'mix' and not os.path.exists(path(h))]
    print('共 %d 個，要補 %d 個' % (len(V), len(todo)), flush=True)
    asyncio.run(make(todo))
    if any(x['v'] == 'mix' for x in V.values()):                             # 聽短劇：單句都有了，混成一整段
        import mix
        mix.make(V)
    extra = [os.path.join(ROOT, 'audio', l, f) for l in ('ja', 'en') for f in os.listdir(os.path.join(ROOT, 'audio', l)) if f[:-4] not in V]
    print('沒用到的 %d 個' % len(extra))
    if '--clean' in sys.argv:
        for f in extra:
            os.remove(f)
        print('已刪')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1:] and sys.argv[1].endswith('.json'):                       # 只念這張清單 [[存到哪, {v, rate, pitch, text}]]（accent.py 試寫法用）
        asyncio.run(make([tuple(x) for x in json.load(open(sys.argv[1], encoding='utf-8'))]))
    else:
        main()
