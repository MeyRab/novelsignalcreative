# novelsignalcreative.com

- `site/` is the website: a home page and one folder per brand.
- `tools/update_videos.py` reads each YouTube channel's public feed into that folder's `videos.json`.
- `tools/build.py` turns `site/` and those lists into the finished site in `_site/`: a page per video, a folder and page per day for Top Score Deals, and `sitemap.xml`.
- `.github/workflows/site.yml` runs it every three hours and on every push, then publishes `_site/` to GitHub Pages.

To see it locally: `python3 tools/build.py && cd _site && python3 -m http.server`.
