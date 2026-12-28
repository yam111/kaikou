# 英文單字的 KK 音標（台灣學校教的那套）：從 CMU 發音字典轉。打包（build.py）會自己叫它，查不到的字會列出來。
# 畫面上的音標、念得準不準都靠這張表：少一個字，那一句就不打分數；標錯念法，他念對了也會被說錯。
import json, os, re, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = 'C:/tmp/kaikou/cmudict.dict'
URL = 'https://raw.githubusercontent.com/cmusphinx/cmudict/master/cmudict.dict'
V = {'AA': 'ɑ', 'AE': 'æ', 'AO': 'ɔ', 'AW': 'aʊ', 'AY': 'aɪ', 'EH': 'ɛ', 'EY': 'e', 'IH': 'ɪ', 'IY': 'i', 'OW': 'o', 'OY': 'ɔɪ', 'UH': 'ʊ', 'UW': 'u'}
K = {'B': 'b', 'CH': 'tʃ', 'D': 'd', 'DH': 'ð', 'F': 'f', 'G': 'g', 'HH': 'h', 'JH': 'dʒ', 'K': 'k', 'L': 'l', 'M': 'm', 'N': 'n', 'NG': 'ŋ', 'P': 'p', 'R': 'r', 'S': 's', 'SH': 'ʃ', 'T': 't', 'TH': 'θ', 'V': 'v', 'W': 'w', 'Y': 'j', 'Z': 'z', 'ZH': 'ʒ'}
# 可以放在一起當字首的子音，重音記號要標在它們前面
ONSET = {(), *((k,) for k in K if k != 'NG'), *((a, b) for a in ('P', 'B', 'K', 'G', 'F') for b in ('L', 'R')), ('T', 'R'), ('D', 'R'), ('TH', 'R'), ('SH', 'R'), ('S', 'L'), ('S', 'W'), ('T', 'W'), ('K', 'W'), ('S', 'P'), ('S', 'T'), ('S', 'K'), ('S', 'M'), ('S', 'N'),
         ('S', 'P', 'R'), ('S', 'T', 'R'), ('S', 'K', 'R'), ('S', 'P', 'L'), ('S', 'K', 'W'), ('S', 'K', 'Y'), ('M', 'Y'), ('F', 'Y'), ('K', 'Y'), ('B', 'Y'), ('P', 'Y'), ('HH', 'Y')}


def kk(ph):
    syl = [i for i, p in enumerate(ph) if p[-1].isdigit()]
    mark = {}
    if len(syl) > 1:
        for n, i in enumerate(syl):
            if ph[i][-1] in '12':
                j = i
                lo = syl[n - 1] + 1 if n else 0
                while j > lo and tuple(ph[j - 1:i]) in ONSET:
                    j -= 1
                if n == 0:
                    j = 0
                mark[j] = {'1': 'ˋ', '2': 'ˏ'}[ph[i][-1]]
    at = sorted(mark)
    for x, y in zip(at, at[1:]):                                  # 次重音後面緊接著主重音：課本不標次重音（important [ɪmˋpɔrtənt]）
        if (mark[x], mark[y]) == ('ˏ', 'ˋ') and sum(p[-1].isdigit() for p in ph[x:y]) == 1:
            del mark[x]
    out = ''
    for i, p in enumerate(ph):
        out += mark.get(i, '')
        if p[-1].isdigit():
            b, s = p[:-1], p[-1]
            out += {'AH': 'ə' if s == '0' else 'ʌ', 'ER': 'ɚ' if s == '0' else 'ɝ'}.get(b) or V[b]
        else:
            out += K[p]
    return out


