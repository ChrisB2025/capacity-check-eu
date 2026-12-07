# Job Guarantee modeller: glossary

Generated from `engine/text/jg_glossary.yaml` by `python -m engine jg glossary`; edit that file, not this one. The same text drives the tooltips and the glossary page of the Job Guarantee section.

**Estimates from published data under named assumptions: what a Job Guarantee could involve, not a forecast of what any government will do.**

## The idea

### Job Guarantee

A standing public offer of paid work, at a set wage and with normal employment rights, to anyone who wants a job and cannot find one. Places are created locally in work that meets unmet needs: care, the environment, local public services, culture, research. Taking a place is voluntary and does not replace benefits for people who cannot work.

*Why it matters.* It answers unemployment with paid work rather than with an income alone, and the number of places rises in a downturn and falls as private hiring picks up, without a new decision each time.

*Limit.* No European country runs one for everyone. France's Territoires zero chomeur de longue duree and Austria's Marienthal pilot offered jobs to the long-term unemployed of particular places; this tool scales the idea to every member state on paper.

*Source.* [MMTUK, A counter-inflationary Job Guarantee for the United Kingdom (February 2026)](https://mmtuk.pages.dev/Research/Job_Guarantee/20260222-A_counter-inflationary_job_guarantee_for_the_UK-v1.pdf): sections 2 and 5, design features and what qualifies as a Job Guarantee job.

### Provisional

A run whose figures rest on something not yet reviewed: an assumption without a named reviewer's sign-off, an uptake rate or wage share the reader set, or the list of what the places buy.

*Why it matters.* Every figure can be traced, but not every choice behind it has been checked by someone outside the project. The page says which.

*Limit.* A sign-off lapses as soon as the assumption's value or wording changes.

*Source.* [Capacity Check Europe, Job Guarantee modeller method note](https://github.com/ChrisB2025/capacity-check-eu/blob/main/docs/jg/method-note.md): section Reproducibility.

### Reviewed figure

A member state's figure at the reference settings (middle uptake, the national minimum wage, middle non-wage costs, the latest year) whose inputs a named reviewer who knows that state has checked against national sources: the people in each group, the wage, tax and benefit rates, spending on unemployment, the deficit and the result.

*Why it matters.* Eurostat's harmonised figures can miss national rules, such as reduced employer contributions at the minimum wage or benefits outside the unemployment insurance system. A reviewer who knows the state catches them.

*Limit.* The review lapses as soon as any checked value changes, with new data or a changed assumption. It covers the state's inputs, not the method: the assumptions have their own sign-offs.

*Source.* [Capacity Check Europe, Job Guarantee modeller method note](https://github.com/ChrisB2025/capacity-check-eu/blob/main/docs/jg/method-note.md): section Reproducibility.

## Who could take a place

### Labour market slack

Everyone who wants work and does not have enough of it: the unemployed, part-time workers who want more hours, people available to work but not looking, and people looking but not yet able to start.

*Why it matters.* The unemployment rate counts only the first group. Slack is the fuller measure of people a Job Guarantee could employ.

*Limit.* In the capacity check, "slack" means something else: a survey signal of labour shortage in an industry. The two tools keep the words apart.

*Source.* [Eurostat, Labour market slack (lfsi_sla_a)](https://ec.europa.eu/eurostat/statistics-explained/index.php/Labour_market_slack_-_employment_supply_and_demand_mismatch): the four groups and the extended labour force, annual.

### Extended labour force

The labour force (people in work plus the unemployed) plus the people available but not seeking and those seeking but not yet available.

*Why it matters.* Places are shown as a share of it, so states of different sizes can be compared.

*Source.* [Eurostat, Labour market slack (lfsi_sla_a)](https://ec.europa.eu/eurostat/databrowser/view/lfsi_sla_a/default/table): unit PC_ELF, percentage of the extended labour force.

### Long-term unemployed

People unemployed for 12 months or more. The tool also splits out those unemployed for 6 to 11 months and for less than 6 months.

*Why it matters.* The longer people are out of work, the less likely they are to find a job unaided and the more the gap damages health and future earnings. Both European pilots were open to people out of work for a year or more.

*Source.* [Eurostat, Long-term unemployment (une_ltu_a)](https://ec.europa.eu/eurostat/databrowser/view/une_ltu_a/default/table): LTU, ages 15 to 74, thousands.

### Part-time, want more hours

Part-time workers who want to work more hours and could start them. Eurostat calls them underemployed part-time workers.

*Why it matters.* They keep their job and take the rest of a full-time week in the programme, so each counts as part of a place.

*Limit.* Eurostat does not publish how many extra hours they want. The tool uses the gap between usual full-time and part-time hours in each state.

*Source.* [Eurostat, Labour market slack (lfsi_sla_a)](https://ec.europa.eu/eurostat/databrowser/view/lfsi_sla_a/default/table): UEMP_PT, ages 15 to 74.

### Available, not seeking

People who want work and could start within two weeks but are not looking, many because they have given up expecting to find any.

*Why it matters.* A standing offer of work could reach people the unemployment count misses, which is why the high preset includes them.

*Source.* [Eurostat, Labour market slack (lfsi_sla_a)](https://ec.europa.eu/eurostat/databrowser/view/lfsi_sla_a/default/table): NSEEK_AVL, ages 15 to 74.

### Seeking, not yet available

People looking for work who cannot start within two weeks, for example because they are finishing a course or arranging care.

*Why it matters.* They are close to the labour market and could take a place once free.

*Limit.* Malta and Romania do not publish this group.

*Source.* [Eurostat, Labour market slack (lfsi_sla_a)](https://ec.europa.eu/eurostat/databrowser/view/lfsi_sla_a/default/table): SEEK_NAVL, ages 15 to 74.

### Uptake

The share of each group assumed to take a place. Three presets (low, middle, high) set a rate for each group; the custom setting lets the reader set their own.

*Why it matters.* How many people would join is the least certain number in any costing of a Job Guarantee, so the tool shows a range and the source of every rate rather than one figure.

*Limit.* The presets follow the MMTUK paper's scenarios. No programme open to all these groups has run in Europe, so none of the rates is measured.

*Source.* [MMTUK, A counter-inflationary Job Guarantee for the United Kingdom (February 2026)](https://mmtuk.pages.dev/Research/Job_Guarantee/20260222-A_counter-inflationary_job_guarantee_for_the_UK-v1.pdf): section 9.1 and Table 9, the low and high uptake scenarios.

### Place

One full-time job in the programme for a year. A part-time worker who wants more hours fills part of a place.

*Why it matters.* Costs are worked out per place, so places, not people, drive the cost.

*Source.* [Eurostat, Average number of usual weekly hours of work (lfsa_ewhun2)](https://ec.europa.eu/eurostat/databrowser/view/lfsa_ewhun2/default/table): full-time and part-time hours, all industries.

### Region (NUTS 2)

The EU's standard regions of 800,000 to 3 million people, such as Campania in Italy or Andalucía in Spain. Small states (Cyprus, Estonia, Latvia, Luxembourg, Malta) are one region each.

*Why it matters.* A Job Guarantee would be run locally; the national figure hides regions where long-term unemployment is several times the average.

*Limit.* Only the long-term unemployed are published by region, and small regions often carry Eurostat's low reliability flag or no figure.

*Source.* [Eurostat, Long-term unemployment by NUTS 2 regions (lfst_r_lfu2ltu)](https://ec.europa.eu/eurostat/databrowser/view/lfst_r_lfu2ltu/default/table): NUTS 2024, ages 15 to 74.

### People per open job

People in labour market slack for each job vacancy firms report.

*Why it matters.* Where there are many people for each open job, existing hiring cannot absorb them, which is the gap a Job Guarantee fills.

*Limit.* Firms do not report every opening, so this overstates the gap somewhat. Denmark, Estonia and Italy publish no count of vacancies for 2025.

*Source.* [Eurostat, Job vacancy statistics (jvs_q_nace2)](https://ec.europa.eu/eurostat/databrowser/view/jvs_q_nace2/default/table): JOBVAC, industries B to S, mean of four quarters.

### Low reliability

Eurostat's flag for survey estimates based on few respondents. The tool keeps these values and grades each state by the share of its places that rest on them: good (10% or less and nothing missing), limited (up to a third, or a group missing), poor (more).

*Why it matters.* Small states and small groups give the least certain figures, and a reader should see where they are.

*Source.* [Eurostat, Labour force survey methodology](https://ec.europa.eu/eurostat/statistics-explained/index.php/EU_labour_force_survey_-_methodology): reliability limits and flag u.

## What it costs

### The wage

What a full-time place pays before tax: by default the national statutory minimum wage, or 60% of the median full-time wage where there is no statutory minimum (Austria, Denmark, Finland, Italy, Sweden). The reader can choose 60% of the median everywhere, or another share.

*Why it matters.* Paying the floor wage means the programme does not bid workers away from other employers, and the wage becomes the price anchor the MMTUK paper describes. It is also the single biggest driver of the cost.

*Limit.* The median is from the 2022 earnings survey, uprated; collective agreements in the five states without a statutory minimum often set higher floors.

*Source.* [Eurostat, Minimum wages (earn_mw_cur); Directive (EU) 2022/2041 on adequate minimum wages](https://eur-lex.europa.eu/eli/dir/2022/2041/oj): monthly minimum wages, half-yearly; Article 5(4), 60% of the gross median wage.

### Gross cost

Everything the places cost to run for a year: the wages, the employer's social contributions on them, and non-wage costs such as supervision, materials, equipment and premises.

*Why it matters.* It is the spending line a budget would show, and roughly what the EU's net expenditure rule would count.

*Source.* [Eurostat, Annual net earnings (earn_nt_net)](https://ec.europa.eu/eurostat/databrowser/view/earn_nt_net/default/table): total labour cost against gross wage, single person without children.

### Net cost to government

The gross cost minus what comes back to general government within the year: employer contributions (paid to social security funds, which are part of government), the employee's income tax and contributions net of in-work benefits, unemployment benefits no longer paid, and taxes on the extra spending.

*Why it matters.* It is the change in the government deficit the programme would make in its first year, before any longer-term effects.

*Limit.* It does not count health savings, the value of the work done, or second-round effects of the spending, and it saves nothing for people outside the labour force who may receive minimum income.

*Source.* [Eurostat, Annual net earnings (earn_nt_net); OECD tax-benefit model, net replacement rates](https://data-explorer.oecd.org/vis?df[ds]=dsDisseminateFinalDMZ&df[id]=DSD_TAXBEN_NRR%40DF_NRR&df[ag]=OECD.ELS.JAI): single person without children; net household income during unemployment.

### Automatic stabiliser

Spending that rises by itself when the economy weakens and falls as it recovers, without a new decision. A Job Guarantee is one: more people take a place when jobs are scarce, fewer when firms are hiring.

*Why it matters.* Running the same settings back to 2009 shows the size of the swing in each state, through the euro crisis and the pandemic.

*Limit.* Each past year is costed on that year's figures, as if the programme had existed; it does not model how a programme would have changed the years that followed.

*Source.* [Eurostat, Labour market slack (lfsi_sla_a)](https://ec.europa.eu/eurostat/databrowser/view/lfsi_sla_a/default/table): annual, 2009 to 2025.

### Net replacement rate

Net income while unemployed as a share of net pay in the previous job, from the OECD's tax-benefit model, for a single person without children who earned two thirds of the average wage. It falls as unemployment benefits run out and social assistance takes over.

*Why it matters.* It gives the benefit a participant stops receiving on taking a place, at the length of time they have been out of work.

*Limit.* Only the share of each group the labour force survey finds receiving a benefit counts. Housing benefit is left out, because it often continues at low pay.

*Source.* [OECD, Benefits in unemployment, share of previous income (DSD_TAXBEN_NRR)](https://data-explorer.oecd.org/vis?df[ds]=dsDisseminateFinalDMZ&df[id]=DSD_TAXBEN_NRR%40DF_NRR&df[ag]=OECD.ELS.JAI): single person without children, previous earnings 67% of the average wage, with social assistance, without housing benefit.

### Spending on unemployment now

What each state already spends on the unemployment function of social protection: benefits, redundancy payments, early retirement for labour market reasons and related support, as a share of GDP.

*Why it matters.* It shows the scale of what governments already pay because people are out of work, beside the cost of employing them.

*Limit.* Only part of it would stop: the tool nets off just the benefits of participants who receive one.

*Source.* [Eurostat, Expenditure on social protection by function (spr_exp_func)](https://ec.europa.eu/eurostat/databrowser/view/spr_exp_func/default/table): function UNE, million euros.

## Young people

### NEET rate

The share of people aged 15 to 29 who are neither in employment nor in education or training.

*Why it matters.* It counts young people the unemployment rate can miss, including those not looking for work.

*Source.* [Eurostat, Young people neither in employment nor in education and training (edat_lfse_20)](https://ec.europa.eu/eurostat/databrowser/view/edat_lfse_20/default/table): ages 15 to 29, percentage of the age group.

### Industries exposed to automation

Information and communication, and professional, scientific and technical services: the two industries where the ECB found the steepest fall in employment of people aged 15 to 24 since early 2023.

*Why it matters.* These are the entry routes for many graduates. A fall there is the pattern people point to when they say artificial intelligence is replacing entry-level work.

*Limit.* The ECB says the evidence does not yet allow the fall to be attributed to generative AI; part of it is a return to normal after unusually strong hiring. Small states' figures are often of low reliability.

*Source.* [ECB Economic Bulletin, Issue 5/2026, box on young people's employment](https://www.ecb.europa.eu/press/economic-bulletin/focus/2026/html/ecb.ebbox202605_04~faa9ef5955.en.html): youth employment down 18.6% in ICT and 5.3% in professional services, Q1 2023 to Q1 2026.

## The fiscal rules

### Deficit and debt reference values

The EU Treaty's thresholds: a government deficit of 3% of GDP and government debt of 60% of GDP. A deficit above 3% that is not small and temporary can open an excessive deficit procedure.

*Why it matters.* They are the figures every budget debate in the EU returns to, so the net cost is shown beside the latest deficit.

*Limit.* Adding a first-year net cost to last year's deficit is a sum for comparison, not a forecast: budgets, growth and the cost itself change.

*Source.* [Protocol (No 12) on the excessive deficit procedure](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:12016E/PRO/12): Article 1.

### Excessive deficit procedure

The Council's procedure for a state whose deficit is above 3% of GDP (or whose debt above 60% is not falling fast enough): it sets a path and deadlines to correct it.

*Why it matters.* A state under the procedure has the least room to add spending under the rules, so the page shows which states are under it and since when.

*Limit.* Fines are for euro states only; for every state the Council can suspend some EU funding. The list is kept by hand and dated.

*Source.* [European Commission, Excessive deficit procedures, overview](https://economy-finance.ec.europa.eu/economic-and-fiscal-governance/stability-and-growth-pact/corrective-arm-excessive-deficit-procedure/excessive-deficit-procedures-overview_en): the corrective arm of the Stability and Growth Pact.

### Net expenditure

Since 2024 the rules' yearly measure: government spending less interest, discretionary tax changes, EU-funded programmes and the cyclical part of unemployment benefits. Each state agrees a path for it in a medium-term plan.

*Why it matters.* Tax coming back does not reduce net expenditure, so a Job Guarantee counts close to its gross cost under this measure, even where its net cost to the balance is much lower.

*Limit.* Whether benefits no longer paid and employer contributions are netted off is a judgement; the tool shows a range.

*Source.* [Regulation (EU) 2024/1263](https://eur-lex.europa.eu/eli/reg/2024/1263/oj): Article 2(2).

### NAWRU

The non-accelerating wage rate of unemployment: the unemployment rate the Commission's common method estimates is consistent with stable wage growth. It feeds the estimates of potential output and the structural balance.

*Why it matters.* It is the number of people the rules' own method treats as needing to stay unemployed to keep wages stable. A Job Guarantee proposes a pool of people in paid public work as that buffer instead.

*Limit.* An estimate, revised often, and later years in AMECO are forecasts. Shown as people by multiplying the rate by AMECO's labour force.

*Source.* [European Commission, AMECO database](https://economy-finance.ec.europa.eu/economic-research-and-databases/economic-databases/ameco-database_en): ZNAWRU and NLTN, chapter 1.

### National escape clause for defence

Activated by the Council at a state's request from 2025: higher defence spending may take net expenditure above its agreed path by up to 1.5% of GDP a year until 2028.

*Why it matters.* It shows the rules can make room for a spending priority, beside a Job Guarantee that would need room of a similar size.

*Source.* [Regulation (EU) 2024/1263, Article 26, and the Council's recommendations activating it](https://eur-lex.europa.eu/eli/reg/2024/1263/oj): 19 states by November 2026, from 8 July 2025.

## Pay and poverty

### Poverty line

Eurostat's at-risk-of-poverty threshold: 60% of the median equivalised disposable income in each state. The tool uses the line for a single adult.

*Why it matters.* It tests whether a full-time place pays enough to keep one person out of poverty.

*Limit.* Households with children or a second adult without income need more, and some benefits continue in work; neither is counted here.

*Source.* [Eurostat, At-risk-of-poverty thresholds (ilc_li01)](https://ec.europa.eu/eurostat/databrowser/view/ilc_li01/default/table): single person, 60% of median equivalised income.

## Where the spending lands

### Where the spending lands

The output industries must produce, at home and abroad, for what the places buy and what participants spend, worked out with the capacity check's input-output model, and the jobs that output takes.

*Why it matters.* A Job Guarantee is mostly wages, but its purchases and the extra spending still meet industries that may be short of workers. This is where it could add to pressure on prices.

*Limit.* The list of purchases is a proposal. Many service industries have no shortage survey, so their jobs are unrated.

*Source.* [Eurostat, FIGARO inter-country input-output tables](https://ec.europa.eu/eurostat/web/esa-supply-use-input-tables/database): the capacity check's model, edition and reference year as in its runs.

## Prices

### Effect on prices

The change in household prices if employers paying less than a place raise pay to match it and pass the cost on along every supply chain. Zero when a place pays the minimum wage already in force.

*Why it matters.* A Job Guarantee is meant to anchor the wage floor, not push it up. This shows what a wage above today's floor would do to prices, state by state.

*Limit.* Full pass-through is an upper end; ignoring employees above the low-pay line makes it a lower bound when a place pays more than that line. Cost-push only: not an inflation forecast.

*Source.* [Eurostat, low-wage earners (earn_ses_pub1n) and FIGARO](https://ec.europa.eu/eurostat/databrowser/view/earn_ses_pub1n/default/table): Leontief price model over the 27 states' 64 industries.

## What the figures do not claim

- It counts the people who could take a place from the labour force survey. It does not know how many would, which is why it shows three presets and the source of every rate.
- It works state by state on paper. It does not say how places would be created, run or matched to people, which the European pilots show takes years of local work.
- At every uptake, it treats the places as additional work. It does not model jobs displaced in firms or public services, nor people moving out of the programme into other jobs over time.
- Figures for small states and small groups often rest on survey cells Eurostat flags as of low reliability; each state's grade shows how much.
