"""Who could take a Job Guarantee place, by member state.

Six exclusive groups from the labour force survey (see ``params.GROUPS``).
The unemployed are split by how long they have been looking:

* 12 months or more: Eurostat's long-term unemployed (``une_ltu_a``)
* 6 to 11 months: the duration band of ``lfsa_ugad``
* less than 6 months: all unemployed less the two above

and the other three groups come straight from labour market slack
(``lfsi_sla_a``). Each group's uptake rate comes from the chosen preset in
``assumptions.yaml``. A part-time worker who wants more hours counts as part
of a place (``underemployed_fte``); everyone else as a whole place.

Tables:

* ``groups``: one row per state and group: people, places, uptake
* ``participants``: one row per state, plus EU and euro area sums
* ``who``: age and education of each group and of the participants
* ``youth``: young people's position, including employment in the two
  industries the ECB names as most exposed to automation
"""

from __future__ import annotations

import math

import pandas as pd

from engine import rating
from engine.jg import assumptions, data
from engine.jg.params import GROUP_LABELS, GROUPS, JGParams

THOUSAND = 1000.0
YOUTH_BASE_YEAR = 2023  # the ECB's comparison starts in the first quarter of 2023
UNE_GROUPS = ("une_12plus", "une_6_11", "une_lt6")
SLACK_STATUS = {
    "uemp_pt": "UEMP_PT",
    "nseek_avl": "NSEEK_AVL",
    "seek_navl": "SEEK_NAVL",
}
LTU_BANDS = ("M12-17", "M18-23", "M24-47", "M_GE48")
AGGREGATES = ("EU27_2020", "EA21")


def used_assumptions(params: JGParams) -> list[assumptions.Assumption]:
    keys = ["uptake_low", "uptake_mid", "uptake_high", "underemployed_fte"]
    keys += ["aggregates", "vacancies"]
    if params.wage == "minimum":
        keys += ["wage_minimum", "wage_no_minimum"]
    keys += ["median_wage", "tax_and_contributions", "benefit_savings"]
    keys += ["indirect_tax", "spending_propensity", f"nonwage_{params.nonwage}"]
    return [assumptions.get(k) for k in keys]


def rates(params: JGParams) -> dict[str, float]:
    """Uptake rate per group for this run."""
    preset = "mid" if params.uptake == "custom" else params.uptake
    out = {g: float(assumptions.get(f"uptake_{preset}").value[g]) for g in GROUPS}
    if params.ltu_months == 6 and preset in ("low", "mid"):
        out["une_6_11"] = 1.0
    for g, r in params.rates:
        out[g] = float(r)
    return out


def preset_rates(ltu_months: int = 12) -> dict[str, dict[str, float]]:
    """The rates of the three presets, by preset, for one long-term threshold."""
    return {
        u: rates(JGParams(uptake=u, ltu_months=ltu_months))
        for u in ("low", "mid", "high")
    }


def params_for_rates(
    chosen: dict[str, float], ltu_months: int = 12, **opts
) -> JGParams:
    """Parameters for a set of rates chosen one by one: a preset when the
    rates are exactly a preset's (so the run is the same one the preset
    pages show), otherwise a custom run listing every group's rate."""
    chosen = {g: round(float(chosen[g]), 4) for g in GROUPS}
    for months in (ltu_months, 12 if ltu_months == 6 else 6):
        for u, r in preset_rates(months).items():
            if all(abs(r[g] - chosen[g]) < 1e-9 for g in GROUPS):
                return JGParams(uptake=u, ltu_months=months, **opts)
    return JGParams(
        uptake="custom", rates=tuple((g, chosen[g]) for g in GROUPS), **opts
    )


def _lookups() -> dict[str, data.Lookup]:
    return {
        "sla": data.lookup(
            "lfsi_sla_a",
            (
                "geo",
                "wstatus",
                "age",
                "unit",
                "year",
            ),
        ),
        "ltu": data.lookup(
            "une_ltu_a",
            (
                "geo",
                "indic_em",
                "unit",
                "year",
            ),
        ),
        "dur": data.lookup(
            "lfsa_ugad",
            (
                "geo",
                "age",
                "duration",
                "year",
            ),
        ),
        "hours": data.lookup(
            "lfsa_ewhun2",
            (
                "geo",
                "worktime",
                "year",
            ),
        ),
        "edu": data.lookup(
            "lfsa_sup_edu",
            (
                "geo",
                "wstatus",
                "isced11",
                "year",
            ),
        ),
        "une_edu": data.lookup(
            "une_educ_a",
            (
                "geo",
                "isced11",
                "year",
            ),
        ),
    }