# 字典第一種念法不是課文裡的意思，或不是台灣課本的寫法：自己指定
FIX = {'a': 'ə', 'the': 'ðə', 'an': 'ən', 'and': 'ænd', 'to': 'tu', 'of': 'əv', 'for': 'fɔr', 'excuse': 'ɪkˋskjuz', 'use': 'juz', 'live': 'lɪv', 'read': 'rid', 'wind': 'wɪnd', 'close': 'kloz', 'coffee': 'ˋkɔfi',
       'wifi': 'ˋwaɪˏfaɪ', 'fi': 'faɪ', 'wi': 'waɪ', 'pop': 'pɑp', 'k': 'ke', 'unsweetened': 'ʌnˋswitn̩d', 'minibar': 'ˋmɪnɪˏbɑr', 'lowercase': 'ˋloɚˏkes', 'ramen': 'ˋrɑmən', 'aids': 'edz',
       'id': 'ˋaɪˋdi', 'perfect': 'ˋpɝfɪkt', 'refund': 'ˋriˏfʌnd', 'refunds': 'ˋriˏfʌndz', 'refills': 'ˋrifɪlz', 'separate': 'ˋsɛprət', 'used': 'juzd', 'graduate': 'ˋgrædʒuˏet', 'discount': 'ˋdɪskaʊnt', 'discounts': 'ˋdɪskaʊnts', 'insert': 'ɪnˋsɝt',
       'sunscreen': 'ˋsʌnˏskrin', 'umbrella': 'ʌmˋbrɛlə', 'upset': 'ʌpˋsɛt', 'sometimes': 'ˋsʌmˏtaɪmz', 'enjoy': 'ɪnˋdʒɔɪ', 'enjoying': 'ɪnˋdʒɔɪɪŋ', 'exit': 'ˋɛksɪt', 'february': 'ˋfɛbruˏɛri', 'thirty': 'ˋθɝti', 'usually': 'ˋjuʒuəli', 'actually': 'ˋæktʃuəli',
       'bought': 'bɔt', 'dog': 'dɔg', 'dogs': 'dɔgz', 'boss': 'bɔs', 'cost': 'kɔst', 'costs': 'kɔsts', 'cough': 'kɔf', 'august': 'ˋɔgəst', 'awesome': 'ˋɔsəm', 'awful': 'ˋɔfəl', 'boston': 'ˋbɔstən',
       'ktv': 'ˋkeˋtiˋvi', 'meowed': 'mɪˋaʊd', 'quacked': 'kwækt', 'stomachache': 'ˋstʌməkˏek', 'toothache': 'ˋtuθˏek', 'yilan': 'ˏiˋlɑn', 'daan': 'ˋdɑˋɑn', 'hualien': 'ˏhwɑˋljɛn', 'taichung': 'ˏtaɪˋtʃʊŋ', 'tainan': 'ˏtaɪˋnɑn', 'mrt': 'ˋɛmˋɑrˋti', 'nt': 'ˋɛnˋti', 'pe': 'ˋpiˋi',
       'soft': 'sɔft', 'raw': 'rɔ', 'curry': 'ˋkɝi', 'chi': 'tʃi', 'whew': 'hju', 'korean': 'kəˋriən', 'engineer': 'ˏɛndʒəˋnɪr', 'undercooked': 'ˏʌndɚˋkʊkt', 'coworker': 'ˋkoˏwɝkɚ', 'coworkers': 'ˋkoˏwɝkɚz', 'cookout': 'ˋkʊkˏaʊt', "aren't": 'ɑrnt', "weren't": 'wɝnt',
       'bandmate': 'ˋbændˏmet', 'bandmates': 'ˋbændˏmets', 'esim': 'ˋiˏsɪm', 'esims': 'ˋiˏsɪmz', 'homeroom': 'ˋhomˏrum', 'iv': 'ˋaɪˋvi', 'oof': 'uf', 'railcard': 'ˋrelˏkɑrd', 'waitlist': 'ˋwetˏlɪst',
       'barcodes': 'ˋbɑrˏkodz', 'dihua': 'ˏdiˋhwɑ', 'dragonfly': 'ˋdrægənˏflaɪ', 'honked': 'hɔŋkt', 'humps': 'hʌmps', 'keelung': 'ˏkiˋlʊŋ', 'lychee': 'ˋlitʃi', 'sandcastle': 'ˋsændˏkæsl̩', 'sportsperson': 'ˋspɔrtsˏpɝsn̩', 'tamsui': 'ˏtɑmˋswe', 'waistband': 'ˋwestˏbænd',
       'wound': 'wund', 'tear': 'tɪr', 'lead': 'lid', 'buffet': 'bəˋfe', 'record': 'ˋrɛkɚd', 'row': 'ro',
       'atm': 'ˋeˋtiˋɛm', 'lowkey': 'ˋloˏki', 'shallows': 'ˋʃæloz', 'surfs': 'sɝfs', 'weeknight': 'ˋwikˏnaɪt', 'update': 'ˋʌpˏdet', 'blanket': 'ˋblæŋkɪt', "we're": 'wɪr', 'mooncake': 'ˋmunˏkek', 'mooncakes': 'ˋmunˏkeks', 'mahjong': 'ˋmɑˋdʒɔŋ', 'hoodie': 'ˋhʊdi', 'clothespins': 'ˋklozˏpɪnz', 'clothespin': 'ˋklozˏpɪn', 'mapo': 'ˋmɑpo', 'changi': 'ˋtʃɑŋi', 'gst': 'ˋdʒiˋɛsˋti', 'ii': 'tu'}
