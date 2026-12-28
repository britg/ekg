The public documentation site is built by the ekg binary. Run `make site` from the repository root and serve `dist/` with clean URLs. Deploy only the generated directory to Vercel. Keep the database, account files and access keys off the static host.

The six pages under `/demo` and the homepage chart come from the built-in Orbit sample. `ekg site` seeds a separate in-memory database at a fixed timestamp and runs the collector’s own queries. It does not open the operator’s project. Keep the published pages read-only. Local `ekg demo` still serves the full interactive dashboard.

The CSS and heart illustration are original to ekg. The anatomical engraving was created for the site with OpenAI image generation. OpenMono and Anton are bundled under their respective SIL Open Font Licenses. Tabs and clipboard actions use the verification-pinned [Blood Web](https://github.com/anomalyco/blood-web) DOM runtime under MIT. See [legal](legal) for the notices.
