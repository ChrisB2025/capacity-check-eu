# Job Guarantee modeller: glossary

Generated from `engine/text/jg_glossary.yaml` by `python -m engine jg glossary`; edit that file, not this one. The same text drives the tooltips and the glossary page of the Job Guarantee section.

**Estimates from published data under named assumptions: what a Job Guarantee could involve, not a forecast of what any government will do.**

## The idea

### Job Guarantee

A standing public offer of paid work, at a set wage and with normal employment rights, to anyone who wants a job and cannot find one. Places are created locally in work that meets unmet needs: care, the environment, local public services, culture, research. Taking a place is voluntary and does not replace benefits for people who cannot work.

*Why it matters.* It answers unemployment with paid work rather than with an income alone, and the number of places rises in a downturn and falls as private hiring picks up, without a new decision each time.

*Limit.* No European country runs one for everyone. France's Territoires zero chomeur de longue duree and Austria's Marienthal pilot offered jobs to the long-term unemployed of particular places; this tool scales the idea to every member state on paper.

*Source.* [MMTUK, A counter-inflationary Job Guarantee for the United Kingdom (February 2026)](https://mmtuk.pages.dev/Research/Job_Guarantee/20260222-A_counter-inflationary_job_guarantee_for_the_UK-v1.pdf): sections 2 and 5, design features and what qualifies as a Job Guarantee job.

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

### People per open job

People in labour market slack for each job vacancy firms report.

*Why it matters.* Where there are many people for each open job, existing hiring cannot absorb them, which is the gap a Job Guarantee fills.

*Limit.* Firms do not report every opening, so this overstates the gap somewhat. Denmark, Estonia and Italy publish no count of vacancies for 2025.

*Source.* [Eurostat, Job vacancy statistics (jvs_q_nace2)](https://ec.europa.eu/eurostat/databrowser/view/jvs_q_nace2/default/table): JOBVAC, industries B to S, mean of four quarters.

### Low reliability

Eurostat's flag for survey estimates based on few respondents. The tool keeps these values and grades each state by the share of its places that rest on them: good (10% or less and nothing missing), limited (up to a third, or a group missing), poor (more).

*Why it matters.* Small states and small groups give the least certain figures, and a reader should see where they are.

*Source.* [Eurostat, Labour force survey methodology](https://ec.europa.eu/eurostat/statistics-explained/index.php/EU_labour_force_survey_-_methodology): reliability limits and flag u.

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

## What the figures do not claim

- It counts the people who could take a place from the labour force survey. It does not know how many would, which is why it shows three presets and the source of every rate.
- It works state by state on paper. It does not say how places would be created, run or matched to people, which the European pilots show takes years of local work.
- At every uptake, it treats the places as additional work. It does not model jobs displaced in firms or public services, nor people moving out of the programme into other jobs over time.
- Figures for small states and small groups often rest on survey cells Eurostat flags as of low reliability; each state's grade shows how much.
