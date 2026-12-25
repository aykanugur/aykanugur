# Scripts

`build_assets.py` draws the word figure in `assets/v3/` (light and dark, wide
and phone). Run:

    pip install fonttools brotli uharfbuzz
    python scripts/build_assets.py <BricolageGrotesque variable .ttf>

The font is at https://github.com/google/fonts/tree/main/ofl/bricolagegrotesque.

GitHub serves repo files through a CDN that caches for five minutes. When the
figure changes, write it to a new folder (`assets/v4/`).
