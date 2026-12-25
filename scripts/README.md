# Scripts

- `build_assets.py` draws the static panels in `assets/v2/` (wide and phone
  layouts) and the font subsets in `assets/fonts/`. Edit the text at the top of
  each panel function, then run:
  `pip install fonttools brotli uharfbuzz` and
  `python scripts/build_assets.py <BricolageGrotesque variable .ttf>`
  (from https://github.com/google/fonts/tree/main/ofl/bricolagegrotesque).
- `stats.py` draws the live "On GitHub" panel from the GitHub API. It runs in CI
  (`.github/workflows/update-profile.yml`) and publishes to the `output` branch.

GitHub serves repo files through a CDN that caches for five minutes. When a
panel changes layout, write it to a new folder name (`assets/v3/`) so readers
never see a mix of old and new.
