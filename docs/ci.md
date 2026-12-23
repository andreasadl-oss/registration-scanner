# CI and publishing

| Workflow | Runs | Does |
|---|---|---|
| `ci.yml` | every pull request, every push to `main` | lint, tests on Python 3.11 and 3.13, and a site build from the committed snapshot with the built package. Touches no registry. |
| `smoke.yml` | Mondays, or by hand | fetches one known record per registry and checks that both dates are there and come from the expected field |
| `publish.yml` | Tuesdays, or by hand | fetches all of ClinicalTrials.gov, builds the site, checks it, deploys it to GitHub Pages |

## Publishing is off until it is switched on

`publish.yml` deploys only from `main` and only when the repository variable `DEPLOY_SITE` is `true`.
Until then the schedule does nothing, and a manual run is a rehearsal without the deploy.

Before switching it on:

1. Publish a hand-check (#17): fill in the CSV files, run `scripts/hand_check.py tally`, and add the
   entry to `src/registration_scanner/site/content/hand_checks.json`. **That entry is what makes a
   Flag public**: the site is built with `--only-hand-checked`, which leaves out every other rule and
   says so on each page. So do not add an entry for a Flag with a poor split before that is discussed.
2. Finish #32. It changes the record addresses, which must stay stable from the first deploy on.
3. In the repository settings: **Pages** > Source > **GitHub Actions**.
4. In **Secrets and variables** > **Actions** > **Variables**, add `DEPLOY_SITE` = `true`.
5. Run **Publish site** by hand from `main`.

To stop publishing, delete the variable. The site stays up as last deployed; unpublish it under **Pages**.

## What stops a bad build

- `scripts/smoke_check.py`: the registry no longer gives a date, or gives it from a fallback field.
- `scripts/check_release.py`: too few records, too many without dates, or a site too large for Pages.

A stopped run leaves the last deployed site in place.

## Limits

- Only ClinicalTrials.gov is published. EudraCT is too slow to fetch in full in one job, and the terms
  of use of DRKS, ISRCTN and CTIS are unread (`docs/registries.md`). So the site has no Start-date
  Conflict Flags yet.
- GitHub switches off schedules in a public repository after 60 days without activity in it.
- GitHub sends the failure of a scheduled run to the person who last changed its schedule.
- With every Flag published, the site is 853 MB in 311,195 record pages, but 1,135 MB as the packed
  upload, over the 1 GB limit (measured 2026-12-23). `check_release.py` refuses it, so #32 is needed.
- GitHub stops a Pages deployment after 10 minutes. The very many files before #32 may not fit in that.
