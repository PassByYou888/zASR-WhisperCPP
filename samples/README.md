# Samples

This directory contains the built-in Mandarin Chinese sample used by the CLI, WebUI, and batch demos:

- `zh.mp3`: 44,973 bytes, 5.622 seconds, 48 kHz mono MP3. Mandarin Chinese speech saying the opening hours sentence. The bundled `whisper-large-v3-turbo-ggml` backend transcribes it as `开放时间早上九点至下午五点` with `language=zh`. Mean token confidence is 0.9307 in the selftest; Whisper generates punctuation as needed, though this short clip contains none.

Only one sample is shipped because this repository ships one model backend. Uploaded or custom audio files are accepted by the WebUI and batch demos as described in `docs/DEMOS.md`.