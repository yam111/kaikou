# 今日安排、跨日複習、手動選課與舊版進度，使用獨立瀏覽器存檔。
from shot import App, OUT
from walk import EAR, FAST, RATE

ROUTE = """async () => {
 const {route,recordStudy,doneToday,warmup} = await import('./js/plan.js');
 const {plant} = await import('./js/store.js');
 const {zeroSteps} = await import('./js/steps.js');
 const ctx=kk.my(),d=kk.C(), must=(ok,key)=>{if(!ok)throw Error(key)};
 ctx.lv={};ctx.item={};
 must(route()===101,'新手第一課');
 ctx.lv[110]={at:1,touched:5};ctx.lv[112]={at:2,touched:6};
 must(route()===112,'接續最近一次');
 ctx.lv[110].touched=7;
 must(route()===110,'第一步也能接續');
 ctx.lv={};
 d.zero.forEach(l=>ctx.lv[l.no]={end:1});
 must(route()===501,'文法');
 const before=warmup(501,[]);
 must(before[0]?.catchup,'舊進度補用法');
 ctx.lv[501]={end:1};
 const a=route();
 must(d.first.some(l=>l.no===a),'練場合');
 ctx.lv[a]={p:{s0:1}};
 must(route()===a,'接續場合');
 ctx.lv[a].end=2;
 must(route()===502,'文法第二堂');
 ctx.lv[502]={end:2};
 ctx.lv[route()]={end:3};
 must(route()===503,'文法第三堂');
 ctx.lv[503]={end:4};
 must(route()===401,'禮貌');
 recordStudy(503);recordStudy(503);
 must(doneToday().length===1,'同課不重算');
 ctx.study.day='2001-01-01';
 must(!doneToday().length,'換日');
 ctx.lv={101:{end:3}};
 const weak='u:101',other='z:101:0';
 plant(weak);plant(other);
 ctx.item[weak].n=1;ctx.item[weak].due=0;ctx.item[other].due=0;
 const s=warmup(102,[other,weak]);
 must(s[0].review && s[0].rid===weak && s.length<=4,'弱項優先');
 ctx.lv[102]={at:1};
 must(!warmup(102,[weak]).length,'接續時不重來');
 delete ctx.lv[102];
 kk.go('home');
 return route();
}"""


def daily(a):
    p, tap = a.p, a.tap
    p.set_viewport_size({'width': 390, 'height': 664})
    p.wait_for_selector('.hero.today', timeout=4000)
    assert p.evaluate(ROUTE) == 102
    p.wait_for_timeout(540)
    assert '換情境複習' in p.inner_text('.todaySteps')
    p.screenshot(path=OUT + 'daily.png', scale='css')
    tap('.hero [data-z]')
    assert p.locator('[data-a=new]').count()
    tap('[data-a=go]')
    assert p.locator('.usePick').count()
    tap('[data-a=ok]')
    tap('.foot .cta')
    tap('.lamp', 850)
    tap('[data-a=next]')
    assert p.evaluate("kk.my().item['u:101'].due>Date.now() && kk.my().item['u:101'].n===2")
    print('✓ 接續、課程交錯、跨日、舊版補學、弱項優先，複習後確實排下次')
    p.evaluate("kk.go('home')")
    p.wait_for_timeout(470)
    tap('[data-rules]')
    assert p.locator('[data-rule]').count() >= 20
    tap('[data-place]')
    assert '教室' in p.inner_text('.useNote')
    assert p.evaluate('!kk.my().lv[115]?.end')
    print('✓ 隨時可以直接補用法，不會把該課當成上完')
    p.evaluate("kk.go('home')")
    p.wait_for_timeout(500)
    tap('.seg [data-lang=en]', 900)
    p.wait_for_selector('.hero [data-z="101"]', timeout=5000)
    assert '換情境複習' not in p.inner_text('.todaySteps')
    assert p.evaluate("kk.st().ja.item['u:101'].n===2 && !kk.st().en.item['u:101']")
    print('✓ 語言切換後當日安排及練習紀錄分開')


if __name__ == '__main__':
    a = App('ja', ear=EAR + FAST + RATE, state={'v': 1, 'lang': 'ja', 'seen': {'hi': 1, 'how': 1, 'mic': 1, 'sc': 9}})
    try:
        daily(a)
        assert not a.err, a.err
    except BaseException:
        print(a.err[:2], a.p.locator('.pg').first.inner_text(timeout=2000)[:360])
        raise
    finally:
        a.close()
