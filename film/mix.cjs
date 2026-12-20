// All processing stays local. Only audio is encoded; the short film's video stream is copied.
'use strict';
const fs = require('node:fs'), path = require('node:path'), { spawnSync } = require('node:child_process');
const { plan, mix } = require('../audio.js');
const bin = path.join(__dirname, '../output/tools/imageio_ffmpeg/binaries');
const local = fs.existsSync(bin) && fs.readdirSync(bin).find(f => /^ffmpeg.*\.exe$/i.test(f));
const ff = local ? path.join(bin, local) : 'ffmpeg';
const master = path.join(__dirname, 'rain-silent.mp4');
const picture = fs.existsSync(master) ? master : path.join(__dirname, 'rain-preview.mp4');
const music = process.argv.slice(2);
const rain = music.includes('--rain'), rawOnly = music.includes('--wav-only'), videoOnly = music.includes('--mp4-only');
const destination = music.find(arg => arg.startsWith('--out='));
const dir = destination ? path.resolve(destination.slice(6)) : path.resolve(__dirname, '..');
const [source, offset] = music.filter(arg => !arg.startsWith('--'));
const stamp = Date.now();

function convert(args, options = {}) {
  const result = spawnSync(ff, ['-hide_banner', '-nostdin', '-loglevel', 'error', '-n', ...args], {
    maxBuffer: 32 * 1024 * 1024, windowsHide: true, ...options
  });
  if (result.error) throw Error('无法运行 FFmpeg。请使用带工具的工程目录或将 FFmpeg 加入 PATH。');
  if (result.status !== 0) throw Error(result.stderr?.toString() || '导出未完成。');
  return result.stdout;
}
function unique(stem, ext) {
  for (let i = 0; ; i++) {
    const name = path.join(dir, stem + (i ? '-' + i : '') + ext);
    if (!fs.existsSync(name)) return name;
  }
}

function main() {
  if (rawOnly && (rain || videoOnly)) throw Error('请为原声 WAV 提供音频文件，并单独使用 --wav-only。');
  if (!fs.existsSync(dir) || !fs.statSync(dir).isDirectory()) throw Error('输出目录不存在。');
  if (music.includes('--jvke')) {
    if (rain || source || rawOnly) throw Error('已有独立 WAV，单独使用 --jvke 即可重封装。');
    const sound = path.resolve(__dirname, '../studio/sound');
    const dest = unique('等雨停-JVKE试剪', '.mp4');
    // Keep source-length cuts, the first transient and the existing picture timing.
    // Only the listening copy receives a small edge fade and a fixed level trim.
    const intro = path.join(sound, 'JVKE-intro-000-003.wav');
    const main = path.join(sound, 'JVKE-127-140.wav');
    if (![intro, main].every(f => fs.existsSync(f))) throw Error('项目中缺少私用的分段音频，未改动任何输出。');
    const filter = '[1:a]atrim=end_sample=132300,asetpts=PTS-STARTPTS,afade=t=in:d=0.06,afade=t=out:st=2.95:d=0.05[a];' +
      '[2:a]atrim=end_sample=573300,asetpts=PTS-STARTPTS,afade=t=in:d=0.05,afade=t=out:st=12.56:d=0.44[b];' +
      '[a][b]concat=n=2:v=0:a=1,volume=0.59[track]';
    convert(['-i',picture,'-i',intro,'-i',main,'-filter_complex',filter,
      '-map','0:v:0','-map','[track]','-c:v','copy','-t','16','-c:a','aac','-b:a','256k','-ar','44100',
      '-metadata','title=等雨停 · JVKE 试剪','-metadata','comment=Private timing study, 00:00-00:03 + 02:07-02:20, this is what sadness feels like',
      '-movflags','+faststart',dest]);
    console.log('16 秒试剪  ' + dest);
    return;
  }
  let parts = [{ rain: true, size: 16 }];
  if (!rain) {
    if (!source || !fs.existsSync(source) || !fs.statSync(source).isFile()) {
      throw Error('请将本地完整歌曲、13 秒原声或拼好的 16 秒音频文件拖到“配乐导出.cmd”上。');
    }
    const src = path.resolve(source);
    const probe = spawnSync(ff, ['-hide_banner', '-nostdin', '-i', src], { encoding: 'utf8', windowsHide: true });
    if (probe.error) throw Error('未找到 FFmpeg。请在原工程目录内使用或将 FFmpeg 加入 PATH。');
    const duration = probe.stderr.match(/Duration: (\d+):(\d+):([\d.]+)/);
    const track = probe.stderr.match(/Audio: (\S+).*?(\d+) Hz/);
    if (!duration || !track) throw Error('无法识别音轨，请选择 MP3、WAV、FLAC 或 M4A。');
    const rate = +track[2], seconds = +duration[1] * 3600 + (+duration[2]) * 60 + (+duration[3]);
    const precision = track[1].replace(/,$/, '').replace(/be$/, 'le');
    const codec = /^pcm_(?:u8|[sf](?:16|24|32|64)le)$/.test(precision) ? precision :
      /Audio: [^\n]*(?:s32|s64|dbl)/.test(probe.stderr) ? 'pcm_f64le' : 'pcm_f32le';
    parts = plan(seconds, offset);
    for (const part of parts) {
      if (part.rain) continue;
      const first = Math.round(part.from * rate), last = first + part.size * rate;
      const take = ['-i', src, '-map', '0:a:0', '-af',
        'atrim=start_sample=' + first + ':end_sample=' + last + ',asetpts=PTS-STARTPTS'];
      const label = part.from + '-' + +(part.from + part.size).toFixed(4) + 's';
      if (!videoOnly) {
        const wav = unique('原声-' + label + '-' + stamp, '.wav');
        convert([...take, '-c:a', codec, wav]);
        console.log('原声 ' + label + ' · ' + rate + ' Hz · ' + codec + '  ' + wav);
      }
      if (rawOnly) continue;
      // Downmix only the listening copy, preserving source-rate samples in the separate WAV above.
      const pcm = convert([...take, '-ar', '48000', '-ac', '2', '-f', 'f32le', 'pipe:1']);
      if (pcm.length < (part.size - .002) * 48000 * 8) throw Error('实际解码长度不足，请检查音频版本和起点。');
      const channels = [new Float32Array(part.size * 48000), new Float32Array(part.size * 48000)];
      for (let i = 0; i < Math.min(pcm.length / 8, channels[0].length); i++) {
        channels[0][i] = pcm.readFloatLE(8 * i);
        channels[1][i] = pcm.readFloatLE(8 * i + 4);
      }
      part.from = 0;
      part.channels = channels;
    }
  }
  if (rawOnly) return;

  const channels = mix(48000, parts);
  const input = Buffer.alloc(channels[0].length * 8);
  for (let i = 0; i < channels[0].length; i++) {
    input.writeFloatLE(channels[0][i], 8 * i);
    input.writeFloatLE(channels[1][i], 8 * i + 4);
  }
  const dest = unique(rain ? '等雨停-雨声版' : '等雨停-配乐版-' + stamp, '.mp4');
  convert(['-i', picture, '-f', 'f32le', '-ar', '48000', '-ac', '2', '-i', 'pipe:0',
    '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-t', '16', '-c:a', 'aac', '-b:a', '224k',
    '-movflags', '+faststart', dest], { input });
  console.log('16 秒成片  ' + dest);
}

try { main(); } catch (error) { console.error(error.message); process.exitCode = 1; }
