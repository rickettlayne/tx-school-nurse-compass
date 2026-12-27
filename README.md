# Texas School Nurse Compass

**Every legal requirement for Texas public school nurses, in plain language, with the law behind each one.**

Texas School Nurse Compass is a free website for school nurses, health aides and administrators. It brings
the state and federal requirements a Texas public school nurse is responsible for into one searchable,
printable guide, and it is built to be kept current as laws change.

> Version 2 of the project formerly called *SchoolCare Clarity*. Version 1 used AI to explain consent forms
> to parents; version 2 covers every area of school nursing law and runs for free with no AI costs or server.

**Live site:** https://tx-school-nurse-compass.netlify.app

**Looking after the site?** Start with [How to update the site](docs/updating-the-site.md). Settings are explained in
[How the project is set up](docs/configuration.md).

## What's in it

| Page | What it does |
| --- | --- |
| **Campus walkthrough** | A guided, step-by-step tool for nurses. Answer a few questions about the campus, then work through 6 stages that open one at a time, showing only the rules that apply, with a progress bar and stage markers. Each rule shows what the nurse does, what to tell staff, and what to tell families. It ends with a printable staff briefing and a family handout in 8 languages. |
| **Calendar planner** | Upload the school calendar (CSV template included; fill it in Excel or Google Sheets) or type four key dates, and get a dated plan for the year. Legal deadlines (like the 120-day vision/hearing limit and the June 30 VHSSARS report) are marked separately from suggested dates, which skip weekends and breaks. Exports to Google or Outlook calendar (.ics). Runs entirely in the browser. |
| **Topics** | 12 topics and 48 requirements: scope of practice, SB 12 consent, records and FERPA, immunizations, screenings, medication, diabetes, seizures, allergies, emergency medicines and AEDs, concussions, communicable disease and lice, abuse reporting, SHAC. |
| **Quick reference** | Every requirement on one printable page for the health office. |
| **Calendar** | Recurring deadlines from July to June (screenings, state reports, trainings). |
| **For families** | A plain-language family health guide in 8 languages (English, Spanish, Vietnamese, Arabic, Urdu, Chinese, Hindi, Telugu), printable as a handout. Arabic and Urdu display right to left. |
| **My checklist** | Tick off requirements for your campus this year. Saved only in your browser. |
| **Law changes** | What changed and when (for example the 2025 laws SB 12, SB 920, SB 1619, SB 865, HB 549, SB 2398). |

Each requirement shows who it applies to, how often, any deadline, what to do, links to the statute, rule or
agency guidance, and a badge: **Verified** (checked against the source on the date shown) or **Needs review**
(still needs a word-for-word check, or not re-checked in the last year).

## Family guide translations

The family guide lives in [`content/family/`](content/family), one file per language, with English (`en.yaml`) as the
source. The non-English versions were translated with AI and show a "not yet reviewed" note until a native speaker
checks them and sets `reviewed: true`. To add a language, copy `es.yaml`, translate it, and set `code`, `name`, and
`dir` (`rtl` for right-to-left scripts). The tests check that every language has the same sections as English.

## How it stays current

1. **All content lives in plain YAML files** in [`content/topics/`](content/topics). No coding is needed to edit it.
2. **A weekly law watcher** (GitHub Actions) checks 13 official pages: Texas statutes, DSHS, TEA and the Board
   of Nursing. When one changes, it opens a pull request listing the topics to re-verify.
3. **`nurse-compass review`** lists every requirement that is due for re-verification.
4. After each legislative session, re-verify every topic and add an entry to [`content/changes.yaml`](content/changes.yaml).

The law watcher can also be run at any time, and it starts a new school year checklist every July 1.
See [How to update the site](docs/updating-the-site.md), and [CONTRIBUTING.md](CONTRIBUTING.md) for editing topic files.

## Run it on your computer

Requires Python 3.10 or newer.

```sh
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

nurse-compass serve                # build and preview at http://127.0.0.1:8000
```

Other commands:

```sh
nurse-compass validate             # check every content file for mistakes
nurse-compass build                # write the website to ./site
nurse-compass review               # list requirements that need re-verification
nurse-compass watch                # check official sources for changes now
pytest                             # run the tests
```

## Put it online for free (Netlify)

1. Sign in to [Netlify](https://app.netlify.com) and choose **Add new project → Import an existing project → GitHub**.
2. Allow Netlify to access this repository, then select it.
3. Set the branch to deploy to `main`. Leave the other build settings alone; they come from [`netlify.toml`](netlify.toml).
4. Select **Deploy**. Netlify gives the site a free `.netlify.app` address, which you can rename.

After that, a push to `main` updates the live site if it changes the guide's content or code. On Netlify's free plan
each live update uses 15 of 300 monthly credits, and the site pauses until the next month if they run out, so group
small edits together.

One GitHub setting is needed for the law watcher; see [How the project is set up](docs/configuration.md#github-settings).

## Project layout

```
content/                 the guide itself (edit these)
  site.yaml              site name, tagline, review settings
  topics/*.yaml          one file per topic
  changes.yaml           law-change log
  sources.yaml           official pages the law watcher checks
src/nurse_compass/
  models.py              content model and validation
  loader.py              loads and cross-checks content
  build.py               renders the static website (Jinja2)
  watch.py               law watcher (fingerprints official pages)
  cli.py                 the nurse-compass command
  templates/, static/    HTML templates, CSS, JavaScript
tests/                   pytest suite
docs/                     how to update and configure the site
.github/workflows/       tests; weekly law watch
netlify.toml             how Netlify builds the site
```

## Privacy

The site stores no student information and has no accounts, database, analytics or tracking. The checklist is
saved only in the visitor's own browser.

## Disclaimer

This guide summarizes public laws, rules and agency guidance. It is not legal advice and does not replace
district policy, legal counsel, the Texas Board of Nursing, or physician standing orders. Always confirm with the
cited source.

## License

[MIT](LICENSE)