FIX.update({d + s: v + z for d, v in {'monday': 'ˋmʌnˏde', 'tuesday': 'ˋtuzˏde', 'wednesday': 'ˋwɛnzˏde', 'thursday': 'ˋθɝzˏde', 'friday': 'ˋfraɪˏde', 'saturday': 'ˋsætɚˏde', 'sunday': 'ˋsʌnˏde'}.items() for s, z in (('', ''), ('s', 'z'))})
# 講快黏在一起的字：字典沒有、或字典標錯的（kinda、outta、lemme）
FIX.update(x.split('=') for x in ("aww=ɔ coulda=ˋkʊdə couldja=ˋkʊdʒə coupla=ˋkʌplə cuppa=ˋkʌpə didja=ˋdɪdʒə letcha=ˋlɛtʃə meetcha=ˋmitʃə shoulda=ˋʃʊdə sorta=ˋsɔrtə whaddaya=ˋwʌdəjə whatcha=ˋwʌtʃə "
                                  "where'dja=ˋwɛrdʒə woulda=ˋwʊdə wouldja=ˋwʊdʒə kinda=ˋkaɪndə outta=ˋaʊtə lemme=ˋlɛmi 'im=ɪm 'er=ɚ").split())
# 同一個字換個地方念法就不同。「live music」＝後面接 music 的 live；「so+close」＝前面是 so 的 close
NEXT = {'close as': 'klos', 'read through': 'rɛd', 'girl+read': 'rɛd', 'read pointed': 'rɛd', 'it+read': 'rɛd', 'already+read': 'rɛd', 'waiter+read': 'rɛd', 'record a': 'rɪˋkɔrd', 'record the': 'rɪˋkɔrd', 'record him': 'rɪˋkɔrd', 'of+use': 'jus', 'phone+use': 'jus', 'good+excuse': 'ɪkˋskjus', 'daily+lives': 'laɪvz', 'ropes+separate': 'ˋsɛpəˏret', 'we+estimate': 'ˋɛstəˏmet', 'live from': 'laɪv', 'used to': 'just', 'close friend': 'klos', 'close cooperation': 'klos', 'get+close': 'klos', 'live entertainment': 'laɪv', 'contained+lead': 'lɛd', 'poet+read': 'rɛd', 'newscaster+read': 'rɛd', 'president+read': 'rɛd', "people's+lives": 'laɪvz', 'their+lives': 'laɪvz', 'saving+lives': 'laɪvz', 'of+lives': 'laɪvz', 'used the': 'juzd', 'live music': 'laɪv', 'live shows': 'laɪv', 'live show': 'laɪv', 'better+live': 'laɪv', 'close to': 'klos', 'so+close': 'klos', 'stay+close': 'klos', "you're+close": 'klos', 'guys+close': 'klos', 'too+close': 'klos', 'very+close': 'klos',
        **{w + '+close': 'klos' for w in ("seem", "was", "is", "i'm", "they're", "pretty")}, "haven't+used": 'juzd', "should've+used": 'juzd', 'used up': 'juzd', 'could+refund': 'rɪˋfʌnd', "should've+read": 'rɛd', "haven't+read": 'rɛd',
        **{'used ' + w: 'juzd' for w in ('it', 'bookstore', 'one', 'books', 'two')}, 'each+use': 'jus', 'read her': 'rɛd', "you've+read": 'rɛd', 'record your': 'rɪˋkɔrd', 'game+live': 'laɪv'}
W = r"(?<![0-9a-z'])[a-z]+(?:'[a-z]+)*"                                     # 22nd 的 nd 不是一個字
_d = {}


