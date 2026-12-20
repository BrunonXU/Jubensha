# 项目交接

更新于 2026-12-20。先看[用户创意与讨论](IDEAS.md)和[工作约定](../AGENTS.md)。本仓库对应本机项目目录 `MistRadio`，克隆后根目录就是项目根，目录名可以不同。

## 当前进度

**解析页在工作机上交付，短片另行推进。** 用户已经否决《第六声》的编号纸偶造型，对上版大量推近照片和过白曝光也有明确反对意见。保留听觉视角、雨天旧宅、真实门窗和光影运动的试验价值。没有定稿，也没有整片正式渲染授权。

根目录的 [雨夜停播](../index.html) 是约五分钟的原创电脑单人推理，保留原版。另有独立的全剧透桌面复盘，供玩过原作的人按人物、时间和线索查询。用户已明确取消旧版的防剧透进度与场景热点。不要把短案虚构人物、插图或改编动作当作原作事实。

2026-12-20 的本机验收覆盖人物网、别名搜索、固定侧栏、按时间连续阅读、四类线索、跨栏返回及旧书签。Chrome 和 Edge 均通过离线检查，覆盖九种电脑窗口尺寸。只有工作机保留这套页面、取材记录、截图与验证脚本。接手时在本机的私有工作区找 `insomnia` 目录，先看其中的说明。新克隆不会包含私人解析页，不要将缺少该目录视为构建失败。

**下一位接手时**

1. 先确认最新用户反馈，读最近提交、本文和 [IDEAS](IDEAS.md)。本地复盘下一步以核对人物称谓、事件先后和证据边界为主。
2. 对外部材料分别注明可核实的原作信息、玩家记忆和改编设想。玩家体验有明显分歧。个人笔记和讨论原文留在本地，不逐字公开。研究阶段不要代用户登录、发帖或传素材。
3. 视觉分镜与桌面解析页分开维护。不要追加手机适配、给旧造型继续细化或直接启动长时间整片正式渲染。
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

## 首次移交验收

2026-12-20 已将 150 个文件交给 Git 管理。两个 960×540 的无声预览共约 4.7 MB，逐帧解码得到 384 帧和 240 帧。完整视频留在本机。不同工作副本用以下方式验证过。

- 仅凭 Git 文件打开六个可迁移工程，Blender 4.3 能读到所有引用贴图、场景摄影机与动画。公开版资产检查能解析 25 个文件。
- 电脑端在 1366×768 的 Chrome 下跑完搜证、重开、定时器、解答、片尾视频和重置。公开版及带私用素材的本机版均通过。公开版控制台可能提示可选的 `studio/sound/cue.js` 不存在，实际播放使用合成雨声。切勿为了消除此提示把私用素材提交进去。
- 20 项自动测试通过。另验过公开副本用 FFmpeg 生成合成雨声试听版。未做整片重渲。

## 每轮同步

**仓库采用 Git SHA-256 对象格式。** 新机器直接 `git clone https://github.com/BrunonXU/Jubensha.git`，复用现有仓库时先检查 `git rev-parse --show-object-format` 应返回 `sha256`。提交号为 64 位十六进制。首次建库时默认 SHA-1 仓库与远端不兼容，已用 Git 自带的导出与导入转换，并逐个比对所有文件。以后不要重新初始化本地仓库。

用户指定 [BrunonXU/Jubensha](https://github.com/BrunonXU/Jubensha) 的 `main`。按实际测试结果记录进展。逐项暂存本次审核过的文件，再执行以下检查。

```shell
git status --short --branch
git remote -v
git diff --cached --stat
git diff --cached --check
python -B pipeline/check_publish.py
```

检查脚本只读暂存区，拒绝私人清单中的文件、音频、大视频、工作原件及部分常见凭据。当前两份无声预览各限 5 MiB，普通文件按 12 MiB 检查。这是仓库的保守默认值，经过审查的新增素材可以调整规则。不能只靠脚本判断版权与隐私。

通过检查后写清本轮意图并提交，运行 `git push origin main`。用 `git rev-parse HEAD` 对照 `git ls-remote origin refs/heads/main`，确认一致后再报告成功。禁止强推。

工作机如果提示目录所有者不同，先核实这是本人信任的项目。仅在该目录内使用 PowerShell 的 `git -c "safe.directory=$((Get-Location).Path.Replace('\','/'))" status`，其余命令同理。若 Git 直连超时，可核实系统代理已启用，再按本次命令使用。首次移交未更改全局代理、凭据或 Git 信任列表。
