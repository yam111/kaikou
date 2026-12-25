# 圖示（口字燈箱）和亮燈的聲音。改了 icon.html 再跑一次：python tools/art/make.py
import os, subprocess, wave
import numpy as np
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
with sync_playwright() as p:
    b = p.chromium.launch()
    for n in (180, 192, 512):
        pg = b.new_page(viewport={'width': 512, 'height': 512}, device_scale_factor=n / 512)
        pg.goto('file:///' + os.path.join(HERE, 'icon.html').replace('\\', '/'))
        pg.screenshot(path=os.path.join(ROOT, 'icons', '%d.png' % n), clip={'x': 0, 'y': 0, 'width': 512, 'height': 512})
        pg.close()
    b.close()
# 招牌亮起來：日光燈「叮、叮叮」跳兩下，接著很輕的電流聲漸漸穩住。全部用算的，沒有版權問題。
sr = 44100
t = np.arange(int(sr * 1.6)) / sr
out = np.zeros_like(t)
rng = np.random.default_rng(7)
def tink(at, amp, f):
    global out
    n = int(sr * .16); x = np.arange(n) / sr
    s = sum(np.sin(2 * np.pi * f * k * x + rng.random() * 6) * a * np.exp(-x * d) for k, a, d in ((1, .6, 42), (2.74, .35, 60), (5.2, .18, 90)))
    s += rng.normal(0, 1, n) * np.exp(-x * 420) * .5
    i = int(at * sr); out[i:i + n] += s * amp
def buzz(a, b, amp):
    global out
    m = (t >= a) & (t < b); x = t[m]
    s = np.sin(2 * np.pi * 120 * x) * .5 + np.sin(2 * np.pi * 240 * x) * .3 + np.sin(2 * np.pi * 480 * x) * .12 + np.sin(2 * np.pi * 960 * x) * .06
    out[m] += s * amp
for a, amp in ((.02, .5), (.16, .32), (.34, .6)): tink(a, amp, 1850 + 260 * a)
buzz(.02, .09, .10); buzz(.16, .24, .09)
m = t >= .34; e = np.minimum((t[m] - .34) / .05, 1) * np.exp(-(t[m] - .34) * 2.6)
x = t[m]; out[m] += (np.sin(2 * np.pi * 120 * x) * .5 + np.sin(2 * np.pi * 240 * x) * .28 + np.sin(2 * np.pi * 480 * x) * .1) * .13 * e
for f, a in ((523.25, .10), (783.99, .07), (1046.5, .05)): out[m] += np.sin(2 * np.pi * f * (x - .34)) * a * np.minimum((x - .34) / .02, 1) * np.exp(-(x - .34) * 3.6)
out *= .8 / np.abs(out).max(); out[-800:] *= np.linspace(1, 0, 800)
w = os.path.join(HERE, 'on.wav')
with wave.open(w, 'wb') as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr); f.writeframes((out * 32767).astype('<i2').tobytes())
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', w, '-af', 'volume=-6dB', '-c:a', 'libmp3lame', '-b:a', '96k', os.path.join(ROOT, 'sfx', 'on.mp3')], check=True)
os.remove(w)
print('ok')
