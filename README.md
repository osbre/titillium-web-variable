# Titillium Web Variable

Variable font versions of [Titillium Web](https://fonts.google.com/specimen/Titillium+Web) (Accademia di Belle Arti di Urbino), providing a continuous weight axis and repaired glyph outlines compared to the upstream Google Fonts statics.

## Variants

| Font | Weight Axis (`wght`) | Formats | Directory |
|---|---|---|---|
| **Titillium Web Variable** | 200–900 | TTF, WOFF2, Subsets | [`fonts/full/`](fonts/full/) |
| **Titillium Web Variable Lite** | 400–600 | TTF, WOFF2, Subsets | [`fonts/lite/`](fonts/lite/) |

- **Full:** Interpolates across the entire weight range (ExtraLight to Black).
- **Lite:** Compact build targeted for UI and web use spanning Regular through SemiBold.
- Both include full character sets as well as Latin and Latin-Ext subsets.

## Webfont Usage

```css
@font-face {
  font-family: "Titillium Web";
  font-style: normal;
  font-weight: 200 900;
  font-display: swap;
  src: url("fonts/full/TitilliumWebVariable-latin.woff2") format("woff2");
  unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD;
}
```

## Improvements Over Upstream

- **Repaired outlines:** Fixed missing or corrupted glyphs from upstream statics (e.g. `‚` U+201A, `◊` U+25CA, `÷` U+00F7, and empty `Ţ` U+0162).
- **Metric & accent corrections:** Fixed irregular advance widths and misaligned spacing accents in the Black weight.
- **Compatible master interpolation:** Harmonized outline points across masters using [static-to-variable](https://github.com/mblode/static-to-variable).

A visual comparison against the statics is available in [`index.html`](index.html) (serve over HTTP via `python3 -m http.server`).

## Building from Source

Requires Docker and Python 3.11+.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
PYTHON=.venv/bin/python ./build.sh
```

## License

- Font software is licensed under the [SIL Open Font License, Version 1.1](OFL.txt).
- Original typeface design by Accademia di Belle Arti di Urbino and MA Visual Design students.
- Build scripts are licensed under the [MIT License](LICENSE).
