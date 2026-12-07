# GitHub Pages demo

The Pages workflow publishes the static, browser-only demo at:

`https://dhyanrajbangera.github.io/quantforge-ai/`

It is deliberately separate from the authenticated local app. The static demo uses seeded synthetic
bars, a browser-local order book, and an in-browser strategy replay. It never calls the API, accepts
Google credentials, uploads user data, or saves runs. Model fitting needs the local Python API and is
disabled in the public demo; the page shows that limitation rather than inventing model scores.

## Publish

1. In repository **Settings → Pages**, choose **GitHub Actions** as the build and deployment source.
2. Run **Actions → Deploy QUANTFORGE demo to GitHub Pages → Run workflow**.
3. After the workflow succeeds, the site URL is shown in the `github-pages` environment.

GitHub Pages sites are public even when their source repository is private. Private-repository Pages
requires a plan that supports it. Do not change the repository to public just to enable Pages without
reviewing that change: making the source public exposes all tracked code and history.
