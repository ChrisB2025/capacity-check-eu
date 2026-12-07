# Job Guarantee modeller: method note

Capacity Check Europe, the Job Guarantee modeller. Draft for review, 7 December 2026. Open to signed-in users only until the assumptions are reviewed. Every term is defined in the [glossary](glossary.md); every judgement call is dated in [decisions.md](../decisions.md), marked "for Chris to confirm"; the data behind each figure is listed state by state in the [data check](data-check.md).

## The question

If each of the 27 member states offered a paid, voluntary job at a set wage to everyone who wanted one, how many people might take a place, what would it cost, how much of the cost comes back to the public accounts in the same year, how does that sit beside the EU fiscal rules, where does the spending land in the economy, and what could it do to prices?

The modeller answers state by state, with EU and euro area sums. It is a separate tool from the capacity check, with its own label and limits, because it does what the capacity check says it does not: it puts a cost beside the public accounts.

## What the result claims and does not claim

- It counts the people who could take a place from the labour force survey. It does not know how many would, which is why it shows three uptake presets and the source of every rate.
- It works on paper, state by state. It does not say how places would be created, run or matched to people; the European pilots show that takes years of local work.
- It treats the places as additional work. It does not model jobs displaced in firms or public services, nor people moving on to other jobs over time.
- The fiscal comparison is a static sum: the latest deficit plus one year's net cost. It is not a forecast of any budget.
- The price figures are cost pass-through estimates, not an inflation forecast.
- Figures for small states and small groups often rest on survey cells Eurostat flags as of low reliability; each state's grade says how much.

Member states using the euro are rules-bound issuers of the euro: the Treaty and the fiscal rules limit how they spend, and the modeller takes those rules as given. The six states outside the euro issue their own currencies and are bound by the same fiscal rules; the pages word each case separately.

## 1. Who could take a place

Six exclusive groups from the EU labour force survey, latest year (2025):

| Group | Source |
| :-- | :-- |
| Unemployed 12 months or more | `une_ltu_a` (Eurostat's long-term unemployed) |
| Unemployed 6 to 11 months | `lfsa_ugad`, duration band |
| Unemployed less than 6 months | all unemployed less the two above |
| Part-timers who want more hours | `lfsi_sla_a`, counted as the hours they lack (full-time equivalents from `lfsa_ewhun2`) |
| Available but not seeking work | `lfsi_sla_a` |
| Seeking but not available | `lfsi_sla_a` |

Each group has its own uptake rate. Three presets:

- **Low:** the long-term unemployed only, the eligibility rule of both the French and the Austrian pilots. A 6-month threshold is offered to match the MMTUK paper.
- **High:** every group except the short-term unemployed, who are treated as between jobs.
- **Middle:** halfway between.

A reader can set any rate on the "Try your own figures" page; such a run is marked provisional. Places are set beside the labour force and beside open jobs (`jvs_q_nace2`, mean of four quarters).

**Who they are.** The shares under 25 and under 30 and the share with tertiary education are shown per group. Eurostat does not publish the cross of age, education and duration, so they are shown side by side, not combined. A youth panel adds NEET rates (`edat_lfse_20`) and employment in information and communication and in professional services, the two industries the ECB names as most exposed to automation (Economic Bulletin 5/2026; the cause of the fall is not established there).

## 2. The wage

One wage for every place in a state, because a single floor is what anchors pay and prices. Options:

- **The national minimum wage:** twelve times Eurostat's monthly figure (`earn_mw_cur`, which already folds in 13th or 14th month payments). Austria, Denmark, Finland, Italy and Sweden have no statutory minimum; there the wage is 60% of the median.
- **60% of the median:** in every state, the reference value named in the Adequate Minimum Wages Directive.
- **A share of the median** the reader chooses (provisional).

The median is the weakest wage input: the Structure of Earnings Survey 2022 (firms of ten or more, `earn_ses_pub2s`), uprated by national accounts growth in pay per person in work and made annual with usual full-time hours.

## 3. Gross and net cost

**Gross cost** = wage bill + employer social contributions + non-wage costs (supervision, materials, premises: 8%, 15% or 25% of the wage bill).

**Net cost to general government** = gross cost minus what comes back to the same accounts within the year:

1. employer contributions, paid to social security funds, which are part of general government;
2. the employee's income tax and contributions, net of in-work benefits (Eurostat's tax and benefit model, single person without children, at the nearest wage);
3. unemployment benefits no longer paid: the share of each group receiving one (`lfsa_ugadra`) times the OECD net replacement rate for its length of unemployment;
4. taxes on products on the extra spending from participants' gain in net income (90% spent).

