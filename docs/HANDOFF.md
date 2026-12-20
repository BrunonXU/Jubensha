# 项目交接

更新于 2026-12-20。先看[用户创意与讨论](IDEAS.md)和[工作约定](../AGENTS.md)。本仓库对应本机项目目录 `MistRadio`，克隆后根目录就是项目根，目录名可以不同。

## 当前进度

**先讨论，再决定是否出下一条样片。** 用户已经否决《第六声》的编号纸偶造型，对上版大量推近照片和过白曝光也有明确反对意见。保留听觉视角、雨天旧宅、真实门窗和光影运动的试验价值。没有定稿，也没有整片正式渲染授权。

当前有两条不同的网页方向。根目录已有的 [雨夜停播](../index.html) 是约五分钟的原创电脑单人推理。与《头颅们的失眠夜》相关的人物、事件、时间关系解析页仍在讨论，尚未实现。已有私人复盘页没有进入公开版本。不要把短案虚构人物或旧提案的新增动作混进原作事实。

**下一位接手时**

1. 先确认最新用户反馈，读最近提交、本文和 [IDEAS](IDEAS.md)。当前先定可识别的瞬间以及观众第二次见到同一线索时能推断什么。
2. 对外部材料分别注明可核实的原作信息、玩家记忆和改编设想。玩家体验有明显分歧。个人笔记和讨论原文留在本地，不逐字公开。研究阶段不要代用户登录、发帖或传素材。
3. 可以并行讨论视觉分镜和电脑端信息结构。对齐一个段落再提出十几秒试验。不要追加手机适配、给旧造型继续细化或直接启动整片渲染。
4. 交付前把核心反馈、取舍与未决问题补进文档，核对 Git 远端，再按下方同步。讨论本身产生有效决定时也应记录。

## 场景与入口

| 内容 | 可接手文件 | 关键限制 |
| --- | --- | --- |
| 《雨夜停播》 | [网页](../index.html) · [流程](../radio.js) · [声音](../audio.js) · [配乐面板](../music.js) | 公开版使用网页合成雨声和轻量无声视频，可选择本地音频 |
| 《等雨停》16 秒 | [庭院工程](../film/rain.portable.blend) · [场景](../film/stage.py) · [渲染](../film/render.py) | 初期技术例。纸鹤已退出新片美术。独立 OpenGL 后期与 F12 有差异 |
| 旧分镜预演 | [Memory](../film-study/Memory-01.portable.blend) · [五组分镜](../film-study/boards/) · [图像参考](../film-study/plates/) | 旧提案含改编与剧透。分镜图用于构图参考 |
| 院子与秋千 | [Yard](../film-study/Yard-16s.portable.blend) · [建景](../film-study/yard_scene.py) · [合成](../film-study/yard_preview.py) | 阴雨纪实风格基准，包含平面素材 |
| 递茶 | [Tea](../film-study/Tea-03.portable.blend) · [动作](../film-study/tea_take.py) · [拟音](../film-study/foley/tea.py) | 杯子和运镜为三维，手与桌面有图像素材。贴图保留相对路径 |
| 《留门》粗剪与夜雨版 | [室内工程](../film-study/nocturne/Interior-03.portable.blend) · [早期剪辑](../film-study/picture_lock.py) · [夜雨版剪辑](../film-study/nocturne/reel.py) · [字幕](../film-study/留门-完整粗剪.srt) | 约 108 秒，24 fps。带原录音的粗剪只在本机。旧文稿中的视频和原工程链接指向工作机 |
| 巫弥馆长廊 | [轻量预览](../film-study/night/hall-preview.mp4) · [几何](../film-study/night/hall_scene.py) · [运镜](../film-study/night/preview.py) | ModernGL 实时几何，240 帧，切点为第 162 帧，首帧从 0 计。无声 |
| 《第六声》历史试验 | [Six](../film-study/six/Six-03.portable.blend) · [构建](../film-study/six/build.py) · [运镜与渲染](../film-study/six/preview.py) · [拟音](../film-study/foley/six.py) | 20 秒，480 帧。旧版造型已否决。只复用合适的技术或声音 |

## 复现与检查

- **无需安装的部分**是浏览原始分镜、打开网页和播放两段静音预览。新克隆不会包含私用的 `studio/sound/cue.js`。网页在缺少它时改用雨声，私用复盘入口改为长廊小样。想听自己选的音乐可以打开「配乐」。
- **拟音**可用 Python 3.12 和 NumPy。根目录执行 `python -B film-study/foley/six.py` 重建 20 秒拟音，再用 `python -B film-study/foley/six.py --check` 验证。公共函数在同目录 `foley.py`。输出 WAV 均为本机衍生品。此单轨没有配乐、雨声或对白。
- **Blender** 4.3 可直接打开同目录的 `*.portable.blend`，请保留贴图目录。脚本和资产分开管理。工作机用 Windows、Python 3.11、bpy 4.3.0、NumPy 1.26.4 和 zstandard。工程内解释器是 `output/film/py311/python.exe`，其模块路径含 `output/bpytools`。新机器须自行建立对应环境，运行时和 GPU 驱动未进仓库。工作机原件不会被可迁移副本覆盖。
- **资产与检查**看 [catalog](../studio/catalog.json) 和 [预算](../pipeline/budget.json)。在有上述环境的 Windows 中运行 `studio.cmd test`。首次使用新机器先运行 `studio.cmd doctor`、`studio.cmd sample`。随后用 `studio.cmd check --scene film-study/six/Six-03.portable.blend` 检查指定的副本。纯 Git 版本自动使用公开资产清单。新项目先抽查一帧，之后每批最多三帧。重任务必须持有 `studio/.worker.lock`。
- **历史制作脚本**分属不同试验。实时预览通常需要 Python 3.12、NumPy、Pillow、ModernGL 5.13、glcontext、FFmpeg 与支持相应功能的 GPU。部分脚本还引用 Windows 字体、NVENC、`output/film/renderlibs`、`output/tools/imageio_ffmpeg/binaries`。本地工作缓存含 `.npy`、`.npz` 和中间音画，未打包。运行旧构建脚本前先读其输入和输出路径，防止覆盖现有试验。
- **回归**在有 Playwright 和 Chrome 的环境执行 `node pipeline/test_desktop.cjs`。它会按实际素材区分工作机和公开目录。Node 与 FFmpeg 可用时，`node film/mix.cjs --rain` 可把网页预览和合成雨声合片。带私用录音的检查仅在原工作机运行。

## 每轮同步

用户指定 [BrunonXU/Jubensha](https://github.com/BrunonXU/Jubensha) 的 `main`。按实际测试结果记录进展。逐项暂存本次审核过的文件，再执行以下检查。

```shell
git status --short --branch
git remote -v
git diff --cached --stat
git diff --cached --check
python -B pipeline/check_publish.py
```

检查脚本只读暂存区，拒绝私人清单中的文件、音频、大视频、工作原件及部分常见凭据。当前两份无声预览各限 5 MiB，普通文件按 12 MiB 检查。这是仓库的保守默认值，经过审查的新增素材可以调整规则。不能只靠脚本判断版权与隐私。

通过检查后写清本轮意图并提交，运行 `git push origin main`。用 `git rev-parse HEAD` 对照 `git ls-remote origin refs/heads/main`，确认一致后再报告成功。禁止强推。遇到由沙盒与桌面账户不同导致的所有者提示，先核实目录确实是这份工程，只给本次 Git 命令指定该目录的 `safe.directory`，避免修改全局信任列表。
