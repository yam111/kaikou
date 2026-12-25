// 麥克風：要他開口的時候才打開，講完馬上關。開著的時候 iPhone 放聲音會變小聲。
const AC = window.AudioContext || window.webkitAudioContext;
const nap = ms => new Promise(r => setTimeout(r, ms));
// iPhone 要先說好現在是要收音還是放聲音：沒說「收音」就開麥克風會被擋（voice.js 放聲音前會改回 playback）
export const kind = t => { try { const a = navigator.audioSession; if (a && a.type !== t) a.type = t; } catch (e) { /* 舊機型沒有 */ } };
let ctx = null, tap = null;

const wake = () => {                                                      // 一定要在他手指按下去的當下叫醒
  if (!ctx || ctx.state === 'closed') { ctx = new AC(); tap = null; }
  return ctx.resume().catch(() => {});
};
const kill = () => { const c = ctx; ctx = null; tap = null; c?.close().catch(() => {}); };

// onPcm(一小塊聲音, 取樣率)；onEnd(原因)：中途被電話、別的 App 搶走。回傳 { close }；打不開會丟出錯誤
export function mic(onPcm, onEnd) {
  let shut = false, off = () => {};
  const m = { close() { shut = true; off(); } };
  kind('play-and-record');
  const up = wake();
  const start = async again => {
    const fine = !again;                                                   // 第二次改用另一種收音方式（不消回音），iPhone 走的是不同條路
    const s = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: fine, noiseSuppression: fine, autoGainControl: fine } });
    const t = s.getAudioTracks()[0];
    off = () => { off = () => {}; t.onended = null; s.getTracks().forEach(x => x.stop()); ctx?.suspend().catch(() => {}); };
    if (shut) return off();
    if (!again) await Promise.race([up, nap(300)]);
    if (ctx?.state !== 'running') await Promise.race([wake(), nap(900)]);  // 不是手指點開的（等下載完自己開始）：開始收音之後就叫得醒
    if (ctx.state !== 'running') { kill(); await Promise.race([wake(), nap(1500)]); }      // 還是叫不醒（接過電話之後常這樣）：換一個新的
    if (shut) return off();
    const c = ctx, src = c.createMediaStreamSource(s), mute = c.createGain();
    mute.gain.value = 0;                                                   // 要接到喇叭它才會動，音量設 0 就不會聽到自己
    mute.connect(c.destination);
    let node, n = 0, loud = 0, last = Date.now();
    const got = x => {
      if (shut) return;
      last = Date.now();
      for (let i = 0; i < x.length; i += 8) if (x[i]) { loud++; break; }
      n += x.length;
      onPcm(x, c.sampleRate);
    };
    try {
      if (again) throw new Error('第一種收不到');
      await Promise.race([tap ||= c.audioWorklet.addModule('js/mic-tap.js'), nap(2000).then(() => { throw new Error('太久'); })]);
      node = new AudioWorkletNode(c, 'tap', { numberOfInputs: 1, numberOfOutputs: 1, channelCount: 1, channelCountMode: 'explicit' });
      node.port.onmessage = e => got(e.data);
    } catch (e) {
      tap = null;
      node = c.createScriptProcessor(2048, 1, 1);
      node.onaudioprocess = e2 => got(new Float32Array(e2.inputBuffer.getChannelData(0)));
    }
    src.connect(node);
    node.connect(mute);
    const watch = setInterval(async () => {                                // 開了卻沒有聲音進來、或整整一秒半都是 0：關掉重開一次
      if (shut) return;
      if (c.state !== 'running' && c === ctx) c.resume().catch(() => {});
      if (Date.now() - last < 2000 && (loud || n < c.sampleRate * 1.5)) return;
      stop();
      if (again) return onEnd?.('dead');
      kill();
      kind('auto'); kind('play-and-record');
      start(true).catch(e => onEnd?.(name(e)));
    }, 300);
    const stop = () => { clearInterval(watch); t.onended = null; try { src.disconnect(); node.disconnect(); mute.disconnect(); } catch (e) { /* 已經拆了 */ } s.getTracks().forEach(x => x.stop()); };
    off = () => { off = () => {}; stop(); ctx?.suspend().catch(() => {}); };
    t.onended = () => { if (!shut) onEnd?.('busy'); };
    if (shut) off();
  };
  m.open = start(false).catch(e => { off(); throw e; });
  return m;
}
export const name = e => ({ NotAllowedError: 'not-allowed', SecurityError: 'not-allowed', NotFoundError: 'audio-capture', OverconstrainedError: 'audio-capture' })[e?.name] || 'busy';