def _ths(v: data.Value) -> data.Value:
    return data.Value(v * THOUSAND, v.flag)


def fte_per_person(lk, geo: str, year: int) -> data.Value:
    """Share of a full-time week a part-time worker wanting more hours lacks."""
    ft = lk["hours"].get(geo=geo, worktime="FT", year=year)
    pt = lk["hours"].get(geo=geo, worktime="PT", year=year)
    if data.is_missing(ft) or data.is_missing(pt) or ft <= 0:
        return data.MISSING
    return data.Value((ft - pt) / ft, (ft.flag + pt.flag).strip())


def group_people(lk, geo: str, year: int) -> dict[str, data.Value]:
    """People in each of the six groups, in persons."""
    une = lk["sla"].get(geo=geo, wstatus="UNE", age="Y15-74", unit="THS_PER", year=year)
    ltu = lk["ltu"].get(geo=geo, indic_em="LTU", unit="THS_PER", year=year)
    m6 = lk["dur"].get(geo=geo, age="Y15-74", duration="M6-11", year=year)
    out = {"une_12plus": _ths(ltu), "une_6_11": _ths(m6)}
    if data.is_missing(une) or data.is_missing(ltu):
        out["une_lt6"] = data.MISSING
    else:
        rest = une - ltu - (0.0 if data.is_missing(m6) else m6)
        out["une_lt6"] = data.Value(max(rest, 0.0) * THOUSAND, une.flag)
    for g, status in SLACK_STATUS.items():
        out[g] = _ths(
            lk["sla"].get(
                geo=geo, wstatus=status, age="Y15-74", unit="THS_PER", year=year
            )
        )
    return out


def groups_table(params: JGParams, lk=None) -> pd.DataFrame:
    lk = lk or _lookups()
    r = rates(params)
    rows = []
    for geo in params.countries:
        people = group_people(lk, geo, params.year)
        fte_pt = fte_per_person(lk, geo, params.year)
        for g in GROUPS:
            v = people[g]
            per = fte_pt if g == "uemp_pt" else data.Value(1.0)
            persons = None if data.is_missing(v) else float(v)
            taking = None if persons is None else persons * r[g]
            places = (
                None if taking is None or data.is_missing(per) else taking * float(per)
            )
            rows.append(
                {
                    "country": geo,
                    "group": g,
                    "group_label": GROUP_LABELS[g],
                    "persons": persons,
                    "flag": v.flag,
                    "low_reliability": v.low_reliability,
                    "uptake": r[g],
                    "fte_per_person": None if data.is_missing(per) else float(per),
                    "participants": taking,
                    "places": places,
                }
            )
    return pd.DataFrame(rows)


def vacancy_count(geo: str, year: int) -> tuple[float | None, str, int | None]:
    """Mean vacancies over the four quarters of the latest complete year up to
    ``year``: firms of every size, else firms with 10 or more employees."""
    v = data.vacancies_by_geo().get(geo)
    if v is None:
        return None, "not published", None
    for y in (year, year - 1):
        for size, basis in (("TOTAL", "all firms"), ("GE10", "firms of 10 or more")):
            q = v[(v["sizeclas"] == size) & v["period"].str.startswith(f"{y}-Q")]
            if len(q) == 4:
                return float(q["obs_value"].mean()), basis, y
    return None, "not published", None


def _sum(xs) -> float | None:
    vals = [
        x for x in xs if x is not None and not (isinstance(x, float) and math.isnan(x))
    ]
    return float(sum(vals)) if vals else None


