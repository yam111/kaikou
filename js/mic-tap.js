// 把麥克風的聲音湊成一小塊一小塊（約 0.04 秒）送出去
registerProcessor('tap', class extends AudioWorkletProcessor {
  constructor() { super(); this.b = new Float32Array(2048); this.n = 0; }
  process([[x]]) {
    if (x) { this.b.set(x, this.n); this.n += x.length; if (this.n >= this.b.length) { this.port.postMessage(this.b.slice()); this.n = 0; } }
    return true;
  }
});
