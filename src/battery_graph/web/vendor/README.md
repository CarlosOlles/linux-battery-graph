# Vendored JavaScript libraries

The graph page loads its charting libraries from this folder, not from a CDN,
so it works offline and never runs code fetched at start-up. Each file is an
unmodified copy of the file published in the library's official npm package.

| File | Library | Version | Licence | SHA-256 |
| --- | --- | --- | --- | --- |
| `chart.umd.min.js` | [Chart.js](https://www.chartjs.org) | 4.6.3 | MIT (`LICENSE-chart.js.md`) | `aa7281a46b2bee72d57d87f710ff7d4e085b6c44681b0eb79556dd2513c96ea8` |
| `chartjs-adapter-date-fns.bundle.min.js` | [chartjs-adapter-date-fns](https://github.com/chartjs/chartjs-adapter-date-fns) | 3.0.0 | MIT (`LICENSE-chartjs-adapter-date-fns.md`) | `ea7ab30d26c38dcf1f2d26bb43e73a94537b58f1906f55e1a546dd09321b5615` |

Sources (the same bytes are in the npm tarball's `package/dist/` folder and
served by jsDelivr; both were checked to match):

- `chart.umd.min.js`
  - npm: <https://registry.npmjs.org/chart.js/-/chart.js-4.6.3.tgz>
    (tarball SHA-256 `669713ee97fa3712f2d7442a69e2c5f63216bbd246e45ad7009c71f0364e6db9`), file `package/dist/chart.umd.min.js`
  - CDN: <https://cdn.jsdelivr.net/npm/chart.js@4.6.3/dist/chart.umd.min.js>
- `chartjs-adapter-date-fns.bundle.min.js`
  - npm: <https://registry.npmjs.org/chartjs-adapter-date-fns/-/chartjs-adapter-date-fns-3.0.0.tgz>
    (tarball SHA-256 `53e583bed13f12d3fd59885debfff58f677031f95720632a046e925304dba498`), file `package/dist/chartjs-adapter-date-fns.bundle.min.js`
  - CDN: <https://cdn.jsdelivr.net/npm/chartjs-adapter-date-fns@3.0.0/dist/chartjs-adapter-date-fns.bundle.min.js>

The licence files are the `package/LICENSE.md` of each tarball.

Notes:

- `chart.umd.min.js` embeds `@kurkle/color` (MIT), and the adapter's `.bundle`
  build embeds `date-fns` 2.x (MIT). Both are named in the repository `NOTICE`.
- `.gitattributes` turns off line-ending conversion here, so a checkout on
  Windows (`core.autocrlf=true`) keeps the files byte-identical.
- `chart.umd.min.js` ends with a `//# sourceMappingURL=chart.umd.min.js.map`
  comment. The map is not shipped (about 1 MB, debugging only); a browser asks
  for it only while its developer tools are open, and that request gets a 404.
  The comment is kept so the file stays byte-identical to the release.

## How to update

1. Pick the new versions (`npm view chart.js version`,
   `npm view chartjs-adapter-date-fns version`) and read their changelogs.
2. Download each file with an explicit version, from the npm tarball or the
   jsDelivr URLs above with the version changed, for example:

   ```sh
   curl -fLO https://cdn.jsdelivr.net/npm/chart.js@<version>/dist/chart.umd.min.js
   curl -fLO https://cdn.jsdelivr.net/npm/chartjs-adapter-date-fns@<version>/dist/chartjs-adapter-date-fns.bundle.min.js
   ```

3. Check that the CDN copy matches the file inside the npm tarball
   (`sha256sum`), then replace the files here without editing them. Replace the
   `LICENSE-*.md` files too if the licence text changed.
4. Update the versions, URLs and SHA-256 values in this file and the versions
   in `NOTICE`, and the version banners checked in `tests/unit/test_routes.py`.
5. Run `make test` and `make test-js`, then open the graph and check that the
   24 h and 7 d windows draw and the tooltip shows.
