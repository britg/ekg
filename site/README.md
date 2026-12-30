The public documentation site is built by the ekg binary. Run `make site` from the repository root and serve `dist/` with clean URLs. This preview uses root-relative canonical links and the GitHub release installer. For absolute links, a sitemap and hosted setup prompts, [configure a release export](../deploy/RELEASING.md#configure-release-builds). Deploy only the generated directory. Keep the database, account files and access keys off the static host.

To show **Log in** in the main navigation, set [`EKG_LOGIN_ORIGIN`](../deploy/RELEASING.md#optional-website-login) when exporting the website source. Standalone builds omit the link.

Edit the setup guide in [skill.blood](../src/agents/skill.blood) and the workflow topics in [guides.blood](../src/agents/guides.blood). To refresh the packaged Markdown, run `make dev && ./ekg site` from the root, then copy `dist/SKILL.md` and `dist/references/` into `skills/ekg/`. Run `make site` to check that the packaged and generated files match.

The six pages under `/demo` and the homepage chart use a fictional Uncommon Rares playtest. `ekg site` seeds a separate in-memory database at a fixed timestamp and runs the collector’s own queries. Local `ekg demo` uses the same fixtures with a rolling clock. The playtest, social accounts, posts, counters, network routes, traces and incidents are simulated. The `steam_click` goal counts an outbound click. Wishlist change comes from separate synthetic social snapshots. No Steam account or private game data is involved.

The homepage gallery uses screenshots from `ekg demo` at 1440 × 1000 with a 2× pixel ratio. For updates, capture the simulated workspace in a private window, save each full view as lossless WebP under `site/gallery/` and export its 288 × 200 thumbnail as `<name>-thumb.webp`. Keep private collector data out of these images.

The homepage integration logos use [Simple Icons 11.15.0](https://github.com/simple-icons/simple-icons/tree/11.15.0) under CC0. The marks belong to their respective owners.

The [Uncommon Rares homepage](https://uncommonrares.com/) screenshot is a local capture of the public site. Game art belongs to Uncommon Rares. The front elevation uses a static SVG with an animated ECG overlay. The WebP version is for link previews. OpenMono and Anton are bundled under their SIL Open Font Licenses. Tabs and clipboard actions use the pinned [Blood Web](https://github.com/anomalyco/blood-web) DOM runtime under MIT. See [legal](legal) for the notices.