def participants_table(params: JGParams, groups: pd.DataFrame, lk=None) -> pd.DataFrame:
    lk = lk or _lookups()
    rows = []
    for geo in params.countries:
        g = groups[groups["country"] == geo].set_index("group")
        slack_ths = lk["sla"].get(
            geo=geo, wstatus="SLACK", age="Y15-74", unit="THS_PER", year=params.year
        )
        slack_pc = lk["sla"].get(
            geo=geo, wstatus="SLACK", age="Y15-74", unit="PC_ELF", year=params.year
        )
        elf = (
            None
            if data.is_missing(slack_ths) or data.is_missing(slack_pc) or not slack_pc
            else slack_ths * THOUSAND / (slack_pc / 100.0)
        )
        part = _sum(g["participants"])
        places = _sum(g["places"])
        slack_persons = _sum(g["persons"])
        vac, vac_basis, vac_year = vacancy_count(geo, params.year)

        # Data quality: share of places resting on low-reliability cells, and
        # notes for any group that counts in this run but is not published.
        weak = g[g["low_reliability"] & (g["uptake"] > 0)]["places"].sum()
        notes = []
        for grp, row in g.iterrows():
            if row["uptake"] > 0 and pd.isna(row["persons"]):
                notes.append(f"{GROUP_LABELS[grp].lower()} not published")
        grade, flags = rating.quality(
            {"places from low-reliability cells": weak / places if places else 0.0},
            notes,
        )
        rows.append(
            {
                "country": geo,
                "name": data.name(geo),
                "euro": geo in data.euro_members(),
                **{f"persons_{k}": g.at[k, "persons"] for k in GROUPS},
                "slack_persons": slack_persons,
                "extended_labour_force": elf,
                "participants": part,
                "places": places,
                "places_share_elf": (
                    places / elf if places is not None and elf else None
                ),
                "vacancies": vac,
                "vacancies_basis": vac_basis,
                "vacancies_year": vac_year,
                "slack_per_vacancy": (
                    slack_persons / vac if vac and slack_persons else None
                ),
                "places_per_vacancy": places / vac if vac and places else None,
                "data_quality": grade,
                "data_quality_flags": flags,
            }
        )
    out = pd.DataFrame(rows)
    both = pd.concat([out, _aggregate_rows(out, params, lk)], ignore_index=True)
    return both.infer_objects()


def _aggregate_rows(states: pd.DataFrame, params: JGParams, lk) -> pd.DataFrame:
    rows = []
    sum_cols = [f"persons_{k}" for k in GROUPS] + [
        "slack_persons",
        "extended_labour_force",
        "participants",
        "places",
    ]
    for agg in AGGREGATES:
        members = (
            set(params.countries)
            if agg == "EU27_2020"
            else set(data.euro_members()) & set(params.countries)
        )
        sub = states[states["country"].isin(members)]
        if sub.empty:
            continue
        row = {"country": agg, "name": data.name(agg), "euro": agg == "EA21"}
        for c in sum_cols:
            row[c] = _sum(sub[c])
        with_vac = sub.dropna(subset=["vacancies"])
        row["vacancies"] = _sum(with_vac["vacancies"])
        row["vacancies_basis"] = f"{len(with_vac)} of {len(sub)} states publish"
        row["vacancies_year"] = None
        row["slack_per_vacancy"] = (
            _sum(with_vac["slack_persons"]) / row["vacancies"]
            if row["vacancies"]
            else None
        )
        row["places_per_vacancy"] = (
            _sum(with_vac["places"]) / row["vacancies"] if row["vacancies"] else None
        )
        row["places_share_elf"] = (
            row["places"] / row["extended_labour_force"]
            if row["places"] and row["extended_labour_force"]
            else None
        )
        counts = sub["data_quality"].value_counts()
        row["data_quality"] = (
            "good" if counts.get("good", 0) == len(sub) else "see member states"
        )
        row["data_quality_flags"] = ", ".join(
            f"{counts.get(k, 0)} {k}" for k in ("good", "limited", "poor")
        )
        row["states_included"] = len(sub)
        # Eurostat's own aggregate, as a check on the sum.
        es = lk["sla"].get(
            geo=agg, wstatus="SLACK", age="Y15-74", unit="THS_PER", year=params.year
        )
        row["eurostat_slack_persons"] = None if data.is_missing(es) else es * THOUSAND
        rows.append(row)
    return pd.DataFrame(rows)


def _share(num: data.Value, den: data.Value) -> float | None:
    if data.is_missing(num) or data.is_missing(den) or not den:
        return None
    return float(num) / float(den)


