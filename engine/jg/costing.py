"""What the places cost, gross and net to general government, per state.

Gross cost: the wage, the employer's social contributions on it, and the
non-wage costs of running the places (supervision, materials, premises).

Net cost to general government: gross cost minus what comes back to the
same accounts within the year:

1. employer social contributions, paid to social security funds, which are
   part of general government;
2. the employee's income tax and social contributions, net of in-work and
   family benefits (Eurostat's tax and benefit model for a single person
   without children, at the wage nearest the place's wage);
3. unemployment benefits no longer paid to participants who received them;
4. taxes on products paid on the extra spending of participants' gain in
   income.

Health savings, the value of the work done and second-round effects of the
spending are not netted; the pages list them. ``net = gross - (1 + 2 + 3 +
4)`` holds row by row, and the tests check it.
"""

from __future__ import annotations

import pandas as pd

from engine.jg import assumptions, data
from engine.jg.params import GROUP_LABELS, GROUPS, JGParams
from engine.jg.participants import AGGREGATES

MILLION = 1e6
THOUSAND = 1000.0
# Eurostat's tax and benefit cases for a single person without children,
# as a share of the average wage.
TAX_CASES = (
    ("P1_NCH_AW50", 0.50),
    ("P1_NCH_AW67", 0.67),
    ("P1_NCH_AW80", 0.80),
    ("P1_NCH_AW100", 1.00),
    ("P1_NCH_AW125", 1.25),
    ("P1_NCH_AW167", 1.67),
)
UNE_GROUPS = {"une_12plus": "M_GE12", "une_6_11": "M6-11", "une_lt6": "M_LT12"}
# Bands of long-term unemployment and the month each is costed at.
LTU_BANDS = (("M12-17", 14), ("M18-23", 20), ("M24-47", 36), ("M_GE48", 60))
# Previous earnings for the replacement rate: 67% of the average wage, the
# OECD's standard low-pay case.
PREV_EARNINGS = "AW67"
COST_ITEMS = (
    "employer_contributions_back",
    "income_tax_back",
    "benefits_saved",
    "indirect_tax_back",
)


