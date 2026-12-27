# How the project is set up

The site is a set of plain web pages. A small Python program builds them from the text files in `content/`. There is no
database, login, server or AI service, and nothing a nurse enters leaves their browser.

| Part | What it does | Where its settings are |
| --- | --- | --- |
| **GitHub** | Stores the content and code, runs the tests and the law watch | The repository's **Settings**, and `.github/workflows/` |
| **Netlify** (free plan) | Builds and hosts the site | [`netlify.toml`](../netlify.toml) and the Netlify project |

## GitHub settings

| Setting | Value | Why |
| --- | --- | --- |
| **Settings → General → Default branch** | `main` | The scheduled checks and the **Run workflow** button use this branch |
| **Settings → Actions → General → Workflow permissions** | Tick **Allow GitHub Actions to create and approve pull requests**, then **Save** | Without it, the law watch finds changes but can't open its pull request |

## Netlify settings

The branch to deploy is `main`. Everything else is in `netlify.toml`:

| Setting | Meaning |
| --- | --- |
| `command` | Installs the program, checks the content files, and builds the pages |
| `publish` | The folder the finished pages are in (`site`) |
| `ignore` | Skips the build when a change doesn't affect the site, which saves credits |
| `PYTHON_VERSION` | The version of Python used to build |

To rename the free `.netlify.app` address or use your own, open the project in Netlify and go to **Domain management**.

## Site settings: `content/site.yaml`

| Field | Meaning |
| --- | --- |
| `name`, `short_name`, `tagline`, `purpose`, `description` | The site's name and introductory wording |
| `content_reviewed` | The "Content reviewed" date shown on every page |
| `current_session_note` | The note about the latest legislative session |
| `repo_url` | The link to this repository |
| `review_after_days` | How long after its last check a rule is marked "Needs review" (365 days) |
| `categories` | The sections of the home page. Each name must match the `category` in the topic files |
| `profile` | The questions at the start of the campus walkthrough. A rule's `when` list uses their tags |

## Watched pages: `content/sources.yaml`

| Field | Meaning |
| --- | --- |
| `id`, `title` | A unique short name, and the name people see |
| `url` | The official page people open |
| `topics` | The topics to check when the page changes. Use the topic `id`s |
| `watch_url` | Optional. Where the law watch reads the text, if not at `url`. The Texas statutes site needs this |
| `must_contain` | Optional. Text the real page always has, so that a moved page is reported as a problem |

The law watch keeps a fingerprint of each page in `content/sources.lock.json`. Don't edit that file by hand.

## Automatic jobs: `.github/workflows/`

| File | When it runs | What it does |
| --- | --- | --- |
| `test.yml` | On every pull request and every change to `main` | Checks the content files, runs the tests and builds the site |
| `law-watch.yml` | Mondays, July 1, and whenever you click **Run workflow** | Checks the official pages, and starts the new school year checklist |

## Running it on a computer

This is only needed for changing the program itself. See [the README](../README.md#run-it-on-your-computer).