def cmu():
    if not _d:
        if not os.path.exists(SRC):
            req = urllib.request.Request(URL, headers={'User-Agent': 'curl/8'})
            open(SRC, 'wb').write(urllib.request.urlopen(req, timeout=60).read())
        for l in open(SRC, encoding='utf-8'):
            p = l.split('#')[0].split()
            if p and '(' not in p[0]:
                _d[p[0]] = p[1:]
    return _d


def words(data):
    """這一包課文裡用到的字（故意寫錯給他看的不算）"""
    ws = set()

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == 't' and isinstance(v, str):
                    ws.update(re.findall(W, re.sub(r'[<>]', '', v).lower().replace('’', "'")))
                elif k != 'bad':
                    walk(v)
        elif isinstance(x, list):
            for y in x:
                walk(y)
    walk(data)
    for k in list(data.get('common') or []) + [w for l in data.get('levels') or [] for w in l['word']]:
        ws.update(re.findall(W, k.lower()))
    return ws


def one(w):
    d = cmu()
    if w in FIX:
        return FIX[w]
    if w in d:
        k = kk(d[w])
        return 'ʌ' + k[1:] if re.match(r'un(?!til|i)', w) and k[0] == 'ə' else k      # unfortunately [ʌn…]
    for s, tail in (("'s", None), ("'ll", ['AH0', 'L']), ("'d", ['D']), ("'re", ['ER0']), ("'ve", ['AH0', 'V'])):      # shirt's：原字加 s 的音
        b = w[:-len(s)]
        if w.endswith(s) and (b in d or b in FIX):
            if b in FIX or b not in d:
                return FIX[b] + 'z' if s == "'s" else None
            e = d[b][-1]
            return kk(d[b] + (tail or (['IH0', 'Z'] if e in ('S', 'Z', 'SH', 'ZH', 'CH', 'JH') else ['S'] if e in ('P', 'T', 'K', 'F', 'TH') else ['Z'])))
    return None


def table(data, have=()):
    """→ ({字: 音標}, 查不到的字)。have：另一包已經有的不用再放"""
    ws = sorted(words(data) - set(have))
    out = {w: one(w) for w in ws}
    txt = json.dumps(data, ensure_ascii=False).lower().replace('<', '').replace('>', '').replace('’', "'")
    out.update({k: v for k, v in NEXT.items() if k not in have and re.search(r'\b%s\b' % k.replace('+', ' '), txt)})
    return {k: v for k, v in out.items() if v}, [w for w in ws if not out[w]]

# 要他念的句子裡有數字（6:30、500、June 8th）：念出來是哪幾個字的音標。沒有這個，那一句念完打不出分數，點數字也看不到怎麼念
_ONE = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
_TEN = '- - twenty thirty forty fifty sixty seventy eighty ninety'.split()
_TH = {'one': 'first', 'two': 'second', 'three': 'third', 'five': 'fifth', 'eight': 'eighth', 'nine': 'ninth', 'twelve': 'twelfth'}


def num(n):
    if n < 20:
        return [_ONE[n]]
    if n < 100:
        return [_TEN[n // 10]] + ([_ONE[n % 10]] if n % 10 else [])
    return [_ONE[n // 100], 'hundred'] + (num(n % 100) if n % 100 else [])


def digits(texts):
    """→ {'6:30': 'sɪks ˋθɝtɪ'}。只收幾點幾分、三位數以內、第幾；年份和電話念法不一定，不收"""
    out = {}
    for t in texts:
        for k in re.findall(r"(?<![\w$.,:-])(\d{1,2}:\d\d|\d{1,3}(?:st|nd|rd|th)?)(?![\d$,:-])\b", t.lower()):
            if ':' in k:
                h, m = map(int, k.split(':'))
                w = num(h) + (["o'clock"] if not m else ['oh'] + num(m) if m < 10 else num(m))
            else:
                w = num(int(re.match(r'\d+', k)[0]))
                if not k.isdigit():
                    w[-1] = _TH.get(w[-1]) or (w[-1][:-1] + 'ieth' if w[-1].endswith('y') else w[-1] + 'th')
            out[k] = ' '.join(one(x) for x in w)
    return out
