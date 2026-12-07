# Decisions

A dated log of judgement calls. Newest entries at the bottom. Each entry says what was decided, who decided it, and why.

## 2026-10-29: Phase 0 opening decisions

**Inputs read.** `docs/spec-v1.md` (specification, 9 October 2026), `docs/cdm-v1.6.2-baseline.md` (Real Capital CDM frozen baseline, 27 October 2026) and `docs/ciaran-briefing.md` (Ciaran McKenna's note on merging the two proposals). No `spec-v2.md` exists, so spec-v1 and the build brief govern. Where they differ on dates, the build brief wins: the data check targets 3 November, not 30 October.

**Name.** Undecided; Chris decides. Working options are "Capacity Check Europe" and "Real Resource Check". The slug `capacity-check-eu` is used for the repository and Railway project until then.

**Licence.** Decided by Chris. Code under MIT; documents, results tables, method note and report under CC BY 4.0. CC BY matches Eurostat's attribution condition and lets reviewers and the CDM project reuse tables. The copyright line reads "the Capacity Check Europe contributors" until Chris names a holder.

**Development database.** Decided by Chris. Local PostgreSQL 17 for development from Phase 4. The Railway database is used only by the deployed service. The engine needs no database.

**FIGARO parser.** Decided by Chris, on this evidence. This departs from spec-v1, which named pymrio or MARIO.

- pymrio 0.7.0 (released 19 October 2026) has no FIGARO parser. Its changelog and API reference do not mention FIGARO.
- MARIO (`mariopy`) has `parse_figaro`, but it reads only from the Eurostat SDMX API. The API holds only the current edition, so it cannot load the previous edition the robustness test needs. It also defaults to product-by-product tables.
- Decision: a pandas parser of our own for the FIGARO CSV flat files from CIRCABC, one code path for both editions. The SDMX dataflows `naio_10_fcp_ii1` to `naio_10_fcp_ii4` are loaded separately for the 2026 edition to cross-check the CSV parse. The Leontief inverse is computed with numpy or scipy and cached per edition.

### Source verification before Phase 1

Checked against each publisher's own metadata or API on 2026-10-29. Downloads into the repository start in Phase 1; nothing below is a model input yet.

**FIGARO.**
- Current edition: 2026, covering 2010 to 2024, 64 industries, 49 economies plus rest of world. Industry-by-industry dataflows `naio_10_fcp_ii1` (2010 to 2013), `ii2` (2014 to 2017), `ii3` (2018 to 2021), `ii4` (2022 onward), updated 18 to 20 July 2026.
- Flat files sit in the CIRCABC FIGARO space, library `460a20fc-5956-44f9-8633-2821eb48dd62`. CIRCABC cannot be listed from a script, so Phase 1 downloads may need a browser step.
- Previous edition: the Eurostat database page archived on 6 March 2026 described the 2025 edition (2010 to 2023) and linked CIRCABC folder `0d8bab1e-d159-40b9-9aff-ef8e6d58e24e`. Whether it is still live is a Gate 1 check. Fallback: Eurostat user support.

**Employment and GDP.** `nama_10_a64_e` (data updated 27 October 2026) and `nama_10_gdp` (updated 22 October 2026) both exist on the Eurostat SDMX API.

**DG ECFIN labour series.** Verified by downloading release `nace2_ecfin_2610`. The answer codes differ by survey, and the obvious guess is wrong for construction:

| Survey | Question | Labour answer | Frequency | Detail |
| :--- | :--- | :--- | :--- | :--- |
| Construction | Q2 main factors limiting building activity | F4 shortage of labour force (F3 is weather) | Monthly | Total, NACE 41, 42, 43 |
| Industry | Q8 factors limiting production | F3 labour | Quarterly | Total, NACE 10 to 33 |
| Services | Q7 factors limiting the business | F3 labour | Quarterly | Total, NACE 49 to 96 |

Coverage in that release: the construction and industry labour series exist for all 27 member states, so the first stopping-rule test does not fire on present evidence. Known gaps: Estonia and Malta surveys suspended from May 2026; Germany lacks NACE 43; Luxembourg services and Spanish services after 2024Q3 are thin or missing. Gate 1 repeats this on the registered download. Files checked (sha256):

```
8926fa1625aa88b15063a66fa5d0d76fc63bab9c3f54cc4b09bb1c7a7299fa87  building_subsectors_nsa_nace2.zip
504388f0ed6b14d4cb798fa73558f12e6134ac43af1a17afce4ece14b8ab9940  building_total_nsa_nace2.zip
f8e3a7e51fa0a6328501ca41f618efa5fb1a2497506db403c4372651fbcd9697  industry_subsectors_nsa_nace2.zip
762825027c6b7f9772c6037c5a954d8b2cc4010beda8c0578cb3dc2fc613bf91  industry_total_nsa_nace2.zip
a98f31d46f5d050b0c395f115ef3f5fabc06802f898ac1f3f06bfd640a27e361  services_subsectors_nsa_nace2.zip
7be85462afe9ebcdfca74611844f892563fb7047c39a412d48dd92c136986eee  services_total_nsa_nace2.zip
```

**Job vacancies.** `jvs_q_nace2` covers 2001Q1 to 2025Q4 at NACE section level only, so its mapping to A64 is many-to-one. France and Italy omit some public units; Denmark covers NACE B to N only.

**ELA report.** The briefed PDF URL resolves. The publication landing page returns 404; the news release is at `ela.europa.eu/en/news/ela-launches-2025-eures-report-highlighting-structural-labour-shortages-across-europe`.

**Sweden.**
- SCB tables YREG54BAS and YREG52BAS load through the PxWeb API at `api.scb.se/OV0104/v1/doris/sv/ssd/START/AM/AM0208/AM0208E/`. YREG54BAS has 16 industry groups and an "unknown" group, so the join to A64 is at section level.
- The `jobtechdev.se` site does not resolve from this machine. The data host `data.jobtechdev.se/prognoser/` serves `yrkesbarometer.json` under CC0 1.0.
- Konjunkturinstitutet: the quarterly table named in the spec (`Bartotq.px`) does not hold the limiting-factor question. The monthly construction table `KonjBar/ftgmanad/Barboam.px` does: question 1084, labour, by SNI 41, 42 and 43, from 1996M02.

**Plausibility references.** The Irish Fiscal Council PDF refuses scripted downloads (HTTP 403) and must be saved by hand. The XPair and BMAS FB 683 pages resolve.

### CDM baseline gaps found on first reading

These become Baseline Change Requests in `docs/cdm-mapping.md` in Phase 2, alongside the three named in the brief (`required_quantity`, `assessment_category`, `availability_basis`).

1. `Region.region_type` has no NUTS0 value, but the mapping needs one row per member state at NUTS0.
2. Section 1.2 of the baseline requires a `linked_performance_record_id` whenever `LifecycleActivity.target_entity_type` is Performance. This project produces no `AssetPerformanceRecord`.
3. `UnitOfMeasure` has PERSONS but no unit for hours worked.

Also noted: the baseline field is `activity_description`, not `description`.

**Not committed.** `docs/ciaran-briefing.md` is kept out of the public repository until Chris says otherwise. It is an internal note with links to private documents and is not part of the layout in the brief.

## 2026-10-29: Phase 1 data acquisition

**Go for Phase 1.** Chris said go after the Gate 0 report. Layout and licence stand as proposed.

**FIGARO loader roles, proposed swap, awaiting Chris.** The Eurostat API serves the whole 2026 edition and the downloaded tables balance exactly, while CIRCABC cannot be scripted. Proposal: the API is the primary loader for the current edition; the CIRCABC CSV parser handles earlier editions and is proven on the 2026 CSV against the API copy. See `docs/gate-1-report.md`, decision 1.

**Labour answer codes come from the code book.** The construction survey's labour answer is F4 (F3 there is weather), while industry and services use F3. `engine/sources/ecfin.py` finds the code by its label in each workbook's Index sheet and fails if it cannot, so a renumbering by DG ECFIN cannot silently swap the series.

**Raw data are whole releases.** Eurostat datasets are saved whole (or, for GDP, the one series used) as compressed SDMX-CSV, and FIGARO as one zip of unedited API responses per reference year. Processed parquet files record their raw files and checksums in their own metadata.

**Konjunkturinstitutet table.** The table named in spec-v1 (`Bartotq.px`) lacks the limiting-factor question; the monthly construction table `Barboam.px` is used instead. Its labour question starts in January 2022.

**One concordance file.** `engine/concordances/a64.csv` links each FIGARO industry to its national accounts code, NACE divisions, DG ECFIN survey and Statistics Sweden group. It is generated by `python -m engine concordance` from rules in `engine/concordance.py` and committed so changes show in review.

**New dependencies.** `python-calamine` reads the DG ECFIN Excel workbooks quickly; `pypdf` checks the ELA report.

## 2026-10-29: FIGARO 2025 edition not available

Chris checked the CIRCABC FIGARO library in a browser: it holds only the 2026 edition. He downloaded the 2026 industry-by-industry flat file for 2024 and the description workbook, both imported and registered. The CIRCABC parser reproduces the API copy exactly (11,060,700 flows, largest difference zero). The 2025 edition is not on the API, CIRCABC, DBnomics or any public deposit found; it has to be requested from Eurostat (ESTAT-IGA@ec.europa.eu). Every edition is now saved with a checksum on download, so this does not recur.

## 2026-10-29: Phase 2 engine, judgement calls

Chris said go for Phase 2 while the Eurostat request is outstanding. The edition comparison is built and waits for the 2025 file. No results are run until the composition table has been to the reviewer and Chris has confirmed it; the engine enforces this, refusing any composition whose status is not "confirmed".

Choices made in the engine, each a parameter in `engine/params.py` and listed in `docs/method-note.md` for the reviewer:

- **Application: simultaneous by default.** The scenario is every member state applying the shock, so cross-border demand adds up. "own" is a variant.
- **Origin split from gross fixed capital formation.** Public renovation is investment; the member state's existing investment purchases of each product decide home, rest-of-EU and non-EU shares, with stated fallbacks.
- **Multi-division industries take the simple mean of their survey divisions.** DG ECFIN's weights file weights countries, not divisions; employment weights would need another dataset.
- **Current slack is the latest four-quarter mean, placed in the history of the same rolling mean.** Monthly series use complete quarters only.
- **Missing industry employment uses the NACE section ratio, flagged.**
- **Provisional, pending Chris (gate 1 decisions 5 to 7):** industries with no survey question get no rating; persons employed is the jobs measure with hours shown; minimum slack history is five years.

Additions to the brief's layout: `engine/params.py` (run parameters), `engine/pipeline.py` (runs the steps in order and saves a run), `engine/compositions/` (composition files with a status). The Leontief inverse is cached as a NumPy file with a JSON record of its source checksum, rather than as parquet, because it is a dense matrix.

The baseline mapping found six gaps beyond the three in the brief; all nine are change requests in `docs/cdm-mapping.md`.

## 2026-10-29: Composition table proposed

Four compositions drafted from sources opened and checked on 29 October 2026, all with status "proposed": `standard` (KfW fee share plus Quirion's input-output allocation of deep renovation), `alt_contractor` (KfW as it stands), `alt_materials` (GEM-E3 split used for DG ENER) and `alt_heating` (Danish Energy Agency heat pump split). The guiding principle, to be challenged by the reviewer: list a product separately only when it is bought separately from the installer, or when construction's average supply chain lacks it, so that materials are not counted twice. Chris decides the final values after review (`docs/composition-table.md`).

## 2026-10-29: Provisional Gate 2 results published

Chris decided to publish the provisional Gate 2 report, its tables in `docs/gate-2/` and the fixed test set's fixtures, although the composition is not yet confirmed. The report is marked provisional and unreviewed, and `summary.json` and each fixture manifest record the composition's status. All three are regenerated once a composition is confirmed.

## 2026-10-29: Phase 5 Sweden layer, judgement calls

Chris authorised Phases 3, 4 and 5 overnight. Choices made in `engine/sweden.py`, each described in step 8 of `docs/method-note.md`:

- **Unknown occupation kept, not redistributed.** SSYK code 0002 is its own flagged row, so the split adds back to the Swedish total. Shares are given both of all extra jobs and of jobs with a known occupation.
- **Unknown industry left out of the mixes.** Employees in YREG54BAS group "00" cannot be assigned to any of the 64 industries.
- **ELA column left empty.** The 2025 report has no occupation list by country, and its EU-wide tables do not describe Sweden.
- **Field of education reported as the occupation's most common field**, with the number of people in that field working elsewhere as an upper bound. YREG52BAS has only ten broad fields, which cannot support a claim about trained workers outside a specific trade.
- **Konjunkturinstitutet values computed but marked not publishable**, pending gate 1 decision 4 on its licence.

## 2026-10-29: Review package and Eurostat request sent; Phases 3 to 5 authorised

Chris sent the composition table and method note to the outside reviewer and to Ciaran McKenna, and sent the request for the FIGARO 2025 edition to Eurostat. He then authorised Phases 3 and 5, followed by Phase 4, to run overnight ahead of the Gate 2 go, overriding the gate sequence and the rule that the web interface waits for reviewer comments. Every result stays provisional until a composition is confirmed.

## 2026-10-30: Phase 3 judgement calls

- **Full factorial matrix.** Every combination of shock size, composition, thresholds and slack indicator: 72 runs on the 2026 edition, and 72 more on the 2025 edition when it arrives.
- **Alternative thresholds.** The brief asks for "default and alternative thresholds" without naming them. Two sets are run: lower (1% and 3%) and higher (3% and 8%). Slack quantiles stay at the median and upper quartile. For Chris to confirm.
- **Six-group aggregation.** No mapping exists in the project documents; one is proposed in `docs/gate-3-report.md` and `engine/results.py`. Water supply (E36) is placed in distribution. For the reviewer and Stephen Hinton.
- **Dependencies table** covers C16, C22, C23, C24, C25, C27 and C28, by member state programme, with no rating.
- **Plausibility references unverified.** Both documents refuse scripted downloads. Figures are entered in `engine/plausibility_refs.yaml` with `verified: false`; the stopping rule's third test is not applied until Chris checks them. The French comparison uses construction jobs in France; all three model measures are reported because the right one depends on what the official estimate counts.

## 2026-10-30: Phase 4 judgement calls

- **Local database: SQLite when `DATABASE_URL` is unset.** The local PostgreSQL password is still unknown; production uses Railway PostgreSQL. A deviation from the Phase 0 decision, for Chris to confirm or reverse.
- **Map: server-side SVG**, no JavaScript map library. Eurostat GISCO NUTS 2024 boundaries (1:20 million) are projected once by `web/tools/build_map.py` into a committed JSON file. Six fixed headline bins on a single blue ramp; the same figures are in the table beneath.
- **HTMX vendored** (1.9.12) rather than loaded from a CDN. Tailwind 4.1.11 compiled with `npm run css`; `output.css` committed.
- **Run time.** A run from the inputs page takes about ten seconds, more than the "few seconds" in the brief. No worker has been added; the page waits. For Chris to decide.
- **Shared login** from `APP_USERNAME` and `APP_PASSWORD`, Railway variables only, created at container start. `PUBLIC_READ_ONLY=true` opens results to everyone and refuses new runs.
- **Edited compositions** are written to the data volume as `user-<hash>.yaml` with status "user-defined" and labelled as user-defined shocks on every page.
- **CDM tables** are Django models with the baseline's exact field names; foreign keys are plain UUID columns so the names stay exact. The three change-request fields are in the project's own `RequirementExtension` table.
- **Data on the volume** is copied from the local machine rather than fetched again on the server, so production runs read files with the same checksums as the local runs.

## 30 October 2026: front page ("What is this?")

Chris asked for a way for the team to grasp the premise in seconds, then more depth, then the full tool. Built as the site's front page rather than a deck or video, so the figures stay tied to the stored base run and update when it is regenerated. Three layers: the question, the headline figure and the map; five animated steps (spend, supply chains, people, firms' shortage reports, rating) with Germany's construction as the worked example; links into the run pages. The EU totals and the example are an engine table, `results.overview`, written to `docs/results/overview.csv` and stored with every run, so the web app computes nothing. The runs list moves to `/runs/`.

## 30 October 2026: eurozone wording

Chris corrected "currency users" in the "what the result does not claim" list. Eurozone members are rules-bound issuers of the euro: their central banks are part of the Eurosystem, and the Treaty (Article 123 TFEU, no central bank financing of governments) binds how they spend. The method note and the site footer now say so. This changes wording, not method. `spec-v1.md` still says "currency users" (lines 97 and 328) and is left as the frozen spec; the review package already with the reviewer carries the old wording.

Follow-up the same day: `spec-v1.md` revised at Chris's request (header note, the eurozone framing paragraph, and the risks table). The framing paragraph changes substance, not only wording: the US argument for a resource score beside the deficit score now "carries over in part", beside the fiscal rules. The provisional review package was rebuilt with the corrected method note, for Chris to resend.

## 18 November 2026: review upgrades before layered review

Chris Bland, Stephen Hinton and Ciaran McKenna reviewed the tool against the Harmonica feedback of three reviewers. Verdict: keep it as a low-cost proof of concept and tighten it before layered review (Research WG, then Dirk Ehnts, then outside economists and partner organisations). No new resources or data sources. Built on branch `review-upgrades`:

- **Named limit: one shock, 27 different countries**, on the overview, run and country pages, in the footer list and in the method note, with valid and invalid comparisons.
- **How the shock is allocated**: composition line, share, amount, FIGARO industry, NACE divisions and the reason, on every run page (`results.allocation`). FIGARO has one construction industry (F, NACE 41 to 43), so the IO layer cannot split it into trades; stated as a limit. The Sweden trades come from the full stored occupation table, so insulation fitters (7123) and heat pump technicians (7126), outside the top 25, are shown.
- **Threshold reasoning** with an empirical reference: year-on-year growth of persons employed by industry and member state, 2011 to 2024, from `nama_10_a64_e`, the series already used for jobs (`sensitivity.employment_reference`, `docs/results/threshold_reference.csv`). Weighted by employment, growth of 2% or more happened in about 31% of cases and 5% or more in about 9%. Judgement: this supports 2% as noticeable but within reach and 5% as rare; the defaults are unchanged. For Chris to confirm the wording.
- **Sensitivity per run** (`engine/sensitivity.py`, stored as the `sensitivity` table): pressure grid exact by re-rating; slack grid reruns step 5 only, cached. Re-rating the base run at 1%/3% reproduces the `thresholds_test` fixture exactly. Slack variants are not yet in the robustness matrix in `engine/results.py`; for Chris to decide.
- **Jobs caveat**: firms reprioritise and households substitute, so extra persons are not hires.
- **Risk-indicator label** on every results page and as the second comment line of every CSV export; "estimated risk categories" in headings.
- **Glossary** in `engine/text/glossary.yaml`, driving the tooltips, the glossary page and `docs/glossary.md` (a test keeps them in sync). The "also used by" references are limited to sources already cited in the project; for Chris to check.
- **Executive summary and layers** on the run page and front page; a statement of where the tool sits in the policy process.
- **"What this could mean"** on country pages with tight or binding lines: options from `engine/text/responses.yaml`, labelled as options to consider, not recommendations. Wording for Chris to check.
- **For reviewers page** with the four review questions and an in-app feedback form (Chris chose this over email or GitHub issues). Feedback is stored in PostgreSQL and read at `/reviewers/feedback/` by staff accounts only (`ensure_staff_user`, `STAFF_USERNAME` and `STAFF_PASSWORD`); the shared reviewer login is not staff.
- **Specification v2** in `docs/spec-v2.md` (Chris chose a new file); `spec-v1.md` stays as the text the first reviewers saw. Two corrections: the standard composition has no building materials line, and the construction survey is monthly.
- **Open, from the feedback**: a reviewer suggested the tool may separate real resource analysis from MMT rather than anchor it. Recorded in the specification's open questions; no change to the tool.

## 19 November 2026: Ciaran's questions, data audit and the data page

Chris asked for the tool to go to the Research working group with the tool, without waiting for Dirk Ehnts, and for a data page covering the whole resource ladder up to the Doughnut limits.

- **Ciaran's questions** (Q1, Q3, Q4, Q6 to Q10) answered in the tool: the step-by-step explainer for any run; "and" for binding, "or" for tight; lines share (74%) beside the jobs headline (79%); the shock is additional and is energy-efficiency renovation of homes; percentiles as "86th percentile" with a worked example; industry columns follow the spending mix; persons beside percentages (new engine table `country_jobs`). His Q2 (another programme, such as social care) is answered by the data page and the coverage check rather than by a new spending mix.
- **Coverage check**: the allocation table and the new-run page show, for each spending line, whether a shortage series exists.
- **Data audit**, 19 November 2026: a desk audit of free data across the ladder (labour, energy, materials, ecological ceiling, social foundation), by three research passes that opened each source. Findings are in `engine/text/data_ladder.yaml`, published as `docs/data-ladder.md` and the tool's Data page. Notable: Eurostat job vacancy rates cover health and social work for 26 of 27 member states (Denmark missing), better than the specification assumed; only Sweden, of the countries checked, publishes detailed occupations by industry free; Eurostat energy and air emissions accounts cover the same 64 industries as FIGARO; the business surveys already held also record shortages of materials and equipment; there is no agreed EU floor for social deprivation indicators.
- **The verdict** on the data page is generated by the tool and labelled as a machine judgement, not in anyone's name, at Chris's request.
- **Not built**: any new resource or data source. The next steps on the data page are options for the working group.
- `docs/research-wg-briefing.md`: a one-page briefing with questions for the working group.


## 7 December 2026: Job Guarantee modeller, stage 1 (who could take a place)

Asked for by Chris: a tool that costs a Job Guarantee state by state, as a concrete alternative to universal basic income in the 2027 debate. Chris decided: the same app, as a separate tool; visible only to signed-in users until reviewed; full scope (costs, fiscal rules, supply chain, prices) in stages. The plan has eight stages; this is the first. Each entry below is a judgement call **for Chris to confirm**.

**A separate tool, not a mode of the capacity check.** The capacity check rates industries for labour shortage and says it makes no claim about fiscal space or prices. The modeller does both, so it has its own pages (`/jg/`), label, "does not claim" list (`engine/text/jg_limits.yaml`), glossary (`engine/text/jg_glossary.yaml`), assumptions and stored runs (`JGRun`, `JGRow`). The capacity check's results, run ids and pages are unchanged: its fixed test set passes, and its pages render byte for byte as before while `JG_ACCESS` is off.

**Access.** `JG_ACCESS` = `off` (default; the section 404s), `staff` or `login`. The section checks it itself, because public read-only mode lets every path through the site's login middleware. It stays `off` in production until stage 7.

**Data.** `python -m engine fetch --group jg` writes `data/processed/jg_*.parquet` (19 files) and registers each raw file in `data/checksums.txt` and `docs/data-register.md`. A second slice of `nama_10_gdp` is saved under its own name so the capacity check's file, and so its run ids, do not change. Vacancy counts are read from the `jvs_q_nace2` file the capacity check already holds. Coverage and the sum check against Eurostat's aggregates: `docs/jg/data-check.md`.

**Who is counted.** Six exclusive groups: unemployed 12 months or more, 6 to 11 months, under 6 months, part-time workers who want more hours, available but not seeking, seeking but not available. Part-timers count as the share of a full-time week they lack (full-time minus part-time usual hours, per state). Unemployed under 6 months get no place in any preset (frictional).

**Uptake presets.** Low: everyone unemployed 12 months or more and no one else, Eurostat's long-term unemployment and the rule of both European pilots (Territoires zero chomeur de longue duree, Marienthal); "6 months" matches the MMTUK paper's low case. High: all of every group except the short-term unemployed. Middle: halfway. None is measured; the pages say so. EU27, 2025: about 4.2 million full-time places (1.8% of the extended labour force) low, 10.7 million middle, 17.1 million high.

**Who they are.** Under 25, under 30 and with a degree are each worked out on their own from Eurostat's splits of each group, because Eurostat does not publish age, education and duration together. The ECB Economic Bulletin 5/2026 box is the citation for young people and AI, in place of the Cembalest interview, which is not yet checked against its transcript.

**Data quality.** Each state is graded with the capacity check's `rating.quality`: the share of its places resting on cells Eurostat flags `u`, plus a note for any counted group not published (Malta and Romania: seeking but not available). Low-reliability values are kept and shown.

**Assumptions and review.** `engine/jg/assumptions.yaml` with a source for each; reviews in `engine/jg/signoffs.yaml`, written by `python -m engine jg signoff`. A review covers the exact label, value, unit and wording, and lapses if any changes. Every run is provisional until each assumption it uses has a current review. No reviewer is named yet: an open item for Chris (the MMTUK paper's authors are the obvious first ask).

**Fixed test set.** `python -m engine jg testset` writes `tests/fixtures/expected_jg/`; `tests/test_jg.py` reruns the five cases. The run id is not compared there, because recording a review changes it without changing a figure.

## 7 December 2026: Job Guarantee modeller, stage 2 (wage, gross and net cost)

Each entry is a judgement call **for Chris to confirm**. All are assumptions in `engine/jg/assumptions.yaml`, none yet reviewed.

**The wage.** Default: the national statutory minimum wage, twelve times Eurostat's monthly figure (which Eurostat already adjusts where 14 payments are made: checked against its metadata, `earn_minw_esms`). Austria, Denmark, Finland, Italy and Sweden have no statutory minimum; there the place pays 60% of the median full-time wage, the reference value in Directive (EU) 2022/2041, Art. 5(4). Collective agreements there often set higher floors. Other options: 60% of the median everywhere, or a chosen share. The median is the 2022 Structure of Earnings Survey (firms of 10 or more), uprated by wages and salaries per person in work, times usual full-time hours times 52.

**Employer contributions and tax at the place's wage.** From Eurostat's tax and benefit model (`earn_nt_net`, single person without children), interpolated between 50%, 67%, 80%, 100%, 125% and 167% of the average wage, and the 50% case below that (most minimum wages are below it). This picks up low-pay cuts to employer contributions (France: 3.7% at the minimum wage). Employer contributions go to social security funds inside general government, so they count as coming straight back.

**Benefits no longer paid.** First tried: ESSPROS unemployment spending per unemployed person receiving a benefit. Rejected: it gave EUR 45,000 to 71,000 a recipient in Germany, Italy and the Netherlands, because the function includes far more than benefits to people the labour force survey counts as unemployed. Used instead: the OECD tax-benefit model's net replacement rate (`DSD_TAXBEN_NRR`, all 27 states, Denmark and the Netherlands to 2024), single person, previous pay two thirds of the average wage, with social assistance, without housing benefit, at the group's months out of work (the long-term unemployed at their own mix of 12 to 17, 18 to 23, 24 to 47 and 48 months or more), times the share of the group receiving a benefit (`lfsa_ugadra`; where Eurostat withholds it, 100% minus the share not receiving one). OECD data are CC BY 4.0, which settles the redistribution question in the plan's open items. Part-timers and people outside the labour force save nothing: likely an understatement. ESSPROS spending is shown beside the cost, for comparison only.

**Taxes on extra spending.** Participants' gain (net pay minus any benefit lost), times 90% spent (a judgement), times taxes on products over household consumption (an upper-end rate). First round only.

**Non-wage costs.** Low 8% of the wage bill (the MMTUK paper's capital allowance), middle 15%, high 25% (judgements).

**Not netted.** Health savings, the value of the work, later rounds of spending, and the MMTUK paper's method check: reproducing its UK figures needs the authors' workbook (open item).

**Result, for reading only (2025, minimum wage, middle non-wage costs).** EU27 net cost to general government: 0.29% of GDP at low uptake, 0.84% middle, 1.39% high; gross 0.56%, 1.50%, 2.44%. EU spending on the unemployment function is 1.07% of GDP.

## 7 December 2026: Job Guarantee modeller, stage 3 (try your own figures)

Each entry is a judgement call **for Chris to confirm**.

**One slider per group, not one uptake slider.** `/jg/explore/` has a slider for the share of each of the six groups taking a place (steps of 5 points), with buttons that set all six to a preset, plus the wage, the share of the median and the non-wage costs. The figures below follow each move (HTMX, 200 ms after the last change). The preview runs the engine and shows its tables; it saves no file and stores no row. Only "Save as run" keeps a run, which then has every source and download like any other.

**A preset's rates give the preset's run.** If the six rates are exactly a preset's, saving gives that preset's run (same run id as the overview's), not a custom one. Any other mix is a custom run listing all six rates, and is provisional because nobody has reviewed those rates. The "long-term from 6 or 12 months" choice only changes what the preset buttons set (the 6 to 11 months group); a custom run's page no longer shows it.

**Live: places and cost only.** The fiscal-rule comparison and the price formula join the preview when their stages land. The supply-chain and price trace stay on saved runs: they need the input-output tables.

**Speed.** Every table the engine reads is now indexed once per process (`engine/jg/data.py:lookup`), which took a run from about 0.9 s to 0.1 s and makes the preview feel live.

## 7 December 2026: Job Guarantee modeller, stage 4 (fiscal rules, evidence, poverty line)

Each entry is a judgement call **for Chris to confirm**.

**The deficit with the net cost added.** Each state's latest deficit (Eurostat's excessive deficit procedure notification, 2025) plus this run's first-year net cost, both as shares of GDP. A sum to set the cost beside the 3% reference value, never called a forecast. EU27, middle uptake: deficit 3.1% of GDP, 3.9% with the net cost.

**Net expenditure as a range.** The rules' yearly measure counts spending, not the balance, so tax coming back does not help: the upper figure is the gross cost, the lower takes off benefits no longer paid (if the Commission counts them as structural savings). Employer contributions are counted in both; whether they would be netted off is still open.

**Procedure status and the defence clause, by hand.** `engine/jg/fiscal_rules.yaml`, researched today with sources, `verified: false`. Ten states under an excessive deficit procedure (Romania, Belgium, France, Italy, Hungary, Poland, Slovakia, Austria, Finland, Bulgaria; Malta's closed 12 June 2026). The defence escape clause is active for 19 states; the Austrian, Spanish and Italian dates are not yet confirmed in a Council text. The Council's website refused automated reading, so Council facts come from its register, EUR-Lex, Commission pages and the press.

**Euro and non-euro wording.** Euro states: "rules-bound issuers of the euro"; fines under the procedure apply to them. The six others issue their own currency and are bound by the same rules, without fines; the Council can still suspend EU funding for any state.

**NAWRU as people.** AMECO's NAWRU times its labour force: the people the Commission's own method treats as unemployed at stable wage growth. EU27 2025: about 14.2 million, against 4.2 million long-term unemployed. Later AMECO years are forecasts, flagged `f`.

**Poverty line.** Net pay in a place against Eurostat's at-risk-of-poverty threshold for a single adult. At the minimum wage, nine states fall below it (Bulgaria, Cyprus, Estonia, Croatia, Luxembourg, Latvia, Malta, Slovenia, Slovakia); Austria is just above it.

**Evidence.** `engine/jg/evidence.yaml`: TZCLD (net cost EUR 11,300 to 13,700 per full-time job, 40 to 50% of gross; made permanent 30 November 2026), Marienthal (EUR 29,841 gross a participant; net public cost about EUR 237 a month in the 2026 evaluation), Germany's section 16i, Berlin's Solidarisches Grundeinkommen, Wallonia's TerritoiR'ES, Hungary's public works as what a Job Guarantee is not, and SURE, the Commission study and the ESF+ call as EU precedents. Shown beside the figures, never used in one. Berlin and Wallonia are `unconfirmed` (cost figures conflict or are missing).

## 7 December 2026: Job Guarantee modeller, stage 5 (where the spending lands)

Each entry is a judgement call **for Chris to confirm**.

**Two refactors, no change to the capacity check.** `shock.spend_vector` (the purchase-to-demand step) and `pipeline.assess` (steps 3 to 7) are now functions the Job Guarantee modeller calls. The capacity check's fixed set gives identical results. The membership masks in `assess` are now computed once instead of line by line: the same elements in the same order, so identical sums, and its fixed set runs in half the time.

**What goes in.** The wages buy nothing from industry: the work is the Job Guarantee's own output. What goes in is (a) the non-wage costs less a 40% staff share, split by a proposed list in `engine/jg/purchases.yaml` (tools, materials, vehicles, premises, energy, transport, hire, office services, IT, insurance, training), each split between home and abroad by the capacity check's own rule; and (b) participants' extra spending (90% of their gain in net income), spread like the state's household consumption in FIGARO. All 27 programmes run at once, as in the capacity check's "simultaneous" setting.

**The list of purchases is a proposal.** `status: proposed`: every saved run says so in its provisional reasons until it is reviewed.

**Unrated jobs.** Much of the spending lands on property, retail, food and other services with no business survey answer on shortage, so 36% to 66% of each state's extra jobs are unrated and every grade is "poor". The capacity check's grade rule is used unchanged; the page explains it.

**Result, for reading only (2025, middle uptake, minimum wage).** About EUR 159 billion a year of purchases and participants' spending across the EU, needing about 1.7 million extra jobs (0.16 per place); a median of 45% of them on lines rated tight or binding.

**Where participants could move on to.** Each state's page lists its industries where firms report labour shortage above the usual level: the capacity check's own measure, as the buffer stock's exit route.

**Live preview.** Leaves the supply chain out (`pipeline.run(params, supply=False)`); the run id is unchanged, and saved runs have it.

## 7 December 2026: Job Guarantee modeller, stage 6 (prices)

Each entry is a judgement call **for Chris to confirm**.

**Zero at the minimum wage, by construction.** A place paying the floor already in force (the statutory minimum, or 60% of the median where there is none) makes no employer raise pay, so no cost rise passes into prices through wages. The page says so instead of showing a row of zeros as a finding.

**Above the floor: who gets a rise.** Eurostat publishes the share of employees under the low-pay line (two thirds of the national median) by industry section (Structure of Earnings Survey 2022), not the spread of their pay. They are taken as spread evenly from the floor to the line; each one paid less than a place is raised to it. Nobody above the line is counted (a lower bound when a place pays more than the line). Pay bill rise = share affected times average rise over the national median wage. No productivity offset: a one-off change in the price level.

**Traced through supply chains.** `engine/prices.py`, a port of the UK resource check's price model to FIGARO: the 27 states' 64 industries solved together (1,728 lines), imports from outside the EU at unchanged prices, full pass-through (an upper end, the `price_pass_through` assumption), every state's floor at once, each state's household basket from FIGARO's household column (basic prices; real estate includes imputed rent). The model is built once into `data/processed/prices_2026_y2024.npz` (the price cache, 24 MB), which must be copied to the server: building it needs more memory than a web worker has.

**Result, for reading only (2025, 60% of the median everywhere).** EU household prices up about 0.05%; the largest is Estonia, about 0.35%, where a place pays a third more than the minimum wage and a fifth of employees are low paid. Cost pass-through estimates, not an inflation forecast.

**Live preview** shows each state's pay bill rise (the formula), not the trace.

## 7 December 2026: Job Guarantee modeller, stage 7 (method note, opening to signed-in users)

Each entry is a judgement call **for Chris to confirm**.

**Method note** in `docs/jg/method-note.md`, linked from every page's footer: what is counted, the formulas, the headline figures for reading only, and what is open for review. The glossary gains "Provisional" and "Excessive deficit procedure".

**Opened to signed-in users** (`JG_ACCESS=login`) as the brief asked ("visible only to signed-in users until reviewed"): every run is still marked provisional, since no assumption has a named reviewer yet. Signed-in means the site's own login and members arriving from the Modern Money Lab Europe Labs page. Nothing is public.

**Labs card** on modernmoneylab.eu: the Job Guarantee modeller is listed as a second entry under Capacity Check Europe, through the same signed hand-off.

## 7 December 2026: Job Guarantee modeller, stage 8a (over the years)

Each entry is a judgement call **for Chris to confirm**.

**The same settings in every year from 2009.** Each stored run gains a `history` table: the run's settings applied to every year from 2009 to the run's year, each year with its own labour force survey, wage floor, tax and benefit figures, GDP and deficit. It shows the programme as an automatic stabiliser: in the middle preset, EU places rise from 14.5 million in 2009 to 20.9 million in 2014 and fall to 10.7 million in 2025; the EU net cost falls from 1.43% of GDP in 2015 to 0.84% in 2025; Greece's from 4.0% to 1.4%.

**Costs from 2015 only, blank before.** Eurostat's tax and benefit model, the OECD replacement rates and social protection spending start in 2015. Earlier costs could be estimated from 2015 rates, but that would mix a guess into the crisis years that matter most, so they are left blank and say why.

**Today's euro area in every year,** as the aggregates are sums of today's 21 states. Supply chains and prices stay for the latest year only (one input-output table).

**A method stamp in the run id** (`pipeline.METHOD`): a stored run is reused only while its parameters, files and the set of tables it holds are unchanged. Every run id changed once; no figure did.

## 7 December 2026: Job Guarantee modeller, stage 8b (regions)

Each entry is a judgement call **for Chris to confirm**.

**Long-term unemployment by NUTS 2 region** (`lfst_r_lfu2ltu`, NUTS 2024, ages 15 to 74), table `regions` on every run, a map page (`/jg/run/<id>/regions/`), a top ten on the run page and each state's regions on its country page. It is the only one of the six groups Eurostat publishes by region, so the page says these are places for the long-term unemployed, not all places. Highest in 2025: Ceuta, Melilla and Mayotte (15 to 16% of the active population), then Dytiki Ellada (10%), Guadeloupe, Campania (8.1%) and Sicilia (7.6%).

**Suppressed regions.** A region whose latest figure is suppressed falls back to its latest figure within four years, with the year shown; with none, it is grey on the map and listed. Where many small regions are suppressed the regions add up to less than the national figure: Germany about 83%, Poland about 90%; France, Italy and Spain within 5%.

**Map** from Eurostat GISCO NUTS 2024 at 1:20 million (`web/tools/build_map.py --regions`), rounded to whole kilometres (77 KB). The eight outermost regions outside the map frame are listed under it. Colours: six bands of the rate (under 1%, 1 to 2, 2 to 3, 3 to 5, 5 to 8, 8% or more) on the capacity map's blue ramp.

## 7 December 2026: Job Guarantee modeller, a reviewed figure for each state

Each entry is a judgement call **for Chris to confirm**.

**One reference figure per state**: middle uptake, the national minimum wage, middle non-wage costs, the latest survey year (the default run). A named reviewer who knows the state checks 22 values against national sources (the six groups, the minimum and median wage, employer and employee tax rates, benefit coverage and replacement rate, indirect tax, spending on unemployment, GDP, deficit, debt, and the places and costs that result) and the review is recorded with `python -m engine jg review-state <CODE> --by "Name, organisation" --on YYYY-MM-DD` in `engine/jg/state_reviews.yaml`.

**A review lapses when any checked value changes** (a fingerprint of the 22 values), so new data or a changed assumption sends the state back for review; the page then shows who reviewed it and the net cost they saw.

**Separate from the assumption sign-offs.** A state review covers that state's inputs; the sign-offs cover the method. A run stays provisional until every assumption it uses is signed off, whatever the state reviews say.

**No state is reviewed yet.** Reviewers are needed: ideally someone in each state who knows its benefit system (for example, the French employer rate at the minimum wage is 3.7% because of the general reduction in contributions, which a French reviewer should confirm).
