// Offline master for the 16-second title film. Run in Node with Playwright available.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const rate = 48000, seconds = 16, frames = seconds * rate;

async function render() {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const page = await browser.newPage();
    await page.evaluate(({ frames, rate }) => {
      // Reproduce the web score's room impulse and rain on subsequent renders.
      let state = 19980721;
      Math.random = () => (state = Math.imul(1664525, state) + 1013904223 >>> 0) / 4294967296;
      window.AudioContext = class extends OfflineAudioContext {
        constructor() { super(2, frames + Math.round(.025 * rate), rate); }
        resume() { return Promise.resolve(); }
      };
    }, { frames, rate });
    await page.addScriptTag({ path: path.resolve(__dirname, '../audio.js') });
    return await page.evaluate(async ({ frames, seconds, rate }) => {
      const ctx = window.score.unlock();
      window.score.rain(true);
      window.score.play(0, seconds);
      const result = await ctx.startRendering();
      const start = result.length - frames; // remove the real-time scheduling lead-in
      let peak = 0, energy = 0;
      const values = new Float32Array(frames * 2);
      for (let ch = 0; ch < 2; ch++) {
        const data = result.getChannelData(ch);
        for (let i = 0; i < frames; i++) {
          const tail = Math.min(1, (frames - 1 - i) / (.6 * rate));
          const val = data[start + i] * (0.5 - 0.5 * Math.cos(Math.PI * tail));
          values[2 * i + ch] = val;
          peak = Math.max(peak, Math.abs(val));
          energy += val * val;
        }
      }
      // Aim for -18 dBFS RMS with a -2 dBFS sample-peak ceiling for AAC encoding.
      const gain = Math.min(10 ** (-2 / 20) / peak, 10 ** (-18 / 20) / Math.sqrt(energy / values.length));
      const bytes = new Uint8Array(values.length * 3);
      for (let i = 0; i < values.length; i++) {
        const q = Math.round(values[i] * gain * 8388607);
        bytes[3 * i] = q;
        bytes[3 * i + 1] = q >> 8;
        bytes[3 * i + 2] = q >> 16;
      }
      let binary = '';
      for (let i = 0; i < bytes.length; i += 16384) {
        binary += String.fromCharCode(...bytes.subarray(i, i + 16384));
      }
      return btoa(binary);
    }, { frames, seconds, rate });
  } finally {
    await browser.close();
  }
}

function writeWav(data) {
  const header = Buffer.alloc(44);
  header.write('RIFF', 0);
  header.writeUInt32LE(36 + data.length, 4);
  header.write('WAVEfmt ', 8);
  header.writeUInt32LE(16, 16);
  header.writeUInt16LE(1, 20);
  header.writeUInt16LE(2, 22);
  header.writeUInt32LE(rate, 24);
  header.writeUInt32LE(rate * 6, 28);
  header.writeUInt16LE(6, 32);
  header.writeUInt16LE(24, 34);
  header.write('data', 36);
  header.writeUInt32LE(data.length, 40);
  const filename = path.join(__dirname, 'music.wav');
  fs.writeFileSync(filename, Buffer.concat([header, data]));
  const wav = fs.readFileSync(filename);
  assert.equal(wav.readUInt32LE(40), wav.length - 44);
  assert.equal(wav.readUInt32LE(40) / wav.readUInt32LE(28), seconds);
  assert.equal(wav.readUInt32LE(24), 48000);
  assert.equal(wav.readUInt16LE(22), 2);
  const db = v => +(20 * Math.log10(v)).toFixed(3);
  const energy = [0, 0, 0, 0];
  let max = 0, delta = 0;
  for (let i = 0; i < frames; i++) {
    const left = wav.readIntLE(44 + i * 6, 3) / 8388608;
    const right = wav.readIntLE(47 + i * 6, 3) / 8388608;
    max = Math.max(max, Math.abs(left), Math.abs(right));
    delta += Math.abs(left - right);
    energy[Math.floor(i / (rate * 4))] += (left * left + right * right) / (2 * rate * 4);
  }
  assert(delta > 0 && max < .795 && max > .1 && energy.every(x => x > .0001));
  console.log({ filename, seconds, rate, frames, peakDBFS: db(max),
    rmsDBFS: db(Math.sqrt(energy.reduce((a, b) => a + b) / 4)),
    rmsByShotDBFS: energy.map(v => db(Math.sqrt(v))) });
}

render().then(base64 => writeWav(Buffer.from(base64, 'base64')))
  .catch(error => { console.error(error); process.exitCode = 1; });
