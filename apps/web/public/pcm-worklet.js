// Mengubah suara mikrofon menjadi PCM 16-bit dengan laju tetap, dikirim per 80 ms ke lib/listen.ts.
class PcmWorklet extends AudioWorkletProcessor {
  constructor(options) {
    super();
    const rate = options.processorOptions.rate;
    this.step = sampleRate / rate;
    this.out = new Int16Array(Math.round(rate * 0.08));
    this.n = 0;
    this.sum = 0;
    this.count = 0;
    this.pos = 0;
  }

  process([input]) {
    for (const v of input[0] ?? []) {
      this.sum += v;
      this.count += 1;
      this.pos += 1;
      if (this.pos < this.step) continue;
      this.pos -= this.step;
      this.out[this.n++] = Math.max(-1, Math.min(1, this.sum / this.count)) * 32767;
      this.sum = 0;
      this.count = 0;
      if (this.n === this.out.length) {
        const chunk = this.out.slice().buffer;
        this.port.postMessage(chunk, [chunk]);
        this.n = 0;
      }
    }
    return true;
  }
}

registerProcessor("pcm-worklet", PcmWorklet);