`net = gross - (1 + 2 + 3 + 4)` holds row by row; the tests check it. Health savings, the value of the work and second-round effects of spending are listed, not netted. What each state already spends on unemployment (`spr_exp_func`) is shown beside the gross cost.

**Headline (2025 data, national minimum wage, middle non-wage costs, for reading only):**

| Uptake | Places, EU | Gross cost | Net cost | Net per place |
| :-- | --: | --: | --: | --: |
| Low | 4.2 million | EUR 105bn (0.56% of GDP) | EUR 55bn (0.29%) | EUR 13,000 |
| Middle | 10.7 million | EUR 282bn (1.50%) | EUR 159bn (0.84%) | EUR 14,900 |
| High | 17.1 million | EUR 460bn (2.44%) | EUR 263bn (1.39%) | EUR 15,400 |

At 60% of the median everywhere the costs are 3 to 4% higher.

## 4. The fiscal rules

- **Deficit and debt:** Eurostat's excessive deficit procedure notification (`gov_10dd_edpt1`), set beside the 3% and 60% reference values, with the latest deficit plus the first year's net cost.
- **Net expenditure,** the rules' operational measure (Regulation (EU) 2024/1263, Art. 2(2)), counts spending, not the balance. The upper figure is the gross cost; the lower takes off the benefits no longer paid, in case the Commission treats them as savings. How employer contributions would count is an open question.
- **Procedure status and the defence escape clause:** hand-kept in `engine/jg/fiscal_rules.yaml` with sources and dates (ten states under the procedure; 19 with the defence clause, up to 1.5% of GDP a year to 2028, three dates unconfirmed).
- **NAWRU:** AMECO's estimate of the unemployment rate the Commission's method treats as consistent with stable wage growth, times the labour force: the people the rules' own method counts as necessary unemployed, beside the low-uptake places.
- **Poverty line:** a participant's net pay beside Eurostat's at-risk-of-poverty threshold for a single adult (`ilc_li01`).

## 5. Where the spending lands

The places buy things as well as paying wages. Per state, two kinds of demand go through the capacity check's own input-output model (FIGARO 2026 edition, 2024 table) and its shortage ratings, all 27 programmes at once:

1. what the non-wage costs buy, by the lines in `engine/jg/purchases.yaml` (proposed, not yet reviewed: runs that use it are provisional);
2. what participants spend from their gain in net income, spread like the state's household consumption.

The wages themselves buy no output: the work done is the programme's own production. The page shows the industries and states the demand reaches and how much of the extra employment falls on lines already rated tight or binding. Public administration, education, care, property and retail have no survey shortage answer, so a large share of jobs is unrated and most grades are "poor"; the page says so.

## 6. Prices

**At the minimum wage the effect is zero by construction:** a place paying the floor already in force makes no employer raise pay. Above it:

- Eurostat publishes the share of employees under the low-pay line (two thirds of the median) by industry section (`earn_ses_pub1n`), not the spread of their pay. They are taken as spread evenly from the floor to the line, and each one paid less than a place is raised to it. Nobody above the line is counted, so a wage above the line gives a lower bound.
- Pay bill rise = share affected times average rise over the median wage; no productivity offset (a one-off change in the price level).
- Each line's direct cost rise (pay bill rise times its pay per euro of output) is traced through a Leontief price model over the EU's 1,728 industry lines (`engine/prices.py`), imports from outside the EU at unchanged prices, full pass-through (an upper end), every state's floor at once, then priced in each state's household basket.

