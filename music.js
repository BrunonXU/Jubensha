(() => {
  'use strict';
  const original = '合成雨声 · 远雷';
  const edit = window.filmCue;
  const song = 'JVKE · this is what sadness feels like';
  const cue = window.cue = { offset: 0, mode: edit ? 'song' : 'rain', name: edit ? song : original };
  const score = window.score;
  // 100 ms peaks from the 48 kHz rain mix.
  const rain = [19,39,52,59,59,57,60,64,66,70,76,79,77,100,73,72,70,70,82,78,79,72,60,64,69,59,69,58,64,53,56,51,52,55,52,62,54,48,55,52,53,59,58,56,58,65,63,62,61,66,73,68,63,66,58,62,62,60,57,58,60,57,52,55,55,55,51,48,50,48,45,44,45,43,44,46,44,48,45,45,44,44,44,58,47,53,52,55,63,57,54,68,59,57,63,62,63,60,65,58,58,58,58,60,65,65,56,54,59,53,56,53,51,68,61,50,61,48,47,48,49,49,51,55,53,48,58,61,54,63,53,55,57,59,61,52,54,54,53,58,57,56,57,59,53,53,51,50,50,51,45,46,46,45,45,48,48,46,37,20].map(v => v / 100);
  const musicPeaks = edit?.peaks.map(v=>v/100);
  let length = 16, waveform = musicPeaks || rain, busy = false, refresh;
  const full = () => length >= 139.999;
  const excerpt = () => length < 14;
  const limit = () => full() ? Math.max(127, Math.floor((length - 13) * 10) / 10) : 0;
  const preset = () => full() ? 127 : 0;
  const time = seconds => {
    const n = Math.round(seconds * 10);
    const pad = v => String(v).padStart(2, '0');
    return pad(Math.floor(n / 600)) + ':' + pad(Math.floor(n / 10) % 60) + '.' + (n % 10);
  };

  window.openMusic = function () {
    let player, start, animation, paused = false, native;
    window.modal('SOUNDTRACK　/　16 SEC', '短片配乐', `
      <div class="mr-mix">
        <div class="mr-modes" role="group" aria-label="片尾音轨" ${edit?'':'hidden'}>
          <button id="mr-song" type="button">JVKE 试剪</button>
          <button id="mr-rain" type="button">雨声与远雷</button>
        </div>
        <div class="mr-head"><strong id="mr-track"></strong><button id="mr-clear" type="button">移除</button></div>
        <div class="mr-wave">
          <svg aria-hidden="true" viewBox="0 0 480 100" preserveAspectRatio="none"><path /></svg>
          <div id="mr-intro"></div><div id="mr-window"></div><div id="mr-cursor"></div>
          <input id="mr-offset" aria-label="第二段起点（秒）" type="range" min="0" step="0.1">
        </div>
        <div class="mr-times"><output id="mr-current"></output><span id="mr-cut"></span></div>
        <div id="mr-adjust">
          <button type="button" id="mr-back" aria-label="起点提前 0.1 秒">− 0.1 s</button>
          <button type="button" id="mr-next" aria-label="起点延后 0.1 秒">+ 0.1 s</button>
          <button type="button" id="mr-reset">复位</button>
        </div>
        <div class="mr-actions">
          <button type="button" id="mr-listen" class="primary">试听</button>
          <button type="button" id="mr-choose">选择本地音频</button>
          <input type="file" id="mr-file" accept="audio/*,.wav,.m4a,.mp3,.ogg,.flac" hidden>
        </div>
        <div id="mr-state" role="status"></div>
        <div class="mr-note">
          <a href="https://www.youtube.com/watch?v=RyzJlbdslCA&amp;t=127s" target="_blank" rel="noopener noreferrer">从 02:07 听专辑版 ↗</a>
          ${edit?'<span class="mr-files"> · <a href="studio/sound/JVKE-intro-000-003.wav" download>前奏 WAV</a> · <a href="studio/sound/JVKE-127-140.wav" download>后段 WAV</a></span>':''}
          <details><summary>换一段音乐</summary>选取完整版，后段起点可微调。也可选 13 秒原声或已拼好的 16 秒音频。文件只在本页使用，刷新后恢复默认配乐。</details>
          <details><summary>导出原声和配乐短片</summary>
            将歌曲从文件夹拖到同目录的「配乐导出.cmd」。完整歌曲会导出两个原采样率的独立 WAV 和一部 16 秒 MP4。只有试听和成片会调整音量、淡入淡出。<br>
            导出工具独立运行。要沿用当前起点，在项目目录里执行
            <code id="mr-command"></code>
            替换引号里的文件名。仅导出原声可在末尾加 <code>--wav-only</code>。
          </details>
        </div>
      </div>`, () => {
      refresh = null;
      stop();
    });

    const el = key => document.getElementById('mr-' + key);
    const range = el('offset'), listen = el('listen'), file = el('file');
    function progress(elapsed) {
      const split = full() || excerpt();
      const position = split ? (elapsed < 3 ? elapsed : cue.offset + elapsed - 3) : elapsed;
      el('current').textContent = time(excerpt() ? elapsed : position);
      el('cursor').style.left = (100 * (excerpt() ? elapsed / 16 : position / length)) + '%';
    }
    function frame() {
      progress(Math.max(0, Math.min(16, player.currentTime - start)));
      animation = requestAnimationFrame(frame);
    }
    function stop() {
      if (!player && !native) return;
      cancelAnimationFrame(animation);
      if (native) {
        native.pause();
        native.onended = native.ontimeupdate = native.onerror = null;
        native.removeAttribute('src');
        native.load();
        native = null;
      }
      score.stop();
      if (paused) score.unlock();
      score.duck(false);
      paused = false;
      player = null;
      listen.textContent = '试听';
      if (refresh) progress(0);
    }
    listen.onclick = () => {
      if (cue.mode === 'song') {
        if (!native) {
          native = new Audio(edit.src);
          native.ontimeupdate=()=>progress(native.currentTime);
          native.onended=stop;
        } else if (!native.paused) {
          native.pause();
          score.duck(false);
          listen.textContent='继续';
          return;
        }
        const sound=native;
        score.duck(true);
        listen.textContent='暂停';
        sound.play().catch(()=>{
          if (sound!==native) return;
          stop();
          el('state').textContent='找不到试剪文件，可以改选雨声或本地音频。';
        });
        return;
      }
      if (player && !paused) {
        cancelAnimationFrame(animation);
        player.suspend();
        paused = true;
        listen.textContent = '继续';
        return;
      }
      try {
        player = score.unlock();
        if (!paused) {
          score.duck(true);
          score.play(cue.offset, 16, stop);
          start = player.currentTime + .005;
        }
        paused = false;
        listen.textContent = '暂停';
        frame();
      } catch {
        stop();
        el('state').textContent = '无法播放，请尝试在新版浏览器中打开。';
      }
    };

    function adjust(offset) {
      stop();
      cue.offset = Math.min(limit(), Math.max(0, Math.round(offset * 10) / 10));
      range.value = cue.offset;
      range.setAttribute('aria-valuetext', time(cue.offset));
      el('cut').textContent = cue.mode === 'song' ? '00:00 – 00:03　＋　02:07 – 02:20' : full() ? time(cue.offset) + ' – ' + time(cue.offset + 13) :
        excerpt() ? '雨声 3 秒 + 原声 13 秒' : '00:00.0 – 00:16.0';
      el('command').textContent = 'node film/mix.cjs "歌曲.mp3" ' + (full() ? cue.offset : excerpt() || waveform !== rain ? '' : '127');
      el('window').style.left = 100 * (excerpt() || cue.mode === 'song' ? 3 / 16 : cue.offset / length) + '%';
      el('back').disabled = busy || cue.offset <= 0;
      el('next').disabled = busy || cue.offset >= limit();
      progress(0);
    }
    range.oninput = () => adjust(Number(range.value));
    el('back').onclick = () => adjust(cue.offset - .1);
    el('next').onclick = () => adjust(cue.offset + .1);
    el('reset').onclick = () => adjust(preset());
    function setMode(mode) {
      stop();
      score.clear();
      cue.mode = mode;
      cue.name = mode === 'song' ? song : original;
      cue.offset = 0;
      length = 16;
      waveform = mode === 'song' ? musicPeaks : rain;
      refresh();
    }
    el('clear').onclick=()=>setMode(edit?'song':'rain');
    el('song').onclick=()=>setMode('song');
    el('rain').onclick=()=>setMode('rain');
    el('choose').onclick = () => { stop(); file.click(); };
    file.onchange = async () => {
      const track = file.files[0];
      if (!track || busy) return;
      stop();
      file.value = '';
      busy = true;
      refresh();
      let error;
      try {
        length = await score.load(track);
        cue.mode = 'local';
        cue.name = track.name;
        cue.offset = preset();
        waveform = excerpt() ? [...rain.slice(0, 30), ...score.peaks(130)] : score.peaks(160);
      } catch (err) {
        error = err.message?.startsWith('请选择') ? err.message : '无法读取这份音频，请换用 MP3 或 WAV 文件。';
      } finally {
        busy = false;
        refresh?.(error);
      }
    };
    refresh = (error) => {
      const local = cue.mode === 'local', presetSong = cue.mode === 'song';
      for (const mode of ['song','rain']) {
        el(mode).setAttribute('aria-pressed',cue.mode===mode);
        el(mode).disabled=busy;
      }
      el('track').textContent = el('track').title = cue.name;
      el('clear').hidden = !local;
      el('adjust').hidden = limit() === 0;
      range.max = limit();
      range.disabled = busy || limit() === 0;
      el('window').style.width = 100 * (full() ? 13 / length : excerpt() || presetSong ? 13 / 16 : 1) + '%';
      el('intro').style.width = 100 * (full() ? 3 / length : excerpt() || presetSong ? 3 / 16 : 0) + '%';
      document.querySelector('.mr-wave path').setAttribute('d', waveform.map((v, i) => {
        const h = Math.max(1, v * 45);
        return 'M' + (i * 3 + 1.5) + ' ' + (50 - h) + 'v' + (2 * h);
      }).join(''));
      for (const id of ['listen', 'choose', 'clear', 'reset']) el(id).disabled = busy;
      el('state').textContent = error || (busy ? '正在读取音频…' :
        presetSong ? '先听三秒雷雨。红色区域从歌曲 02:07 开始，试听和短片使用同一条音轨。' :
        !local ? '只播放轻雨和两次远雷。' :
        full() ? '前奏固定为开头 3 秒。拖动波形可微调后 13 秒的起点。' :
        excerpt() ? '已在原声前补入 3 秒合成雨声。' : '已从头选取 16 秒，不加其他音效。');
      adjust(cue.offset);
    };
    refresh();
  };
})();
