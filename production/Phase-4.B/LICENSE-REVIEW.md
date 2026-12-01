# License and dependency screening — 2026-12-01
Research snapshot; upstream terms may change. Commercial production remains blocked until exact version, distribution build, dependencies, weights and applicable rights are verified. No legal guarantee.

| Component | Official source | Findings and outstanding obligations |
|---|---|---|
| FFmpeg | https://ffmpeg.org/legal.html ; https://github.com/FFmpeg/FFmpeg/blob/master/LICENSE.md | LGPL/GPL depends on configuration; libx264 GPL affects combined build. Inspect installed -buildconf and -L; no binary redistribution approved. Distinguish output use from software distribution and separate codec patent obligations. |
| OpenCV | https://opencv.org/license/ | Apache 2.0 from 4.5; exact wheel/native codec dependencies pending. |
| Pillow | https://github.com/python-pillow/Pillow/blob/main/LICENSE | Permissive PIL-derived terms; inspect installed version and bundled libraries (FreeType, HarfBuzz, FriBidi if present). |
| Blender | https://www.blender.org/about/license/ | GPL application; review add-ons/assets separately; software GPL does not automatically license original rendered art. |
| Noto fonts | https://github.com/notofonts/noto-fonts | OFL 1.1; pin exact font file, notice, glyph coverage and font hash before use. |
| Wan2.1 | https://github.com/Wan-Video/Wan2.1 ; https://huggingface.co/Wan-AI/Wan2.1-I2V-14B-480P/blob/e967dc1c3708e7506f9c3c57a5b8c16c50cc45dd/README.md | Upstream Apache 2.0 code/model declaration; dependency inventory and exact artifact audit pending. |
| LTX-Video | https://github.com/Lightricks/LTX-Video ; https://huggingface.co/Lightricks/LTX-Video/blob/main/ltx-video-2b-v0.9.license.txt | Code and weights separate; selected weights version custom license. Exact 2B v0.9 license at revision a71a8c466879b8132b109dee93dbd806e69a47e1 limits permitted purpose to academic/research. Reject for this monetized film. Other versions require separate review. |
| Wav2Lip | https://github.com/Rudrabha/Wav2Lip | Public version personal/research/noncommercial; exclude monetized production unless separately licensed. |
| SadTalker | https://github.com/OpenTalker/SadTalker ; https://github.com/OpenTalker/SadTalker/blob/main/LICENSE | Upstream Apache 2.0 with third-party exceptions; audit specific checkpoint, face reconstruction/detection and enhancement dependencies before any use. |
| MuseTalk 1.5 | https://github.com/TMElyralab/MuseTalk ; https://huggingface.co/TMElyralab/MuseTalk/blob/main/NOTICE | MIT code/model declaration, explicit upstream HDTF commercialization caveat. Whisper, VAE, DWPose, S3FD terms require separate review. Block pending resolution. |
| Existing VieNeu-TTS | https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Nano/blob/a239fbfe19ca572f1d5f4316521806ddacc0b279/README.md | Model card Apache 2.0 confirmed; prior approved preset/voice rights evidence remains unchanged. Separate rights-holder audit and exact deployed revision comparison not performed. |

This is dependency screening, NOT a completed transitive software bill of materials. Exact installed binaries, model files, version hashes, notices, weights rights, training-data caveats, character/voice/font/asset rights, and applicable H264/AAC patents are distinct release gates. Do not claim universal clearance. No redistribution of binaries, weights or fonts in this PR. No third-party service or upload authorized.
