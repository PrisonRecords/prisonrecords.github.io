# Production notes

The approved bilingual script is in `../script.json`. Videos use original schematic artwork, synthetic narration and phrase captions. No paid media or music was purchased for this release.

The renderer runs separate validation, voice, graphics, preview, render and verification phases. It accepts explicit project, production and manifest paths and a pinned manifest SHA-256. Production used existing Kokoro, Pillow, Qt and FFmpeg installations; Windows Segoe fonts were available locally. Fonts, models and third-party binaries are not bundled here.

Each lesson's verification record includes its film-content hash, video hash, dimensions, duration, audio checks and full-decode result. Contact sheets are extracted from the encoded video. An unused contact-sheet tile is not a video frame. Captions are estimated by phrase inside measured scene narration; they are not word-level forced alignment.

The packager preserves earlier catalogs, copies verified media and evidence, builds bilingual navigation, and checks local links and release checksums. Run it against a separate working copy with explicit paths; its preparation phase intentionally updates the archive's course indexes.
