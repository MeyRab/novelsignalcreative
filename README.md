# novelsignalcreative.com

- `site/` is the website: a home page and one folder per brand.
- `tools/update_videos.py` reads each YouTube channel's public feed into that folder's `videos.json`.
- `.github/workflows/site.yml` runs it every three hours and on every push, then publishes `site/` to GitHub Pages.

To see it locally: `cd site && python3 -m http.server`.
