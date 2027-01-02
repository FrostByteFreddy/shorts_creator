// runs in the sound thread of the browser: hands over the microphone as it is, 2048 values at a time
registerProcessor('recorder', class extends AudioWorkletProcessor {
  constructor() { super(); this.b = new Float32Array(2048); this.n = 0 }
  process([input]) { const x = input[0]; if (x) for (const v of x) { this.b[this.n++] = v; if (this.n === 2048) { this.port.postMessage(this.b.slice()); this.n = 0 } } return true }
})
