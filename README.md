# [MAID Outcomes](https://coolcode.ca/maidoutcomes/)

By Jeffrey Dyer

Explore Canada’s published medical assistance in dying statistics, from resolved requests and outcomes to revisions across annual reports.

<!-- coolcode:guide -->
Look up the 2024 count in successive Health Canada reports and check the report year above each figure. A revision changes the record of that year. It does not measure a new year of activity.
<!-- /coolcode:guide -->

## Sources and interpretation

Captured December 24, 2026. Adapted from Health Canada’s [sixth](https://www.canada.ca/en/health-canada/services/publications/health-system-services/annual-report-medical-assistance-dying-2024.html) and [seventh](https://www.canada.ca/en/health-canada/services/publications/health-system-services/seventh-annual-report-medical-assistance-dying.html) annual reports on medical assistance in dying in Canada. The Government of Canada has not endorsed this adaptation.

Run `python3 refresh.py` with Python 3.10 or later and curl on PATH. No key or additional Python packages are needed. Check the [annual report index](https://www.canada.ca/en/health-canada/services/health-services-benefits/medical-assistance-dying/monitoring-reporting.html) for new editions and review definitions and table formats before adding a report to REPORTS. A changed extraction creates a new folder under editions. The manifest records the first UTC capture, report URLs and SHA-256 checksums.

The first two-report snapshot has 121 rows. The expanded archive has 172 rows from seven reports. These include the national outcomes from Table 2.1a and regional counts from Table C.1 for 2024 and 2025. Section 2.2 supplies historical Canadian provision counts back to 2019. Read report_year as the source edition and observation_year as the period being measured. In its 2024 report, Health Canada counted 16,499 provisions in 2024. The next report revised that figure to 16,575. Do not combine different editions into a single total or use a revised count with an earlier denominator.

Twenty source cells marked X remain blank with status suppressed. Never infer hidden cells from totals. An absent region is not zero. Zero counts explicitly published in the tables are retained. There are no patient-level records. Outcome totals count requests, which can include more than one from a person. The 2025 report records 23,926 resolved requests and 17,953 provisions. The data do not establish eligibility for any individual.


The 2019–2022 reports supply national totals from Table 3.1 back to 2016. The 2021 report’s Chart 3.1 text gives 7,603 for 2020. Table 3.1 gives 7,630. The extract retains both as different source rows. The comparison uses Table 3.1 consistently for these four editions. It makes no claim about which value was intended. The 2023 report supplies its own year from Table 2.1a. The 2024 and 2025 editions include national counts for both safeguard tracks from section 2.2. Earlier reporting periods and definitions differ, so these versions should never be pooled.

The 2025 report omits Nunavut from Table C.1. Section 2.2 explicitly reports no provisions in Nunavut, so exactly that cell is added from the narrative. No other Nunavut outcome is inferred. The parser checks this statement, the known 2021 discrepancy, and both track and outcome totals before saving a new edition. The 2026 policy note is a dated background item. Review Justice Canada and Parliament separately when legislation changes.


## Expand or customize

The website runs locally in the visitor's browser. Public files live in web/. The site's shared navigation and anonymous aggregate counters receive no selected values. The [public dataset](https://coolcode.ca/maidoutcomes/data.json) is a JSON export of the same values used for the display. See [the last successful check](https://coolcode.ca/maidoutcomes/status.json) for the UTC check time. Observation dates and report editions are separate.

Use Python 3.12 on Linux with curl, zoneinfo, Node 24 and the packages in requirements.txt if present. From a clean checkout run the following commands.

```sh
if test -f requirements.txt; then python3 -m pip install -r requirements.txt; fi
python3 scripts/sources.py
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
python3 -m pip install -r tests/browser-requirements.txt
python3 -m playwright install chromium
python3 tests/browser_smoke.py
python3 -m http.server 8000 --directory dist
```

For an offline build use the committed evidence and run only python3 scripts/build.py. To add a source, extend the appropriate parser and its domain checks, register a new program in collection.json if necessary, and update build.py and web/app.js to handle both the older and expanded data. Run scripts/sources.py to validate the extraction and rebuild the export. Do not edit saved editions. Review new classifications and suppression flags, inspect the diff, run the tests and commit the validated data with the code.

The refresh workflow checks weekly at the UTC schedule in .github/workflows/refresh.yml. Its manual dispatch repeats the same check. Each validated run adds a dated receipt in checks/. An unrecognized edition, download error or failed test stops the workflow before the archive commit or Pages upload. The separate guard covers the collector and its own schedule. Update the hub operations inventory alongside any schedule change. Push main for GitHub Pages with Actions as the source. PRs only build and check. Never commit dist/.
