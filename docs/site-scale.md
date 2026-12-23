# Site size and speed at full ClinicalTrials.gov scale

## Real registry, 2026-12-23

All 617,293 ClinicalTrials.gov studies (`fetch clinicaltrials_gov SNAPSHOT --all`), no other registry.
**This is close to the GitHub Pages limit: another registry of any size may not fit.** The estimate
below assumed 150,000 records with a page. The real number is twice that.

| Measure | Result |
| --- | --- |
| Fetch | about 15 minutes, 2.5 GB on disk, one file per study |
| Pipeline | 54 s, 271,152 Flags |
| Site build | under 100 s |
| Record pages | 311,195 (270,507 with a Flag, the rest Order Undetermined) |
| Total site size | 853 MB (GitHub Pages allows 1 GB) |
| `data/list.json` | 19.7 MB, 3.4 MB gzipped |
| `data/flags.json.gz` (the download) | 12 MB |
| List loaded and shown | 0.3 s; 4.2 s with a 4x slower CPU, 10 Mbit/s and 40 ms latency |
| Changing the sorting | 0.16 s; 0.65 s throttled |

## Made-up dataset

Measured on 2026-12-23 with a made-up Flag dataset of **550,000 records, of which 150,000 are
listed** (120,000 with a Flag, 30,000 Order Undetermined). Only listed records get a page.

| Measure | Result |
| --- | --- |
| Site build | 53 s |
| Total site size | 447 MB in 150,269 files (GitHub Pages allows 1 GB) |
| Record page | 2.8 KB on average, 3.7 KB at most |
| `data/list.json` | 9.5 MB, 0.8 MB gzipped |
| `data/flags.json.gz` (the download) | 5.6 MB, from 178 MB of JSON (see the note on repeats below) |
| Largest lookup file | 32 KB |

The list page in Chromium, each figure the median of 5 fresh page loads:

| | No throttling | 4x slower CPU, 10 Mbit/s, 40 ms latency |
| --- | --- | --- |
| List loaded and shown | 0.25 s | 1.8 s |
| Changing a filter or the sorting | 0.03 to 0.10 s | 0.12 to 0.33 s |

## How it was measured

    python -m registration_scanner run SNAPSHOT flags.json      # the 2026-12-20 spike snapshot
    python scripts/make_scale_dataset.py flags.json big.json
    time python -m registration_scanner site build big.json OUT

- **Machine:** a 4-core 2.8 GHz Xeon cloud container. The build is one timed run of the last
  command, reading the dataset included.
- **Sizes:** the sum of the file sizes (`du -sb OUT`), and `gzip -c` for the gzipped size. Space
  used on disk is larger, because there are many small files.
- **Load time:** Chromium 159, headless, driven by Playwright. The site was served over HTTP from
  the same machine, gzipped as GitHub Pages does. The time runs from the start of navigation until
  the filters are shown and the browser has drawn the next frame. Each load used a new browser
  context, so nothing was cached.
- **Filter time:** from the change of a control until the next frame was drawn, for six changes in
  a row on each load: sort by longest lag, lag over 30 days, Retrospective Registration only,
  observational only, sort by number of Flags, start year from 2015.
- **Throttling:** Chromium's own CPU and network emulation.

The records are copies of the spike snapshot's records, so uncompressed sizes are close to real
ones, but gzipped sizes are flattered by the repeats. The
share of listed records is an estimate, not a finding about the registry.
