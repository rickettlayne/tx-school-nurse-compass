# Keeping the guide current

The guide is only useful if it is right. These are the steps to update it when a law, rule or agency
guidance changes. No programming is required, only editing text files.

## When the weekly law watch opens a pull request

1. Open the pull request titled **"Law watch: official sources changed"**. It lists each changed source and
   the topics that depend on it.
2. Open each changed source and read what changed. Many changes are cosmetic (a page redesign or a new
   "last updated" date). Some are real.
3. For each listed topic, open its file in `content/topics/` and compare every requirement with the source:
   - If the requirement is still correct, set `last_verified:` to today's date.
   - If it changed, edit `summary`, `actions`, `deadline` or `citations`, set `status: verified`,
     update `last_verified`, and add a short `recent_change:` line.
4. If the law itself changed, add an entry at the top of `content/changes.yaml`.
5. Commit those edits to the same pull request, check that the tests pass, and merge. The website updates
   itself within a few minutes.

## Updating the family guide

When a law change affects families (vaccines, forms, screenings, medicine, illness rules), edit
`content/family/en.yaml` first, then the same section in every other language file, and set `reviewed: false`
in each language you could not have checked by a native speaker.

## After each legislative session

The Texas Legislature meets in odd-numbered years (the 90th Legislature starts January 2027), and most new
laws take effect September 1.

1. Read TEA's legislative update FAQ, DSHS School Health updates and the Texas School Nurse Organization's
   legislative summary.
2. Add new requirements for any new law, and update or remove repealed ones.
3. Run `nurse-compass review` and re-verify everything it lists.
4. Update `content_reviewed` and `current_session_note` in `content/site.yaml`.

## Requirement fields

```yaml
- id: lice                       # unique, lowercase-with-hyphens
  title: Notify parents about head lice
  summary: >-                    # plain-language explanation
    ...
  actions:                       # what the nurse should do
    - ...
  applies_to: Public elementary schools
  frequency: Each case
  deadline: Parent within 48 hours   # optional
  calendar:                      # optional; shows on the calendar page
    - month: 8
      label: ...
  citations:                     # at least one; https links only
    - label: Tex. Educ. Code §38.031
      url: https://statutes.capitol.texas.gov/Docs/ED/htm/ED.38.htm#38.031
  short: One-line answer           # shown first everywhere
  staff: Plain sentence for teachers and administrators   # optional
  family_section: stay-home      # optional; id of a section in content/family/en.yaml
  when: [elementary]             # optional; profile tags from site.yaml that make it apply
  status: verified               # verified | review
  last_verified: 2026-12-19
  recent_change: ...             # optional
```

Run `nurse-compass validate` after editing. It reports the file and field of any mistake.
