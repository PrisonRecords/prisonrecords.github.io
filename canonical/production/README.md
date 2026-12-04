# Editable production source

Stable scene IDs link narration, data points and sources. Each film has a scene-assets.json with actual timing and asset hashes. The script regenerates original cartoon art; the first two lessons use timed character poses and a dollar counter.

Use Python with Pillow for graphics, the existing Kokoro/num2words/soundfile environment for voice, and Qt/PySide6 plus ffmpeg for rendering. Pass your own project paths using --root, --production and --manifest; do not hard-code another person’s machine paths. Voice files are kokoro-v1.0.onnx and voices-v1.0.bin under video/explain. Voices: af_heart (en-us), ef_dora (es), speed1.03.

The output marker prevents writing into an unowned directory. Freeze and hash a new manifest before rendering. Run phases voice, graphics, preview, render, verify; collect receipts after reviewing decoded images. Preserve old release outputs when revising a scene. No stock footage or licensed music is used.

[Series](../README.md) · [Sources](../SOURCES.md)
