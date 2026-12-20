/* 雾港电台 · 所有声音都在浏览器中生成或解码。时间单位为秒。 */
(() => {
  'use strict';
  let ctx, air, sourceBuffer, playing, ambience;
  let raining = false, ducked = false, revision = 0;

  function unlock() {
    if (!ctx) {
      const Audio = window.AudioContext || window.webkitAudioContext;
      if (!Audio) throw new Error('当前浏览器不支持 Web Audio。');
      ctx = new Audio();
    }
    if (ctx.state !== 'running') ctx.resume().catch(() => {});
    return ctx;
  }

  // A stereo noise bed doubles as the source for the recorder's mechanical clicks.
  function noise() {
    if (air) return air;
    air = ctx.createBuffer(2, ctx.sampleRate * 5, ctx.sampleRate);
    for (let ch = 0; ch < 2; ch++) {
      const data = air.getChannelData(ch);
      for (let j = 0; j < data.length; j++) data[j] = Math.random() * 2 - 1;
      for (let tap = 0; tap < 280; tap++) {
        const at = Math.floor(Math.random() * data.length);
        const freq = (850 + Math.random() * 2300) * 2 * Math.PI / ctx.sampleRate;
        const amplitude = Math.random() * 1.25;
        for (let j = 0; j < ctx.sampleRate * .03 && at + j < data.length; j++) {
          data[at + j] += amplitude * Math.sin(freq * j) * Math.exp(-150 * j / ctx.sampleRate);
        }
      }
    }
    return air;
  }

  function rain(on) {
    raining = !!on;
    if (raining) {
      unlock();
      if (!ambience) {
        const source = ctx.createBufferSource(), low = ctx.createBiquadFilter();
        const level = ctx.createGain();
        level.gain.value = 0;
        source.buffer = noise();
        source.loop = true;
        low.frequency.value = 2700;
        low.Q.value = -.8;
        source.connect(low).connect(level).connect(ctx.destination);
        source.start();
        ambience = { source, level };
      }
    }
    if (!ambience) return;
    const { source, level } = ambience;
    level.gain.setTargetAtTime(raining ? (ducked ? .008 : .042) : 0, ctx.currentTime, .15);
    if (!raining) {
      ambience = null;
      source.onended = () => level.disconnect();
      source.stop(ctx.currentTime + .8);
    }
  }

  function duck(on) {
    ducked = !!on;
    if (ambience) rain(raining);
  }

  function tick() {
    unlock();
    for (const [delay, freq, volume] of [[0, 1950, .25], [.042, 670, .32]]) {
      const at = ctx.currentTime + delay;
      const src = ctx.createBufferSource(), filter = ctx.createBiquadFilter(), level = ctx.createGain();
      src.buffer = noise();
      filter.type = 'bandpass';
      filter.frequency.value = freq;
      filter.Q.value = 1.6;
      level.gain.setValueAtTime(volume, at);
      level.gain.exponentialRampToValueAtTime(.0001, at + .075);
      src.connect(filter).connect(level).connect(ctx.destination);
      src.start(at, Math.random() * 4, .08);
      src.onended = () => level.disconnect();
    }
  }

  async function load(file) {
    const context = unlock(), request = ++revision;
    const buffer = await context.decodeAudioData(await file.arrayBuffer());
    if (request !== revision) throw new DOMException('已更换音频', 'AbortError');
    plan(buffer.duration);
    cached = null;
    stop();
    sourceBuffer = buffer;
    return buffer.duration;
  }

  function clear() {
    revision++;
    stop();
    sourceBuffer = null;
    cached = null;
  }

  function peaks(n) {
    n = Math.floor(n);
    if (!sourceBuffer || !Number.isFinite(n) || n < 1) return [];
    const result = Array(n).fill(0), stride = sourceBuffer.length / n;
    let max = 0;
    for (let ch = 0; ch < sourceBuffer.numberOfChannels; ch++) {
      const samples = sourceBuffer.getChannelData(ch);
      for (let i = 0; i < n; i++) {
        const begin = Math.floor(i * stride), end = Math.max(begin + 1, Math.floor((i + 1) * stride));
        let peak = result[i];
        for (let j = begin; j < end; j++) peak = Math.max(peak, Math.abs(samples[j]));
        result[i] = peak;
        max = Math.max(max, peak);
      }
    }
    return max ? result.map(v => v / max) : result;
  }

  // Shared source plan for the Web Audio player and film/mix.cjs.
  // Times are seconds from the start of the decoded recording, never a speed change.
  function plan(seconds, offset) {
    if (seconds >= 139.999) {
      const start = offset == null ? 127 : Number(offset);
      if (!Number.isFinite(start) || start < 0 || start + 13 > seconds + .001) throw Error('所选起点后须有完整的 13 秒。');
      return [{ from: 0, size: 3 }, { from: start, size: 13 }];
    }
    if (seconds >= 15.999 && seconds < 17) return [{ from: 0, size: 16 }];
    if (seconds >= 12.999 && seconds < 14) return [{ rain: true, size: 3 }, { from: 0, size: 13 }];
    throw Error('请选择 2 分 20 秒以上的完整版、13 秒原声或已拼好的 16 秒片段。');
  }

  // Stereo drizzle with two distant, slow swells of low-passed noise. No impact samples.
  function weather(rate, seconds) {
    const n = Math.round(rate * seconds);
    const channels = [new Float32Array(n), new Float32Array(n)];
    let seed = 19880917;
    const white = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 2147483648 - 1;
    const coeff = f => 1 - Math.exp(-2 * Math.PI * f / rate);
    const light = coeff(3400), dark = coeff(450), roll = coeff(95), air = coeff(34);
    let a = 0, b = 0, c = 0, l = 0, r = 0, lowL = 0, lowR = 0;
    for (let i = 0; i < n; i++) {
      const t = i / rate;
      a += roll * (white() - a);
      b += roll * (a - b);
      c += air * (b - c);
      const distant = (b - c) * (1.25 * Math.exp(-((t - 1.7) ** 2) / 1.75) + .93 * Math.exp(-((t - 10.7) ** 2) / 5));
      const breeze = .102 + .013 * Math.sin(1.5 * t) + .011 * Math.sin(.43 * t);
      const shared = white() * .42;
      l += light * (white() + shared - l);
      r += light * (white() + shared - r);
      lowL += dark * (l - lowL);
      lowR += dark * (r - lowR);
      channels[0][i] = breeze * (l + .64 * lowL) + distant;
      channels[1][i] = breeze * (r + .64 * lowR) + distant * .94;
    }
    return channels;
  }

  // The listening copy gets a fixed gain per excerpt. Unprocessed WAV exports bypass it.
  function mix(rate, sections) {
    const output = [new Float32Array(16 * rate), new Float32Array(16 * rate)];
    let index = 0;
    for (const part of sections) {
      const channels = part.rain ? weather(rate, part.size) : part.channels;
      const frames = Math.round(rate * part.size), offset = Math.round(rate * (part.from || 0));
      const edge = Math.round(rate * (part.rain ? .24 : .018));
      let peak = 0, energy = 0;
      for (const samples of channels) {
        for (let i = offset; i < offset + frames; i++) {
          const x = samples[i] || 0;
          peak = Math.max(peak, Math.abs(x));
          energy += x * x;
        }
      }
      const gain = Math.min(part.rain ? 1 : .68, .60 / peak, .087 / Math.sqrt(energy / (frames * channels.length)));
      for (let i = 0; i < frames; i++) {
        const amp = gain * Math.min(1, i / edge, (frames - 1 - i) / edge);
        output[0][index + i] = (channels[0][offset + i] || 0) * amp;
        output[1][index + i] = ((channels[1] || channels[0])[offset + i] || 0) * amp;
      }
      index += frames;
    }
    return output;
  }
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = { plan, mix };
    return;
  }

  let cached;
  function prepare(offset) {
    if (cached && cached.offset === offset && cached.source === sourceBuffer) return cached.buffer;
    const rate = ctx.sampleRate;
    let parts = [{ rain: true, size: 16 }];
    if (sourceBuffer) {
      const channels = Array.from({ length: Math.min(2, sourceBuffer.numberOfChannels) }, (_, ch) => sourceBuffer.getChannelData(ch));
      parts = plan(sourceBuffer.duration, offset).map(part => ({ ...part, channels }));
    }
    const buffer = ctx.createBuffer(2, rate * 16, rate);
    mix(rate, parts).forEach((samples, ch) => buffer.copyToChannel(samples, ch));
    cached = { offset, source: sourceBuffer, buffer };
    return buffer;
  }

  function stop() {
    if (!playing) return;
    const { bus, clock } = playing;
    playing = null;
    const now = ctx.currentTime;
    const g = bus.gain, current = g.value;
    g.cancelScheduledValues(now);
    g.setValueAtTime(current, now);
    g.setTargetAtTime(0, now, .005);
    clock.stop(now + .035);
  }

  function play(offset, duration = 16, done) {
    unlock();
    stop();
    const buffer = prepare(offset);
    duration = Math.min(16, Math.max(.01, Number(duration) || 16));
    const bus = ctx.createGain(), clock = ctx.createBufferSource();
    clock.buffer = buffer;
    clock.connect(bus).connect(ctx.destination);
    playing = { bus, clock };
    clock.onended = () => {
      bus.disconnect();
      if (playing?.clock !== clock) return;
      playing = null;
      if (typeof done === 'function') done();
    };
    clock.start(ctx.currentTime + .005, 0, duration);
    return duration;
  }

  window.score = { unlock, rain, duck, tick, load, clear, peaks, play, stop, plan };
})();
