// 寫英文常寫錯的：台灣人最常見、App 又看得出來的才列。只提醒「看一下」，不說一定錯。
// 每一條：[找什麼, 為什麼（找到的字 → 說明）, 前面是這個就不算（move in last year）]。test/slips.mjs 拿 App 裡全部的英文句子跑過，對的句子一條都不會提醒。
import { C } from './ui.js';

const V0 = 'have|go|like|want|need|say|think|know|live|work|make|take|feel|look|get|do|enjoy|hope|love|use|play|study';
const ENDS = '(?=\\s*(?:[.,!?;]|$)|\\s+(?:to|in|for|about|from|on|at|but|so|because|when|with|every|that|which|who|is|was|and|i|we|he|she|they)\\b)';
const S1 = (t, b = '') => `<b lang="en">${t}</b>${b}`;
const RULES = [
  [/\b(?:although|even though)\b[^.!?;]*,\s*but\b/gi, () => `${S1('although')} 和 ${S1('but')} 只能用一個，把 ${S1('but')} 拿掉`],
  [/(?:^|[.!?]\s+)because\b[^.!?;]*,\s*so\b/gi, () => `${S1('because')} 和 ${S1('so')} 只能用一個，把 ${S1('so')} 拿掉`],
  [/\b(?:i|we|they|you|he|she) very (?:like|love|enjoy|want|hate|need)s?\b/gi, () => `動詞前面用 ${S1('really')}，或把 ${S1('very much')} 放後面`],
  [/\bthere (?:have|has|had) (?:a|an|the|many|some|no|lots|two|three|four|five|several|much)\b/gi, () => `「某個地方有」要用 ${S1('there is')}、${S1('there are')}`],
  [/\bmore (?:better|bigger|smaller|easier|faster|cheaper|happier|taller|longer|shorter|stronger|healthier|busier|nicer|warmer|colder|hotter|earlier|closer|worse)\b/gi, m => `${S1(m.split(' ')[1])} 本身就有「更」的意思，不用再加 ${S1('more')}`],
  [/\bdiscuss(?:es|ed|ing)? about\b/gi, () => `${S1('discuss')} 後面直接接要討論的事，不加 ${S1('about')}`],
  [/\blisten(?:s|ed|ing)? (?:music|songs?|radio|the (?:music|radio|songs?|news|teacher)|my|his|her|podcasts?|him|them|me)\b/gi, () => `${S1('listen')} 後面要有 ${S1('to')}`],
  [/\b(?:go|goes|went|going|come|came|coming|comes|return|returned) to (?:home|abroad|there|here|overseas|upstairs|downstairs|downtown)\b/gi, m => `${S1(m.split(' ').pop())} 前面不加 ${S1('to')}`],
  [/\b(?:didn't|did not|doesn't|does not|don't|do not) (?:went|saw|ate|had|got|made|took|came|bought|gave|found|knew|thought|told|said|felt|wanted|liked|needed|tried|worked|played|studied|finished|has|goes|likes|wants|needs)\b/gi, m => `${S1(m.split(' ').slice(0, -1).join(' '))} 後面的動詞用原來的樣子`],
  [/\b(?:i|you|he|she|it|we|they|people|students|parents) (?:must|should|might) to\b/gi, m => `${S1(m.split(' ')[1])} 後面直接接動詞，不加 ${S1('to')}`],
  [/\b(the|a|an|to|of|is|was|i|my|we|he|she|for|with|but|and) \1\b/gi, m => `${S1(m.split(' ')[0])} 寫了兩次`],
  [/\beveryday(?=\s*(?:[.,!?;]|$))/gi, () => `「每天」是 ${S1('every day')} 兩個字，連在一起的 ${S1('everyday')} 是「日常的」`],
  [/\b(?:am|is|are|was|were|i'm|we're|they're|you're)(?: not)? (?:agree|disagree)\b/gi, () => `${S1('agree')} 是動詞，直接寫 ${S1('I agree')}`],
  [/\bin the other hand\b/gi, () => `「另一方面」是 ${S1('on the other hand')}`],
  [/\blook(?:s|ed|ing)? forward to (?:see|meet|hear|go|have|get|be|know|learn|eat|join)\b/gi, () => `${S1('look forward to')} 後面的動詞要加 ${S1('-ing')}`],
  [/\b(?:enjoy|avoid|dislike)(?:s|ed|d|ing)? to (?!the\b)[a-z]+/gi, m => `${S1(m.split(' ')[0])} 後面的動詞用 ${S1('-ing')}，不用 ${S1('to')}`],
  [/\bborrow (?:me|him|her|us|them)\b/gi, () => `${S1('borrow')} 是跟人借；借給人要用 ${S1('lend')}`],
  [/\b(?:let|lets|letting) (?:me|him|her|us|them|you|people|children|students|kids) to\b/gi, () => `${S1('let')} 後面直接接動詞，不加 ${S1('to')}`],
  [/\b(?:make|makes|made|making) (?:me|him|us) to\b/gi, () => `${S1('make')} 後面直接接動詞，不加 ${S1('to')}`],
  [/\b(?:he|she|it) don't\b/gi, m => `${S1(m.split(' ')[0])} 要配 ${S1("doesn't")}`],
  [new RegExp(`(?:^|[.!?]\\s+)(?:he|she|it|my (?:father|mother|dad|mom|brother|sister|friend|boss|teacher|wife|husband|son|daughter)) (?:${V0})\\b`, 'gi'), m => `只有一個人的時候，${S1(m.split(' ').pop())} 後面要加 ${S1('s')}（${S1('have')} 變成 ${S1('has')}）；講過去的事用過去的樣子`],
  [/\bi(?:'m| am) (?:go|want|think|have|feel|work|live|study|eat|know|need|hope|enjoy)\b/gi, m => `${S1('I am')} 後面不能直接接 ${S1(m.split(' ').pop())}：拿掉 ${S1('am')}，或改成 ${S1('-ing')}`],
  [new RegExp(`\\bmany (?:money|homework|information|advice|furniture|luggage|traffic|equipment|knowledge|fun)${ENDS}`, 'gi'), m => `${S1(m.split(' ')[1])} 不能數，用 ${S1('a lot of')} 或 ${S1('much')}`],
  [/\b(?:informations|advices|homeworks|furnitures|luggages|equipments|knowledges)\b/gi, m => `${S1(m.replace(/s$/i, ''))} 不能數，後面不加 ${S1('s')}`],
  [/\bspen(?:d|ds|t|ding) (?:[\w-]+ ){0,3}(?:time|hours?|minutes?|days?|weeks?|months?|years?) to (?!the\b|a\b|my\b|\d)[a-z]+/gi, () => `花時間做什麼：${S1('spend')} 時間 ${S1('＋ -ing')}，不用 ${S1('to')}`],
  [/\bplay(?:s|ed|ing)? (?:the |my )?(?:computer|phone|cell phone)(?=\s*(?:[.,!?;]|$)|\s+(?:every|all|at|and|for|after|before|when|in)\b)/gi, () => `玩電腦、玩手機不用 ${S1('play')}：${S1('play computer games')}、${S1('use my phone')}`],
  [/\b(?:open|opens|opened|opening|close|closes|closed|closing) the (?:lights?|tv|television|radio|fan|air conditioner)\b/gi, () => `開、關電器用 ${S1('turn on')}、${S1('turn off')}`],
  [/\b(?:in|on|at) (?:last|next) (?:night|week|month|year|summer|winter|spring|fall|weekend|monday|tuesday|wednesday|thursday|friday|saturday|sunday)(?!')\b/gi, m => `${S1(m.split(' ')[1])} 前面不加 ${S1(m.split(' ')[0].toLowerCase())}`, /\bback $|\b(?:mov|com|cam|check|hand|turn|drop|log|sign|go|went|carr|hold|held|put|keep|kept|settl)\w* $/i],
  [/(?:^|[.!?]\s+)how to [^.!?]*\?/gi, () => `問句要有主詞：${S1('How do I …?')}、${S1('How can I …?')}`],
  [/\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|april|june|july|august|september|october|november|december|english|japanese|taiwanese|taiwan|taipei|japan|america)\b/g, m => `${S1(m[0].toUpperCase() + m.slice(1))} 開頭要大寫`],
];
// 一個人、很多人：people is。前面有 of 的（one of the people is）不算
const MANY = /\b(people|children|men|women) (is|was|has|doesn't|isn't|wasn't|likes|thinks|wants|needs)\b/gi;
// a、an 看的是聲音：字典裡有音標的才查
const vowel = w => { const p = (C()?.kk || {})[w.toLowerCase()], s = typeof p === 'string' ? p : p?.[0]; return s ? /^[ˋˏˊˈˌ']*[æɑɛɪiəɜɔʊuʌeoaɝɚɒ]/.test(s) : null; };

// 回傳 [[他寫的那幾個字, 說明]…]，最多 max 個，同一種只說一次
export function slips(text, max = 5) {
  const t = text.replace(/[’‘]/g, "'").replace(/\s+/g, ' ').trim(), out = [];
  for (const [re, why, not] of RULES) { re.lastIndex = 0; const m = re.exec(t); if (m && !not?.test(t.slice(0, m.index))) { const w = m[0].replace(/^[.!?]\s+/, '').trim(); out.push([w, why(w)]); } }
  MANY.lastIndex = 0;
  for (let m; (m = MANY.exec(t));) if (!/\b(?:(?:of|with|and)(?: \w+){0,3}|how many) $/i.test(t.slice(Math.max(0, m.index - 40), m.index))) { out.push([m[0], `${S1(m[1])} 是很多人，用 ${S1('are')}、${S1('were')}、${S1('have')}`]); break; }
  for (const m of t.matchAll(/\b(a|an) ([a-z]+)\b/g)) { const v = vowel(m[2]); if (v !== null && v !== (m[1] === 'an')) { out.push([m[0], `${S1(m[2])} 開頭念的是${v ? '母音' : '子音'}，前面用 ${S1(v ? 'an' : 'a')}`]); break; } }
  return out.slice(0, max);
}