def who_table(params: JGParams, groups: pd.DataFrame, lk=None) -> pd.DataFrame:
    """Age and education by group, and the mix among this run's participants.

    Eurostat does not publish age by duration of unemployment beyond the
    15 to 24 band, nor education by duration: the unemployed groups share
    the age and education of all unemployed where nothing finer exists, and
    ``mix_note`` says so.
    """
    lk = lk or _lookups()
    y = params.year
    rows = []
    for geo in params.countries:
        sla = lk["sla"]
        row = {"country": geo, "name": data.name(geo)}
        shares = {}
        for g, status in (("une", "UNE"), *((k, v) for k, v in SLACK_STATUS.items())):
            tot = sla.get(geo=geo, wstatus=status, age="Y15-74", unit="THS_PER", year=y)
            for age, col in (("Y15-24", "under25"), ("Y15-29", "under30")):
                part = sla.get(geo=geo, wstatus=status, age=age, unit="THS_PER", year=y)
                shares[(g, col)] = _share(part, tot)
            if g == "une":
                ter = lk["une_edu"].get(geo=geo, isced11="ED5-8", year=y)
                parts = [
                    lk["une_edu"].get(geo=geo, isced11=i, year=y)
                    for i in ("ED0-2", "ED3_4", "ED5-8")
                ]
                den = (
                    data.MISSING
                    if any(data.is_missing(p) for p in parts)
                    else data.Value(sum(parts))
                )
                shares[(g, "tertiary")] = _share(ter, den)
            else:
                shares[(g, "tertiary")] = _share(
                    lk["edu"].get(geo=geo, wstatus=status, isced11="ED5-8", year=y),
                    lk["edu"].get(geo=geo, wstatus=status, isced11="TOTAL", year=y),
                )
        # Under 25 among the long-term unemployed, where every band is published.
        young = [
            lk["dur"].get(geo=geo, age="Y15-24", duration=b, year=y) for b in LTU_BANDS
        ]
        allb = [
            lk["dur"].get(geo=geo, age="Y15-74", duration=b, year=y) for b in LTU_BANDS
        ]
        ltu_u25 = (
            None
            if any(data.is_missing(v) for v in young + allb)
            else sum(young) / sum(allb)
        )
        for (g, col), v in shares.items():
            row[f"{col}_{g}"] = v
        row["under25_ltu"] = ltu_u25

        # The participants' mix, weighted by people taking a place.
        g_rows = groups[groups["country"] == geo].set_index("group")
        source_of = {
            "une_12plus": "une",
            "une_6_11": "une",
            "une_lt6": "une",
            "uemp_pt": "uemp_pt",
            "nseek_avl": "nseek_avl",
            "seek_navl": "seek_navl",
        }
        for col in ("under25", "under30", "tertiary"):
            num = den = 0.0
            for grp in GROUPS:
                n = g_rows.at[grp, "participants"]
                if n is None or pd.isna(n) or n == 0:
                    continue
                s = shares[(source_of[grp], col)]
                if col == "under25" and grp == "une_12plus" and ltu_u25 is not None:
                    s = ltu_u25
                if s is None:
                    continue
                num += n * s
                den += n
            row[f"participants_{col}"] = num / den if den else None
            row[f"participants_{col}_persons"] = num if den else None
        row["mix_note"] = (
            "under 25: long-term unemployed from the duration table"
            if ltu_u25 is not None
            else "under 25: long-term unemployed take the age mix of all unemployed"
        )
        rows.append(row)
    return pd.DataFrame(rows)


def youth_table(params: JGParams, lk=None) -> pd.DataFrame:
    """Young people's position, and their employment in the two industries
    the ECB names as most exposed (J information and communication, M
    professional, scientific and technical activities)."""
    lk = lk or _lookups()
    neet = data.lookup(
        "edat_lfse_20",
        (
            "geo",
            "year",
        ),
    )
    emp = data.lookup(
        "lfsa_egan2",
        (
            "geo",
            "age",
            "nace_r2",
            "year",
        ),
    )
    y, b = params.year, YOUTH_BASE_YEAR
    rows = []
    sla = lk["sla"]
    for geo in tuple(params.countries) + AGGREGATES:

        def rate(age, status="SLACK", geo=geo):
            v = sla.get(geo=geo, wstatus=status, age=age, unit="PC_ELF", year=y)
            return None if data.is_missing(v) else float(v) / 100.0

        def jm(year, age="Y15-24", geo=geo):
            vals = [emp.get(geo=geo, age=age, nace_r2=n, year=year) for n in "JM"]
            if any(data.is_missing(v) for v in vals):
                return None, ""
            return float(sum(vals)) * THOUSAND, "".join(v.flag for v in vals)

        now, f_now = jm(y)
        base, f_base = jm(b)
        tot_now = emp.get(geo=geo, age="Y15-24", nace_r2="TOTAL", year=y)
        tot_base = emp.get(geo=geo, age="Y15-24", nace_r2="TOTAL", year=b)
        n = neet.get(geo=geo, year=y)
        rows.append(
            {
                "country": geo,
                "name": data.name(geo),
                "slack_rate_15_29": rate("Y15-29"),
                "slack_rate_15_74": rate("Y15-74"),
                "unemployed_rate_15_24": rate("Y15-24", "UNE"),
                "neet_rate_15_29": None if data.is_missing(n) else float(n) / 100.0,
                "young_jm_employed": now,
                "young_jm_employed_base": base,
                "young_jm_change": now / base - 1 if now and base else None,
                "young_employed_change": (
                    None
                    if data.is_missing(tot_now) or data.is_missing(tot_base)
                    else float(tot_now) / float(tot_base) - 1
                ),
                "young_jm_low_reliability": data.LOW_RELIABILITY in (f_now + f_base),
                "base_year": b,
            }
        )
    return pd.DataFrame(rows)
