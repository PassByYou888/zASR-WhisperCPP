# zASR-WhisperCPP

> **Z 系开源项目导航**：本项目属于 Z 系开源生态。项目入口 [zpascal.net/capability/asr-whispercpp.html](https://zpascal.net/capability/asr-whispercpp.html) · 能力与下载总览 [zpascal.net](https://zpascal.net/) · 桌面工作台 [Z-Studio](https://zpascal.net/zstudio.html) · 开源主页 [GitHub @PassByYou888](https://github.com/PassByYou888) · 问题反馈 [Issues](https://github.com/PassByYou888/zASR-WhisperCPP/issues)

> 中文版：[README.md](README.md) | English version: [README_en.md](README_en.md)

**单后端独立语音识别（ASR）项目：通过 `whisper.cpp` 运行 Whisper large-v3-turbo GGML f16，封装为 LingoFuse 服务，并附带 Pascal 客户端与 CLI 演示、自适应 WebUI 与移动端网页演示、音频文件批量转写演示。**

zASR-WhisperCPP 是 zASR 系列中的 `whisper.cpp` 成员。每个 ASR 后端都独立发布为一个仓库，每个仓库只从本地权重离线加载一个模型后端。命名规则严格：`zTTS-<backend>` 只用于语音合成，`zASR-<backend>` 只用于语音识别。

本仓库只包含一个后端 `whisper-large-v3-turbo-ggml`：由 `whisper.cpp` 命令行运行时执行的 Whisper large-v3-turbo GGML f16 转换版。权重不提交到 Git，而是另行从 ModelScope 镜像 `PassByYou888/whisper-large-v3-turbo-ggml` 下载。模型是多语言的：列出 `auto` 加 100 个语言代码（共 101 个可接受值），包括 `zh`、`en`、`ja`、`ko` 与 `yue`。演示默认使用的语言提示为 `zh`。

## 亮点

- **单模型 Python 服务**：`asr_lf_service.py` 在端点 `ipc:asr` 上暴露 LingoFuse App `ASR`，只注册一个模型 `whisper-large-v3-turbo-ggml`。适配器在 `src/zasr/workers/whisper_cpp.py`。
- **离线 whisper.cpp 推理**：每次转写都会启动 `<data-root>/runtime/whispercpp/` 中的 `whisper-cli.exe`，参数为 `-m`、`-f`、`-l`、`-t 16`、`-bs 5`、`-bo 5`、`-ojf`、`-np`、`-nt`，然后解析其 JSON 输出。转写过程中不访问网络。
- **CPU f16、16 线程**：`whisper.cpp` 1.9.6-dev 在 CPU 上以 GGML f16 权重运行（`device=cpu`、`compute_type=f16`）。不需要安装 PyTorch 或 CUDA。
- **内置音频解码**：whisper.cpp 的 miniaudio 后端直接解码 WAV、MP3、FLAC 与 OGG，因此 worker 只需 Python 标准库即可调用运行时。`soundfile` 仅用于可选的时长元数据。
- **Token 置信度与分段时间戳**：`confidence` 是非特殊 Whisper token 的平均概率，保留四位小数（随附中文片段为 0.9307）。`segments` 包含起止时间与文本。本次发布不暴露逐词时间戳。
- **自带标点，无独立 ITN 阶段**：Whisper 自己生成标点与大小写，没有单独的逆文本归一化阶段，因此 `use_itn` 仅为 API 兼容而接受；响应报告 `itn: false` 并回显 `requested_itn`。
- **无情感或事件标签**：`emotion` 与 `event` 为空字符串，`tags` 为空列表，与其他 zASR 后端保持相同的响应结构。
- **独立模型下载器**：`scripts/download_models.py` 从 ModelScope 下载单个 1.6 GB 的 GGML 权重文件，支持断点续传，校验精确字节数，并在 `--check --hash` 时校验 SHA-256。
- **Pascal 客户端与 CLI 演示（1700）**：`clients/pascal/` 包含共享的 ASR 客户端单元；`demos/pascal/_1700_ZASR_WhisperCPP_CLI/zasr_demo_cli.lpr` 是单后端 10 项自检，可用 FPC 3.2.2 构建，并按 Delphi 兼容方式编写。
- **自适应 WebUI 与移动端网页演示（1701）**：在桌面或手机浏览器上传音频片段或使用内置中文样例。请求经 LingoFuse HTTP Bridge（`POST /ASR/asr.transcribe`）转发到常驻的 `ipc:asr` 服务。
- **音频文件批量演示（1702）**：转写单个文件或整个文件夹，写出 `batch_report.json` 与 `batch_report.md`。
- **原生提示透传**：`asr.transcribe` 接受可选的 `context`（最多 2000 字符，别名 `prompt`）与 `hotwords`（最多 500 字符或字符串数组）。两者任一非空时，worker 会给 `whisper-cli.exe` 追加 `--prompt <text>`，其中 `context` 优先于 `hotwords`。响应回显 `requested_context`、`requested_context_chars` 与 `requested_hotwords`。
- **每次调用重新加载模型**：每次 `asr.transcribe` 都会启动全新的 `whisper-cli` 进程并从本地磁盘加载 f16 模型。随附的 5.6 秒片段在验证用 CPU 上推理约 9.7 至 10.5 秒，RTF 约 1.7 至 1.9。这是无状态进程隔离（而非常驻内存模型）的代价。

## 本次发布已验证的结果

- **模型校验**：`scripts/download_models.py --check --hash` 报告 `ok: true`、`hash_checked: true`，1/1 文件存在，共 1,624,555,275 字节，`missing: []`、`bad: []`。证据：`source-data/demo/model_check_20261223.json`。
- **CPU 上用中文样例的单次服务自检**：`ok: true`；5.622 秒片段在新进程上用 10.141 秒得到 `开放时间早上九点至下午五点`（RTF 1.8039，设备 `cpu`，计算类型 `f16`，平均 token 置信度 0.9307，语言 `zh`）。证据：`source-data/demo/selftest_cpu_zh_20261223.json`。
- **Windows x64 CPU 上的 Pascal CLI**：`RESULT: 10/10 PASS`，退出码 0。中文样例在 9.75 秒内转写完成（RTF 1.734，设备 `cpu`，`lang=zh`，`compute_type=f16`）。证据：`source-data/demo/_1700_ZASR_WhisperCPP_CLI_result_cpu.json` 与 `_1700_ZASR_WhisperCPP_CLI_run_cpu.log`。
- **CPU 上经 HTTP Bridge 的 WebUI**：内置中文样例在桌面与移动端布局中均在 10.5 秒内完成处理（RTF 1.876，平均 token 置信度 93.1%）。两者都返回 `开放时间早上九点至下午五点`。截图见本 README 末尾。
- **CPU 上的文件批量演示**：1/1 文件成功（`zh.mp3`）；5.62 秒音频用了 10.52 秒推理（RTF 1.871，实际耗时 11.30 秒）。证据：`source-data/demo/batch_cpu_20261223.json`、`.md` 与 `.log`。

## CPU 与 GPU

- **CPU**：已验证的路径。运行时是 `whisper.cpp` 1.9.6-dev（提交 `45acbbae461c975622bdb6093176b6ddabd1b9ff`）的 `whisper-cli.exe`，用 CMake 与 Visual Studio 2022 为 Windows x64 构建。权重为 GGML f16；验证机上推理使用 16 线程、beam size 5。每次调用都会启动全新的 `whisper-cli` 进程加载模型。
- **GPU**：本次发布不支持。`ASR_PROVIDER` 与配置中的 `provider` 不提供 CUDA 路径，且只构建并验证了 CPU 运行时。
- **输出特征**：Whisper 以所请求的语言返回自然的带标点文本，`language` 为 `auto` 时自动检测语言。`raw_text` 保留拼接后的 Whisper 分段文本；`text` 规范化空白，并只移除相邻 CJK 字符之间误加的空格。分段起止时间来自 whisper.cpp 的毫秒偏移。平均置信度由 token 概率计算。

## Python 依赖

本项目把轻量的控制进程与 worker 环境分开。在本后端中 worker 只用 Python 标准库，因为推理由 `whisper-cli.exe` 执行。

1. **控制服务与工具**：`asr_lf_service.py`、`src/zasr/`、`serve_web_demo.py` 与 `transcribe_files.py` 只用 Python 标准库加随仓的 `vendor/lingofuse` Python 绑定。建议 Python 3.10 或更高；本次发布控制进程用的是 Python 3.14.7。
2. **Worker 环境**：`src/zasr/workers/whisper_cpp.py` 运行在 `<data-root>/envs/whispercpp` 中。它没有必需的 PyPI 依赖。验证运行使用 Python 3.12.10。`requirements/model.txt` 只有注释；可选安装 `soundfile` 可读取时长元数据，否则时长来自 whisper.cpp 输出。
3. **HTTP Bridge 与可选下载辅助**：`vendor/lingofuse/bridge.py` 需要 Flask。需要 WebUI 或批量演示时，把 `requirements/service.txt` 安装到控制 Python：其中包含 `flask>=3.0`、`requests>=2.31` 与 `modelscope>=1.20.0`。对下载器而言 `requests` 与 `modelscope` 是可选的，因为它可以回退到标准库 HTTPS。

### 在 Windows 上安装 worker

```powershell
$env:ASR_LAB_ROOT = "<path-to-data-root>"
python -m venv "$env:ASR_LAB_ROOT\envs\whispercpp"
& "$env:ASR_LAB_ROOT\envs\whispercpp\Scripts\python.exe" -m pip install --upgrade pip
& "$env:ASR_LAB_ROOT\envs\whispercpp\Scripts\python.exe" -m pip install -r requirements\model.txt
```

### 在 Linux 或 macOS 上安装 worker

```bash
export ASR_LAB_ROOT="<path-to-data-root>"
python3 -m venv "$ASR_LAB_ROOT/envs/whispercpp"
"$ASR_LAB_ROOT/envs/whispercpp/bin/python" -m pip install --upgrade pip
"$ASR_LAB_ROOT/envs/whispercpp/bin/python" -m pip install -r requirements/model.txt
```

服务从 `config/service.json` 解析 worker 解释器（`${ASR_LAB_ROOT}/envs/whispercpp/Scripts/python.exe`），Windows 路径不存在时回退到 Linux 路径 `${ASR_LAB_ROOT}/envs/whispercpp/bin/python`。完整依赖说明与故障排查见 `docs/DEPENDENCIES.md`。

## 运行时与模型准备

- **默认 ModelScope 仓库**：https://www.modelscope.cn/models/PassByYou888/whisper-large-v3-turbo-ggml
- **上游运行时项目**：ggml-org 的 `whisper.cpp`，https://github.com/ggml-org/whisper.cpp （MIT）。
- **模型**：Whisper large-v3-turbo，GGML f16 文件 `ggml-model.bin`，1,624,555,275 字节，SHA-256 `1fc70f774d38eb169993ac391eea357ef47c88757ef72ee5943879b7e8e2bc69`。
- **下载位置**：`<data-root>/models/whisper-large-v3-turbo-ggml/`。权重绝不提交到 Git。
- **运行时位置**：`<data-root>/runtime/whispercpp/`，内含 `whisper-cli.exe`、`whisper.dll`、`ggml.dll`、`ggml-base.dll` 与 `ggml-cpu.dll`。运行时二进制绝不提交到 Git。请用 CMake 从 whisper.cpp 源码构建（`-DCMAKE_BUILD_TYPE=Release`，目标 `whisper-cli`），并把 5 个文件复制到该文件夹。Python 服务与 Pascal 演示使用的 LingoFuse DLL 是另外一套，放在 `deploy/`。

```powershell
$env:ASR_LAB_ROOT = "<path-to-data-root>"
python scripts\download_models.py                  # 优先 ModelScope，失败回退 HTTPS
python scripts\download_models.py --check --hash   # 仅校验本地大小与 SHA-256
python scripts\download_models.py --target "<model-dir>" --check --hash
```

预期校验输出：`ok: true`、`hash_checked: true`，该文件 `ok: true`，`total_bytes` 等于 1624555275，`missing` 与 `bad` 列表为空。下载器会跳过完整文件、通过 `.part` 文件续传，并校验精确大小与 SHA-256。见 `docs/MODELS.md`。

## 快速开始（Windows x64）

### 1. 准备数据根目录、模型与运行时

```powershell
cd <repository>
$env:ASR_LAB_ROOT = (Join-Path (Get-Location) 'data')
python scripts\download_models.py --check --hash
```

如果校验失败，去掉 `--check` 运行 `python scripts\download_models.py`。数据根目录包含四个子文件夹：`envs\whispercpp`（worker 解释器）、`models\whisper-large-v3-turbo-ggml`（权重）、`runtime\whispercpp`（whisper.cpp 二进制）与 `out`（服务临时输出）。

### 2. 安装 worker 与 bridge 依赖

```powershell
python -m venv "$env:ASR_LAB_ROOT\envs\whispercpp"
& "$env:ASR_LAB_ROOT\envs\whispercpp\Scripts\python.exe" -m pip install -r requirements\model.txt
python -m pip install -r requirements\service.txt
```

### 3. 运行单次自检

```powershell
python -X utf8 asr_lf_service.py --selftest --audio samples\zh.mp3 --language zh
```

或者使用辅助脚本：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_selftest.ps1 -LabRoot $env:ASR_LAB_ROOT -Audio samples\zh.mp3 -Language zh
```

运行成功会打印带 `"ok": true` 与转写文本 `开放时间早上九点至下午五点` 的 JSON。由于 whisper-cli 每次请求都要加载模型，较慢的机器每次调用请预留最多 300 秒。

### 4. 启动常驻服务

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start_service.ps1 -LabRoot $env:ASR_LAB_ROOT
powershell -ExecutionPolicy Bypass -File scripts\start_service.ps1 -Stop
```

如果 LingoFuse 原生 DLL 不在 `deploy\` 中，先运行 `scripts\fetch_runtime.ps1 -Source "<lingofuse>\Binary"`。原生 DLL 与可执行文件不存入 Git。

### 5. 构建并运行 Pascal CLI 演示

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_pascal_demo.ps1 `
  -Fpc "<path-to-fpc.exe>" `
  -ZCoreDir "<path-to-Z.Core.pas-folder>" `
  -LingoFusePascalDir "<path-to-lingofuse-import-folder>"
.\demos\pascal\Binary\_1700_ZASR_WhisperCPP_CLI.exe --auto
```

构建会把 `deploy\` 中的 4 个 LingoFuse 运行时 DLL 复制到可执行文件旁边。`--auto` 会启动服务、执行 10 项检查并停止服务。加 `--keep-service` 可保留常驻服务。用 `--transcribe --audio=<path> --language=<code>` 做单次自定义转写。运行 `--help` 或查看 `docs/DEMOS.md` 了解全部选项。

### 6. 运行 WebUI 与移动端网页演示

```powershell
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_WhisperCPP_WebUI\start_web_demo.ps1
# 本机：http://127.0.0.1:8092/     同一局域网手机：http://<host-ip>:8092/
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_WhisperCPP_WebUI\start_web_demo.ps1 -Stop
```

脚本启动三个组件：`ipc:asr` 上的 `asr_lf_service.py`、`127.0.0.1:8082` 上的 LingoFuse HTTP Bridge、端口 8092 上的 WebUI 代理。打开 `/?demo=zh` 会自动选中并运行内置中文样例。语言选择器提供 `auto`、`zh`、`en`、`ja`、`ko` 与 `yue`；模型选择器只提供单一后端 `whisper-large-v3-turbo-ggml`（CPU f16）。

### 7. 运行音频文件批量演示

```powershell
python -X utf8 demos\file_batch\_1702_ZASR_WhisperCPP_FileReader\transcribe_files.py --input samples --out-dir out_batch --language zh --model whisper-large-v3-turbo-ggml
```

批量演示需要 `127.0.0.1:8082` 上的 HTTP Bridge（由 WebUI 脚本启动），也可用 `--bridge` 指定地址。它接受单个音频文件或文件夹，并写出 JSON 报告与 Markdown 报告。

## 快速开始（Linux / macOS）

Python 服务、worker、下载器、WebUI 代理与批量客户端都是可移植的。随附 shell 辅助脚本：

```bash
export ASR_LAB_ROOT="$HOME/asr-lab"
python3 scripts/download_models.py
# 先在 $ASR_LAB_ROOT/envs/whispercpp 创建 worker 环境。
# 为本地平台构建 whisper-cli，并把它及其共享库放入 $ASR_LAB_ROOT/runtime/whispercpp。
# 先把 liblingofuse.so 及其依赖库复制到 deploy/。
bash scripts/run_selftest.sh --audio samples/zh.mp3 --language zh
bash scripts/start_service.sh
bash demos/web/_1701_ZASR_WhisperCPP_WebUI/start_web_demo.sh
bash demos/web/_1701_ZASR_WhisperCPP_WebUI/start_web_demo.sh --stop
```

本次发布未验证 Linux 与 macOS 的运行时行为。确切测试范围见 `PLATFORM_COMPATIBILITY.md`。

## 架构

```mermaid
flowchart LR
  P["Pascal CLI 1700"] -->|"LingoFuse ipc:asr (App ASR)"| S["asr_lf_service.py (Python 控制进程)"]
  W["WebUI 1701 (桌面 / 手机浏览器)"] --> H["serve_web_demo.py :8092"]
  F["文件批量 1702 (transcribe_files.py)"] -->|"POST /ASR/asr.transcribe"| B["LingoFuse HTTP Bridge :8082"]
  H -->|"POST /ASR/asr.transcribe"| B
  B --> S
  S --> C["worker whisper_cpp.py (纯标准库 Python；每次调用启动 whisper-cli.exe，CPU f16，16 线程)"]
  C --> D["models/whisper-large-v3-turbo-ggml/ggml-model.bin (1.62 GB GGML f16)"]
  C --> O["UTF-8 JSON 转写结果、检测/请求的语言、token 置信度、分段、RTF"]
```

## 仓库结构

- `asr_lf_service.py`：服务入口（`--info`、`--models`、`--selftest --audio`、常驻服务）。
- `src/zasr/`：服务配置、协议、worker 管理、LingoFuse 传输，以及唯一的 worker `workers/whisper_cpp.py`。
- `config/service.json`：`whisper-large-v3-turbo-ggml` 的服务配置；`device` 为 `cpu`，`compute_type` 为 `f16`，`threads` 为 16，语言列表有 101 个可接受值。
- `scripts/download_models.py`：模型下载器与校验器。
- `requirements/model.txt`：worker 需求（只有注释，无必需包）。`requirements/service.txt`：HTTP Bridge 与可选下载辅助。
- `vendor/lingofuse/`：随仓的 LingoFuse Python 绑定与 HTTP Bridge（MIT）。
- `clients/pascal/`：Pascal 客户端单元（`ASR.Types.pas`、`ASR.Json.pas`、`ASR.Protocol.pas`、`ASR.Client.pas`、`ASR.Service.Manager.pas`、`ASR.ShellRunner.pas` 及 LingoFuse 绑定）。`ASR.ShellRunner.pas` 是兼容 FPC 的本地副本，修正了 UTF-8 到 UTF-16 的命令行转换。
- `demos/pascal/_1700_ZASR_WhisperCPP_CLI/`：Pascal CLI 演示源码；构建产物输出到 `demos/pascal/Binary/`，被 Git 忽略。
- `demos/web/_1701_ZASR_WhisperCPP_WebUI/`：自适应 WebUI 与移动端网页演示（`index.html`、`serve_web_demo.py`、Windows 与 Unix 启动脚本）。
- `demos/file_batch/_1702_ZASR_WhisperCPP_FileReader/`：音频文件批量转写演示（`transcribe_files.py`）。
- `demos/screenshots/`：真实运行的 JPG 截图，嵌在本 README 末尾。
- `samples/`：内置中文音频样例（`zh.mp3`）。
- `source-data/demo/`：CPU 检查、批量报告与模型校验的脱敏真实运行证据。
- `scripts/`：模型下载、运行时获取、服务启动、自检、Pascal 构建与 Unix shell 辅助脚本。
- `docs/`：依赖、模型、演示、构建/运行与 API 文档。
- `LICENSES/`、`THIRD_PARTY_NOTICES.md`、`LICENSE`：许可与第三方声明。

## 服务行为与限制

- **LingoFuse API**：`asr.info`、`asr.health`、`asr.list_models`、`asr.list_languages`、`asr.transcribe`、`asr.ping`、`asr.bye`、`asr.shutdown`。完整请求与响应字段见 `docs/API.md`。
- **支持的音频**：whisper.cpp 用内置 miniaudio 后端解码 WAV、MP3、FLAC 与 OGG。控制服务接受常见扩展名（`.wav`、`.mp3`、`.flac`、`.m4a`、`.ogg`、`.opus`、`.aac`、`.wma`、`.webm`），但 miniaudio 不支持的容器可能在推理时失败。WAV/MP3/FLAC 是最稳妥的输入。
- **音频大小**：服务接受最大 256 MB 的文件；WebUI 上传代理接受最大 128 MB。
- **长音频**：whisper.cpp 通过分块与 beam search 处理整段音频。在这台仅 CPU 的验证机上，随附的 5.6 秒片段约需 10 秒，RTF 大于 1。交互演示请保持片段较短（几十秒以内）。
- **语言**：`auto` 让 Whisper 自动检测语言。传入具体代码（`zh`、`en`、`ja`、`ko`、`yue` 等共 101 个）会强制该语言。未知代码返回 `LANGUAGE_UNSUPPORTED`。强制具体语言时，whisper-cli 的 JSON 报告 `language_probability: null`，服务会归一化为 `0.0`。
- **文本风格与 ITN**：Whisper 输出带标点、带大小写的文本。`raw_text` 是拼接后的 Whisper 分段文本；`text` 规范化空白，并只移除相邻 CJK 字符之间误加的空格。没有单独的 ITN 阶段；`use_itn` 为兼容而接受，`itn` 为 `false`，`requested_itn` 回显调用方传入的值。
- **上下文提示**：`context`（或 `prompt`）与 `hotwords` 由 worker 裁剪并限长；非空值会传给 `whisper-cli --prompt`。
- **置信度与计时**：`confidence` 是非特殊 Whisper token 的平均 `p` 值，保留四位小数（随附片段为 0.9307）。`segments` 携带以秒为单位的起止时间（来自 whisper.cpp 的毫秒偏移）、规范化后的 `text` 与 `raw_text`。不暴露逐词时间。`language_probability` 在可获得时报告其概率，否则为 `0.0`。
- **情感与事件字段**：Whisper 不报告语音情感或音频事件标签。`emotion` 与 `event` 为空字符串，`tags` 为 `[]`。
- **网络**：安装权重与运行时后转写完全离线。下载器与 WebUI 服务器只在 localhost 上监听，除非用户为了手机演示把 WebUI 开放到局域网。

## 文档

- `docs/DEPENDENCIES.md`：Python 版本、whisper.cpp 运行时、CPU 配置与故障排查。
- `docs/MODELS.md`：模型仓库、文件大小、校验和、下载、校验与许可。
- `docs/DEMOS.md`：演示 1700、1701、1702 的启动与验证。
- `docs/BUILD_AND_RUN.md`：构建 whisper.cpp、启动服务与编译 Pascal 演示。
- `docs/API.md`：LingoFuse API、错误码以及 HTTP Bridge / WebUI 路由。
- `PLATFORM_COMPATIBILITY.md`：已验证的平台与编译器范围。
- `demos/pascal/LEDGER.md`：演示编号与归属台账。

## 许可

- 本仓库原创代码与文档：Apache-2.0，见 `LICENSE`。
- 第三方依赖与模型条款：见 `THIRD_PARTY_NOTICES.md` 与 `LICENSES/`。
- 模型权重：Whisper large-v3-turbo 为 MIT（OpenAI）；GGML 转换版按同样的 MIT 条款分发。`whisper.cpp`：MIT；LingoFuse：MIT；Flask：BSD-3-Clause。见 `LICENSES/whisper.cpp-MIT.txt` 与 `LICENSES/whisper-large-v3-turbo-MIT.txt`。

## 演示截图

### 1700 · Pascal CLI 自检（`10/10 PASS`，CPU f16）

![Pascal CLI 10/10 全部通过](demos/screenshots/1700_pascal_cli.jpg)

### 1701 · WebUI 桌面端（LingoFuse HTTP Bridge 转发至 ipc:asr，CPU f16）

![WebUI 桌面端](demos/screenshots/1701_webui_desktop.jpg)

### 1701 · WebUI 窄屏 / 移动端布局

![WebUI 移动端](demos/screenshots/1701_webui_mobile.jpg)

### 1702 · 音频文件批量转写演示（1/1 个中文文件，CPU f16）

![文件批量演示](demos/screenshots/1702_file_batch.jpg)

## 授权与法律风险自评清单

> 本清单为工程自评，不构成法律意见，也不构成权利无瑕疵担保；使用或分发前请阅读根 `LICENSE`、`THIRD_PARTY_NOTICES.md` 与 `LICENSES/`。

- **根许可**：Apache-2.0（见根目录 `LICENSE`）；第三方组件保留其原许可。
- **源码再分发**：保留根 `LICENSE`、版权声明、源文件头归属与第三方许可提示；修改第三方文件须保留原声明并注明修改。
- **二进制与模型分发**：随包附带本仓库的许可与第三方声明；若 Release 附件包含第三方库/模型，按上游要求附带其许可全文与归属。
- **商业/闭源分发**：逐项核对根许可与每个第三方许可的署名、源码提供、专利与再分发义务。
- **专利与标准**：如涉及编解码、算法、模型或行业标准，仓库许可不授予专利许可，商业分发前自行做 FTO/专利评估。
- **无担保**：软件按“现状”提供，不附带适销性、特定用途适用性或不侵权担保，使用风险自担。
- **结论**：如不能接受上述任一残余风险，请先替换相关组件、取得授权或停止使用/分发。

<!-- ZMODELS:START -->
## 可用大模型（ModelScope PassByYou888）

本项目的本地大模型由 [PassByYou888](https://www.modelscope.cn/organization/PassByYou888) 托管在 ModelScope，共 15 个适用模型；每个模型在本项目中的作用、原始发源地（上游）、许可与下载命令见 [MODELS.md](MODELS.md)，网站存档见 [zpascal.net/models.html](https://zpascal.net/models.html)。

适用模型：`campplus-3dspeaker-16k`、`frcrn-ans-cirm-16k`、`emotion2vec-plus-large`、`zipformer-audio-tagging`、`dolphin-cn-dialect-base`、`dolphin-small`、`tele-speech-asr1.0-base`、`seaco-paraformer-large`、`belle-whisper-large-v3-turbo-zh-ct2`、`glm-asr-nano-2512`、`dolphin-cn-dialect-small`、`chinese-wav2vec2-base`、`speech-eres2netv2-sv-zh-cn-16k`、`speech-campplus-speaker-diarization-common`、`tele-speech-asr1.0-large-kespeech`
<!-- ZMODELS:END -->