def _lookups() -> dict[str, data.Lookup]:
    return {
        "net": data.lookup(
            "earn_nt_net",
            (
                "geo",
                "currency",
                "estruct",
                "ecase",
                "year",
            ),
        ),
        "cov": data.lookup(
            "lfsa_ugadra",
            (
                "geo",
                "regis_es",
                "duration",
                "year",
            ),
        ),
        "spr": data.lookup(
            "spr_exp_func",
            (
                "geo",
                "spfunc",
                "unit",
                "year",
            ),
        ),
        "na": data.lookup(
            "nama_10_gdp",
            (
                "geo",
                "na_item",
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
        "nrr": data.lookup(
            "oecd_nrr",
            ("geo", "month", "year"),
            (
                ("income_prev", PREV_EARNINGS),
                ("soc_ass_benefit", "YES"),
                ("house_benefit", "NO"),
            ),
        ),
    }


def _first(get, years) -> tuple[float | None, int | None, str]:
    """The first year with a value: (value, year, flag)."""
    for y in years:
        v = get(y)
        if not data.is_missing(v):
            return float(v), y, v.flag
    return None, None, ""


def tax_rates(lk, geo: str, year: int, wage: float) -> dict:
    """Employer contributions and the employee's net tax, as shares of the
    gross wage, interpolated between Eurostat's cases nearest the wage."""
    pts = []
    for case, _ in TAX_CASES:

        def g(est, y, case=case):
            return lk["net"].get(
                geo=geo, currency="EUR", estruct=est, ecase=case, year=y
            )

        grs, y, _f = _first(lambda y: g("GRS", y), (year, year - 1))  # noqa: B023
        if grs is None or not grs:
            continue
        net = g("NET", y)
        total = g("TOTAL", y)
        if data.is_missing(net) or data.is_missing(total):
            continue
        pts.append((grs, (total - grs) / grs, (grs - net) / grs, y))
    if not pts:
        return {"employer_rate": None, "net_tax_rate": None, "tax_year": None,
                "tax_note": "no tax and benefit figures"}  # fmt: skip
    pts.sort()
    note = ""
    if wage <= pts[0][0]:
        _, er, tx, y = pts[0]
    elif wage >= pts[-1][0]:
        _, er, tx, y = pts[-1]
    else:
        for (g0, e0, t0, y0), (g1, e1, t1, _y1) in zip(pts, pts[1:], strict=False):
            if g0 <= wage <= g1:
                w = (wage - g0) / (g1 - g0)
                er, tx, y = e0 + w * (e1 - e0), t0 + w * (t1 - t0), y0
                break
    return {"employer_rate": er, "net_tax_rate": tx, "tax_year": y, "tax_note": note}


def _latest(get, year: int, back: int = 3):
    return _first(get, range(year, year - back - 1, -1))


def benefit_inputs(lk, geo: str, year: int) -> dict:
    """For each unemployed group: the share receiving a benefit, and the net
    benefit a recipient gets a year (OECD net replacement rate times net pay
    in the previous job). Also the state's spending on the unemployment
    function, shown for comparison only."""
    out = {"coverage": {}, "benefit": {}, "nrr": {}, "notes": []}
    prev_net, prev_year, _ = _latest(
        lambda y: lk["net"].get(
            geo=geo, currency="EUR", estruct="NET", ecase="P1_NCH_AW67", year=y
        ),
        year,
    )
    # Months of unemployment each group is costed at: the long-term
    # unemployed at their own mix of durations.
    months = {"une_6_11": 9.0, "une_lt6": 3.0}
    weights = []
    for band, m in LTU_BANDS:
        v = lk["dur"].get(geo=geo, age="Y15-74", duration=band, year=year)
        if not data.is_missing(v):
            weights.append((float(v), m))
    total = sum(w for w, _ in weights)
    months["une_12plus"] = sum(w * m for w, m in weights) / total if total else 24.0
    for g, band in UNE_GROUPS.items():
        ben, _y, _f = _latest(
            lambda y, band=band: lk["cov"].get(
                geo=geo, regis_es="UNE_BEN", duration=band, year=y
            ),
            year,
            1,
        )
        if ben is None:
            nben, _y, _f = _latest(
                lambda y, band=band: lk["cov"].get(
                    geo=geo, regis_es="UNE_NBEN", duration=band, year=y
                ),
                year,
                1,
            )
            ben = None if nben is None else 100.0 - nben
        out["coverage"][g] = None if ben is None else ben / 100.0
        # Net replacement rate at the nearest whole month, averaged over the
        # long-term durations by their weights.
        if g == "une_12plus" and weights:
            pairs = [(w, _latest(lambda y, m=m: lk["nrr"].get(geo=geo, month=m,
                      year=y), year)[0]) for w, m in weights]  # fmt: skip
            pairs = [(w, r) for w, r in pairs if r is not None]
            tw = sum(w for w, _ in pairs)
            rate = sum(w * r for w, r in pairs) / tw if tw else None
        else:
            m = int(round(months[g]))
            rate, _y, _f = _latest(
                lambda y, m=m: lk["nrr"].get(geo=geo, month=m, year=y), year
            )
        out["nrr"][g] = None if rate is None else rate / 100.0
        out["benefit"][g] = (
            None if rate is None or prev_net is None else rate / 100.0 * prev_net
        )
    spend, spend_year, spend_flag = _latest(
        lambda y: lk["spr"].get(geo=geo, spfunc="UNE", unit="MIO_EUR", year=y),
        year,
        2,
    )
    out.update(
        {
            "prev_net_pay": prev_net,
            "prev_net_year": prev_year,
            "ltu_months": months["une_12plus"],
            "une_spending_meur": spend,
            "une_spending_year": spend_year,
            "une_spending_flag": spend_flag,
        }
    )
    return out


def costs_table(
    params: JGParams,
    groups: pd.DataFrame,
    wages: pd.DataFrame,
    lk=None,
) -> pd.DataFrame:
    lk = lk or _lookups()
    nonwage = float(assumptions.get(f"nonwage_{params.nonwage}").value)
    propensity = float(assumptions.get("spending_propensity").value)
    w_by = wages.set_index("country")
    rows = []
    for geo in params.countries:
        g = groups[groups["country"] == geo].set_index("group")
        wage = w_by.at[geo, "wage_annual"]
        wage = None if pd.isna(wage) else float(wage)
        places = g["places"].dropna().sum() if g["places"].notna().any() else None
        gdp = lk["na"].get(geo=geo, na_item="B1GQ", unit="CP_MEUR", year=params.year)
        d21 = lk["na"].get(geo=geo, na_item="D21X31", unit="CP_MEUR", year=params.year)
        p31 = lk["na"].get(geo=geo, na_item="P31_S14", unit="CP_MEUR", year=params.year)
        indirect_rate = (
            None
            if data.is_missing(d21) or data.is_missing(p31) or not p31
            else d21 / p31
        )
        ben = benefit_inputs(lk, geo, params.year)
        row = {"country": geo, "name": data.name(geo), "places": places,
               "wage_annual": wage, "gdp_meur": None if data.is_missing(gdp)
               else float(gdp), "indirect_tax_rate": indirect_rate,
               "spending_propensity": propensity, "nonwage_share": nonwage,
               "une_spending_meur": ben["une_spending_meur"],
               "une_spending_year": ben["une_spending_year"],
               "prev_net_pay": ben["prev_net_pay"],
               "ltu_months": ben["ltu_months"],
               **{f"coverage_{k}": v for k, v in ben["coverage"].items()},
               **{f"nrr_{k}": v for k, v in ben["nrr"].items()},
               **{f"benefit_{k}": v for k, v in ben["benefit"].items()}}  # fmt: skip
        notes = []
        if wage is None or places is None:
            rows.append({**row, "cost_notes": "no wage or no places"})
            continue
        tax = tax_rates(lk, geo, params.year, wage)
        row.update(tax)
        if tax["employer_rate"] is None:
            rows.append({**row, "cost_notes": tax["tax_note"]})
            continue
        if tax["tax_note"]:
            notes.append(tax["tax_note"])
        net_pay = wage * (1 - tax["net_tax_rate"])

        wage_bill = wage * places
        employer = wage_bill * tax["employer_rate"]
        nonwage_cost = wage_bill * nonwage
        gross = wage_bill + employer + nonwage_cost

        # Benefits no longer paid, and each group's gain in net income.
        saved = 0.0
        gain = 0.0
        for grp in GROUPS:
            part = g.at[grp, "participants"]
            pl = g.at[grp, "places"]
            if pd.isna(part) or pd.isna(pl) or not part:
                continue
            lost = 0.0
            if grp in UNE_GROUPS:
                c = ben["coverage"].get(grp)
                per = ben["benefit"].get(grp)
                if c is None or per is None:
                    notes.append(f"no benefit figure for {GROUP_LABELS[grp].lower()}")
                else:
                    lost = c * per
            saved += part * lost
            gain += max(pl * net_pay - part * lost, 0.0)
        if ben["prev_net_year"] and ben["prev_net_year"] != params.year:
            notes.append(f"pay before unemployment from {ben['prev_net_year']}")
        indirect = gain * propensity * (indirect_rate or 0.0)
        if indirect_rate is None:
            notes.append("no tax on products figure")
        income_tax = wage_bill * tax["net_tax_rate"]
        net = gross - (employer + income_tax + saved + indirect)
        row.update(
            {
                "net_pay_annual": net_pay,
                "wage_bill_meur": wage_bill / MILLION,
                "employer_contributions_meur": employer / MILLION,
                "nonwage_meur": nonwage_cost / MILLION,
                "gross_meur": gross / MILLION,
                "employer_contributions_back_meur": employer / MILLION,
                "income_tax_back_meur": income_tax / MILLION,
                "benefits_saved_meur": saved / MILLION,
                "indirect_tax_back_meur": indirect / MILLION,
                "net_meur": net / MILLION,
                "gross_per_place": gross / places if places else None,
                "net_per_place": net / places if places else None,
                "cost_notes": "; ".join(notes),
            }
        )
        rows.append(row)
    out = pd.DataFrame(rows)
    out = pd.concat([out, _aggregates(out, params)], ignore_index=True)
    gdp = out["gdp_meur"]
    for c in ("gross", "net", "une_spending"):
        out[f"{c}_pct_gdp"] = out[f"{c}_meur"] / gdp
    return out.infer_objects()


SUM_COLS = (
    "places",
    "gdp_meur",
    "une_spending_meur",
    "wage_bill_meur",
    "employer_contributions_meur",
    "nonwage_meur",
    "gross_meur",
    "employer_contributions_back_meur",
    "income_tax_back_meur",
    "benefits_saved_meur",
    "indirect_tax_back_meur",
    "net_meur",
)


def _aggregates(states: pd.DataFrame, params: JGParams) -> pd.DataFrame:
    rows = []
    for agg in AGGREGATES:
        members = (
            set(params.countries)
            if agg == "EU27_2020"
            else set(data.euro_members()) & set(params.countries)
        )
        sub = states[states["country"].isin(members)]
        if sub.empty:
            continue
        have = sub.dropna(subset=["net_meur"])
        row = {"country": agg, "name": data.name(agg)}
        for c in SUM_COLS:
            row[c] = float(have[c].sum()) if c in have else None
        # GDP and spending of the states with a cost only, so shares compare.
        row["states_included"] = len(have)
        row["gross_per_place"] = row["gross_meur"] * MILLION / row["places"]
        row["net_per_place"] = row["net_meur"] * MILLION / row["places"]
        missing = sorted(set(sub["country"]) - set(have["country"]))
        row["cost_notes"] = f"{len(have)} of {len(sub)} states" + (
            f"; without a cost: {', '.join(missing)}" if missing else ""
        )
        rows.append(row)
    return pd.DataFrame(rows)