At 60% of the median everywhere: EU household prices up about 0.05%; the largest, Estonia, about 0.35%.

## 7. Over the years

Every stored run also applies its settings to each year from 2009 to the run's year, each year with its own survey, wage floor, tax and benefit figures, GDP and deficit: the programme as an automatic stabiliser. Places are counted from 2009; costs from 2015, the first year of the tax and benefit figures, and are left blank before. In the middle preset, EU places rise from 14.5 million in 2009 to 20.9 million in 2014 and fall to 10.7 million in 2025; the EU net cost falls from 1.43% of GDP in 2015 to 0.84% in 2025. Each past year is costed as if the programme had existed that year; the table does not model how it would have changed the years after. Supply chains and prices are for the latest year only.

## 8. Regions

Eurostat publishes only one of the six groups by region: people unemployed 12 months or more (`lfst_r_lfu2ltu`, NUTS 2024). The regional page maps their share of the active population in every NUTS 2 region, with the number of people and their share of the state's total. Every preset offers this whole group a place, so the map shows where places for the long-term unemployed would be needed, not where all places would be. Small regions are often flagged as of low reliability or suppressed; a suppressed region falls back to its latest figure within four years, and where many are suppressed the regions add up to less than the national figure (Germany about 83%).

## 9. Evidence from Europe

`engine/jg/evidence.yaml` sets the modeller's figures beside six schemes and three EU precedents, each with sources and a status (confirmed or unconfirmed): France's Territoires zéro chômeur de longue durée, Austria's Marienthal guarantee, Germany's section 16i and Berlin's Solidarisches Grundeinkommen, Wallonia's TerritoiR'ES, Hungary's public works (what a Job Guarantee is not), SURE, the Commission's 2024 study and the ESF+ call on long-term unemployment. Nothing in the file enters a calculation. The French scientific committee's net cost per full-time job (EUR 11,300 to 13,700) and Marienthal's (about EUR 2,800 a year) are the figures to set beside this modeller's net cost per place.

## Reproducibility

- A run is fully described by its parameters, `assumptions.yaml`, `signoffs.yaml`, the hand-kept YAML files, the checksums of every data file it reads and a method stamp that changes whenever the tables a run holds change. The run id is a hash of all of them, so the same inputs always give the same id.
- A run is **provisional** while any assumption it uses lacks a valid sign-off, an uptake rate or wage share departs from a preset, or `purchases.yaml` is unreviewed. Sign-offs: `python -m engine jg signoff <key> --by "Name, organisation" --on YYYY-MM-DD`; a sign-off lapses when the assumption's value or wording changes.
- **A reviewed figure for each state:** each state's reference figure (middle uptake, national minimum wage, middle non-wage costs, latest year) becomes a reviewed figure once a named reviewer has checked its 22 inputs and results against national sources: `python -m engine jg review-state <CODE> --by "Name, organisation" --on YYYY-MM-DD`, kept in `engine/jg/state_reviews.yaml`. A review lapses when any checked value changes. The State reviews page lists every state's status.
- Fixed test set: `python -m engine jg testset`, fixtures in `tests/fixtures/expected_jg/`.
- Commands: `python -m engine jg run|assumptions|signoff|datacheck|testset|glossary`.

## Open for review

- Named reviewers for every assumption (none is signed off yet), and a reviewer for each state's figure (none reviewed yet).
- The list of what places buy (`purchases.yaml`).
- How employer contributions count under the net expenditure rule.
- Three defence clause dates (Austria, Spain, Italy) and the Berlin and Wallonia evidence.
- The method check against the MMTUK paper's workbook (not yet in hand).
- The tool's name.
