# 把幾張截圖並排成一張，方便一次看完。用法：python test/sheet.py 輸出.png 圖1 圖2 …
import sys
from PIL import Image
OUT = 'C:/tmp/kaikou/shots/'
ims = [Image.open(OUT + n + '.png').convert('RGB') for n in sys.argv[2:]]
w = 420
ims = [i.resize((w, int(i.height * w / i.width)), Image.LANCZOS) for i in ims]
s = Image.new('RGB', (len(ims) * (w + 12) - 12, max(i.height for i in ims)), (90, 90, 90))
for k, i in enumerate(ims):
    s.paste(i, (k * (w + 12), 0))
s.save(OUT + sys.argv[1] + '.png')
