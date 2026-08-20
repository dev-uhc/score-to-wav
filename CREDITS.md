# Credits

`score-to-wav` is original software by Kevin Byrne. It is **not** a fork of
OpenUtau or DiffSinger, and it does not use those product names.

## Runtime programs (Homebrew binaries, subprocess only)

This CLI shells out to tools that are already on the machine. Their source is
not vendored here. Linking against GPL libraries is intentionally avoided.

| Program | License | Upstream |
|---|---|---|
| FluidSynth | GNU LGPL 2.1 or later | https://www.fluidsynth.org |
| abc2midi (abcmidi) | GNU GPL 2.0 or later | https://ifdo.ca/~seymour/runabc/top.html |
| Rubber Band | GNU GPL 2.0 | https://breakfastquay.com/rubberband/ |
| FFmpeg | GNU GPL or LGPL (as built by Homebrew) | https://ffmpeg.org |

## Optional soundfont

[GeneralUser GS](https://www.schristiancollins.com/generaluser) by
S. Christian Collins is downloaded by `scripts/bootstrap_sf2.py` and is **not**
committed to git. Keep their license file next to the `.sf2`. Do not hotlink
the author's download URLs from a website.

## Python

- [mido](https://github.com/mido/mido) (MIT)

## Network services

Compose and optional TTS/STT use SpaceXAI Grok
([Enterprise Terms](https://x.ai/legal/terms-of-service-enterprise)).
Generated audio is model Output. Do not represent it as a human performance.

See `NOTICE.md` for the short form. `score-to-wav doctor` prints the path to
`NOTICE.md`.
