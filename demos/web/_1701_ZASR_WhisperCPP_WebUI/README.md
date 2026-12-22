# 1701 — zASR-WhisperCPP WebUI and Mobile Web Demo

`index.html` plus a small Python standard-library server serve a responsive speech recognition page. A desktop browser or a phone on the same Wi-Fi/LAN can open the page, upload audio, or run the bundled Mandarin Chinese sample.

The WebUI reaches the Python ASR service through the LingoFuse HTTP Bridge (App `ASR`, endpoint `ipc:asr`, paths under `/ASR/`). There is no model or recognition logic in JavaScript; the page only renders the bridge result.

## Start

```powershell
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_WhisperCPP_WebUI\start_web_demo.ps1 `
  -LabRoot $env:ASR_LAB_ROOT -Python "python.exe" -BridgePort 8082 -WebPort 8092
```

The launcher starts three processes and waits for each health check:

1. `asr_lf_service.py` — LingoFuse service on `ipc:asr` (App `ASR`).
2. `vendor\lingofuse\bridge.py` — LingoFuse HTTP Bridge on `http://127.0.0.1:8082`.
3. `serve_web_demo.py` — static page, upload proxy, and sample proxy on port 8092, bound to `0.0.0.0` so a phone can connect.

Server-side configuration:

- `-LabRoot`: data root containing `envs\whispercpp`, `models\whisper-large-v3-turbo-ggml`, `runtime\whispercpp`, and `out`. Pass your local data root explicitly or set `%ASR_LAB_ROOT%`.
- `-Python`: control Python. Default is the environment Python used to launch the script.
- `-BridgePort`: default 8082.
- `-WebPort`: default 8092.
- `-Host`: WebUI listen address, default `0.0.0.0`.
- `-Stop`: stop the three recorded PIDs.
- `-Restart`: stop existing processes for the same `-LabRoot` and start again.

Process logs under `logs\`: `web_demo_service_stdout.log`, `web_demo_service_stderr.log`, `web_demo_bridge_stdout.log`, `web_demo_bridge_stderr.log`, `web_demo_http_stdout.log`, `web_demo_http_stderr.log`, plus the service log. PID records are stored under `logs\`.

When the script stops the service, it first calls the LingoFuse `asr.shutdown` path through the Bridge, so connected transports close cleanly before the PID fallback is used.

## Open

- Local desktop: `http://127.0.0.1:8092/`
- Phone on the same network: `http://<desktop-lan-ip>:8092/`
- Automatic sample run: `http://127.0.0.1:8092/?demo=zh` (the `cn` alias is also accepted)

On Windows, find the desktop LAN IP with `ipconfig` and use the IPv4 address of the active Wi-Fi or Ethernet adapter. If the phone cannot connect, allow inbound TCP 8092 in Windows Firewall for the current network or run `start_web_demo.ps1 -Host 0.0.0.0` (the default).

## Page features

- Upload or drag-and-drop audio: `.wav`, `.mp3`, `.flac`, `.m4a`, `.ogg`, `.opus`, `.aac`, `.wma`, `.webm`; limit 128 MB. WAV, MP3, FLAC, and OGG are decoded by whisper.cpp.
- Load the single bundled Mandarin sample `samples\zh.mp3` with one click.
- Model selector: `whisper-large-v3-turbo-ggml · CPU f16`.
- Language selector: `Auto`, `Chinese (Mandarin)`, `English`, `Japanese`, `Korean`, and `Cantonese` (`auto`, `zh`, `en`, `ja`, `ko`, `yue`). The API accepts the full 101-value list.
- Result card: transcript, language tag, compute device `CPU`, compute type `F16`, segment count, mean token confidence, audio length, processing time, RTF, model tag, and Copy/Download TXT buttons.
- Status line and error area report upload, bridge, and transcription errors in plain text.
- Responsive layout: two-column desktop layout switches to a single-column mobile layout with larger tap targets.
- Whisper produces its own punctuation; there is no separate ITN stage. `itn` stays false and `use_itn` is sent only for API compatibility.

## API used

- `/`: GET. Serve the single-page WebUI. Query `?demo=zh` (or `?demo=cn`) auto-runs the bundled sample. `/index.html` serves the same page.
- `/api/health`: GET. Check the bridge and upload directory through `asr.ping`.
- `/api/sample`: POST. JSON body `{"name": "zh.mp3", "language": "zh", "use_itn": true, "model": "whisper-large-v3-turbo-ggml"}`. Transcribes the bundled sample; only `zh.mp3` is valid in this release.
- `/api/transcribe`: POST. Raw audio bytes in the body; `X-Filename` header supplies a display name; optional query `language`, `use_itn`, `model`. Server saves under `<out_dir>/uploads` and forwards to `asr.transcribe`.

## Direct Bridge call (optional)

```powershell
$body = '{"name":"zh.mp3","language":"zh","use_itn":true,"model":"whisper-large-v3-turbo-ggml"}'
Invoke-RestMethod -Uri 'http://127.0.0.1:8092/api/sample' -Method Post `
  -ContentType 'application/json; charset=utf-8' -Body $body -TimeoutSec 240
```

To call the Bridge directly:

```powershell
$req = '{"audio_path":"samples\\zh.mp3","language":"zh","use_itn":true,"model":"whisper-large-v3-turbo-ggml"}'
Invoke-RestMethod -Uri 'http://127.0.0.1:8082/ASR/asr.transcribe' -Method Post `
  -ContentType 'application/json; charset=utf-8' -Body $req -TimeoutSec 240
```

## Verified results and screenshots

Recorded on CPU with compute type `f16`, through the LingoFuse HTTP Bridge, using the bundled `zh.mp3` (5.62-second Mandarin clip):

- Desktop layout: transcript `开放时间早上九点至下午五点`, 10.5 seconds processing, RTF 1.876, device CPU, compute type F16, language `Zh`, one segment, mean token confidence 93.1%. Screenshot `demos/screenshots/1701_webui_desktop.jpg` (1440x900).
- Mobile layout: same transcript and response metrics, 10.5 seconds processing, RTF 1.876, device CPU, compute type F16, language `Zh`, one segment, mean token confidence 93.1%. Screenshot `demos/screenshots/1701_webui_mobile.jpg` (500x1525).
- `language_probability` is not available when `language=zh` is forced because whisper-cli reports null; the service normalizes it to 0.0. `itn` is reported as off because whisper.cpp has no separate ITN stage.

## Stop

```powershell
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_WhisperCPP_WebUI\start_web_demo.ps1 -Stop
```

Stopping the WebUI also stops the ASR service and Bridge processes recorded in `logs\`. The page is local-network only; do not expose port 8092 directly to the public internet without an authenticated reverse proxy.

## Troubleshooting

- If the page reports bridge unavailable, check `logs\web_demo_bridge_stdout.log` / `web_demo_bridge_stderr.log` and confirm port 8082 is listening.
- If a phone cannot load the page, check the desktop firewall and confirm both devices are on the same network; use the LAN IP, not `127.0.0.1`.
- If recognition is slow, remember that every request launches a fresh `whisper-cli` process and loads the 1.6 GB f16 model; about 10 seconds for the 5.62-second clip is expected on the validation CPU.
- If the service reports runtime missing, confirm `whisper-cli.exe` and its DLLs are in `<ASR_LAB_ROOT>\runtime\whispercpp\`.
- If desktop and mobile evidence files are captured from a live server, remember that `/api/transcribe` writes uploaded files under `<out_dir>/uploads` and raw responses include absolute local paths. Sanitize before publishing evidence.