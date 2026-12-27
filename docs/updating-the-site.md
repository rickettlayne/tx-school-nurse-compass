# How to update the site

Everything here can be done in a web browser on GitHub. You don't need to install anything.

- **Live site:** https://tx-school-nurse-compass.netlify.app
- **Code and content:** https://github.com/rickettlayne/tx-school-nurse-compass

## How an update reaches the site

1. You change a file on GitHub.
2. GitHub runs the tests.
3. When the change is merged into the `main` branch, Netlify rebuilds the site. This usually takes a few minutes.

Netlify's free plan gives you 300 credits a month, and each live update uses 15. That is about 20 updates, less
whatever visitors use. If the credits run out, the site goes offline until the next month, so make several edits
together instead of one at a time. Changes that don't affect the site, such as edits to this page, are skipped.

## Change wording or a rule

1. Open the file on GitHub. The table below says which one.
2. Click the pencil icon (**Edit this file**).
3. Make the change. Keep the spacing at the start of each line, because it matters in these files.
4. Click **Commit changes**, choose **Create a new branch and start a pull request**, and confirm.
   A pull request is a proposed change that you can check before it goes live.
5. Wait for the green check mark. A red X means a mistake was found. Click **Details** to see the file and field.
6. Click **Merge pull request** to put the change on the site.

| To change | Edit |
| --- | --- |
| A rule, its steps, deadline or legal citation | The topic's file in [`content/topics/`](../content/topics) |
| The "What's new" page | [`content/changes.yaml`](../content/changes.yaml) |
| The family guide | [`content/family/`](../content/family), one file for each language |
| The site's name, tagline or "Content reviewed" date | [`content/site.yaml`](../content/site.yaml) |
| The official pages being watched | [`content/sources.yaml`](../content/sources.yaml) |
| The calendar template nurses download | [`school-calendar-template.csv`](../src/nurse_compass/static/school-calendar-template.csv) |

[CONTRIBUTING.md](../CONTRIBUTING.md) explains every field in a topic file.

## Check for new laws at any time

The law watch checks 13 official pages every Monday. To run it whenever you like:

1. Open [**Actions → Law watch**](https://github.com/rickettlayne/tx-school-nurse-compass/actions/workflows/law-watch.yml).
2. Click **Run workflow**, leave the branch on `main`, and click the green **Run workflow** button.
3. After about a minute, open the run to read its report.

If a page changed, it opens a pull request called **"Law watch: official sources changed"** that lists the topics to
check. **It does not rewrite the guide.** A person has to read the new law and edit the rule. The steps are in
[CONTRIBUTING.md](../CONTRIBUTING.md#when-the-weekly-law-watch-opens-a-pull-request).

A few things to know:

- It notices changes to pages it already watches. It can't find a brand-new law on a page that isn't in the list.
- The statutes site shows a new law only after the state adds it to the code, which can be months after it passes.
  During and after a legislative session, also read TEA's and DSHS's updates.
- If the run has a red X on **Every source could be checked**, an official page has moved or is down. If it still
  fails the next day, find the page's new address and update `content/sources.yaml`.

## Start a new school year

Every July 1 the site opens a checklist under [**Issues**](https://github.com/rickettlayne/tx-school-nurse-compass/issues)
with what to confirm for the coming year and every rule that is due for a check. To get it at another time, run the
law watch as above and tick **Also start the new school year checklist**.

## Keep the automatic checks running

GitHub turns off scheduled runs in a public repository after 60 days with no activity, and emails you when it does.
To turn them back on, open [**Actions → Law watch**](https://github.com/rickettlayne/tx-school-nurse-compass/actions/workflows/law-watch.yml)
and click **Enable workflow**.

## Undo a bad update

1. In [Netlify](https://app.netlify.com), open the project and choose **Deploys**.
2. Open the last good deploy and click **Publish deploy**. The old version is back right away and uses no credits.
3. Then fix the mistake on GitHub, because the next update will rebuild from what is there. On the merged pull
   request, **Revert** creates a new pull request that undoes it.
