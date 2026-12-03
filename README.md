# PlayMode TV

- `site/`: public website (Cloudflare Pages project, root directory `site`)
- `controller/`: staff Station Controller (separate Cloudflare Pages project, root directory `controller`, protected by Cloudflare Access)
- `tools/`: teaser and social card generators (run locally)

`site/station.json` is the live station: schedule, library, ticker, ads. Publishing = committing a new `site/station.json`.
