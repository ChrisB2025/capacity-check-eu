"""The Job Guarantee modeller: engine, text and the hidden web section.

Unit tests use small inline frames and need no data. The fixed test set and
the page tests that run the engine are skipped when the processed
``jg_*.parquet`` files are absent.
"""

import json
import re
from pathlib import Path

import pandas as pd
import pytest

from engine.jg import assumptions, costing, data, participants, testset
from engine.jg import text as jg_text
from engine.jg.params import GROUPS, JGParams
from engine.sources._common import PROCESSED_DIR

HAVE_JG_DATA = (PROCESSED_DIR / "jg_lfsi_sla_a.parquet").exists()
needs_data = pytest.mark.skipif(not HAVE_JG_DATA, reason="JG data not present")
TEMPLATES = Path(__file__).resolve().parents[1] / "web" / "jg" / "templates"


# Engine, on synthetic frames ---------------------------------------------


def _frame(keys: list[str], rows: list[tuple]) -> pd.DataFrame:
    cols = keys + ["obs_value", "obs_flag"]
    return pd.DataFrame(rows, columns=cols)


def _synthetic_lookups(flag_pt: str = "") -> dict:
    y = 2025
    sla = _frame(
        ["geo", "wstatus", "age", "unit", "year"],
        [
            ("AT", "UNE", "Y15-74", "THS_PER", y, 300.0, ""),
            ("AT", "UEMP_PT", "Y15-74", "THS_PER", y, 100.0, flag_pt),
            ("AT", "NSEEK_AVL", "Y15-74", "THS_PER", y, 80.0, ""),
            ("AT", "SEEK_NAVL", "Y15-74", "THS_PER", y, 20.0, ""),
            ("AT", "SLACK", "Y15-74", "THS_PER", y, 500.0, ""),
            ("AT", "SLACK", "Y15-74", "PC_ELF", y, 10.0, ""),
        ],
    )
    ltu = _frame(
        ["geo", "indic_em", "unit", "year"], [("AT", "LTU", "THS_PER", y, 90.0, "")]
    )
    dur = _frame(
        ["geo", "age", "duration", "year"], [("AT", "Y15-74", "M6-11", y, 60.0, "")]
    )
    hours = _frame(
        ["geo", "worktime", "year"],
        [("AT", "FT", y, 40.0, ""), ("AT", "PT", y, 20.0, "")],
    )
    return {
        "sla": data.Lookup(sla, ["geo", "wstatus", "age", "unit", "year"]),
        "ltu": data.Lookup(ltu, ["geo", "indic_em", "unit", "year"]),
        "dur": data.Lookup(dur, ["geo", "age", "duration", "year"]),
        "hours": data.Lookup(hours, ["geo", "worktime", "year"]),
    }


def test_groups_split_unemployment_and_convert_part_time():
    lk = _synthetic_lookups()
    params = JGParams(uptake="high", countries=("AT",))
    g = participants.groups_table(params, lk).set_index("group")
    assert g.at["une_12plus", "persons"] == 90_000
    assert g.at["une_6_11", "persons"] == 60_000
    assert g.at["une_lt6", "persons"] == 150_000  # 300 - 90 - 60 thousand
    # A part-timer wanting more hours lacks (40 - 20) / 40 of a full week.
    assert g.at["uemp_pt", "fte_per_person"] == pytest.approx(0.5)
    r = participants.rates(params)
    assert g.at["uemp_pt", "places"] == pytest.approx(100_000 * r["uemp_pt"] * 0.5)
    for grp in GROUPS:
        assert g.at[grp, "participants"] == pytest.approx(g.at[grp, "persons"] * r[grp])


def test_low_reliability_flag_is_carried():
    lk = _synthetic_lookups(flag_pt="u")
    g = participants.groups_table(JGParams(countries=("AT",)), lk).set_index("group")
    assert bool(g.at["uemp_pt", "low_reliability"])
    assert not bool(g.at["une_12plus", "low_reliability"])


def test_rates_presets_six_months_and_custom():
    low = participants.rates(JGParams(uptake="low"))
    assert low["une_12plus"] == 1.0 and low["une_6_11"] == 0.0
    six = participants.rates(JGParams(uptake="low", ltu_months=6))
    assert six["une_6_11"] == 1.0
    custom = participants.rates(JGParams(uptake="custom", rates=(("uemp_pt", 0.2),)))
    mid = participants.rates(JGParams(uptake="mid"))
    assert custom["uemp_pt"] == 0.2
    assert {k: v for k, v in custom.items() if k != "uemp_pt"} == {
        k: v for k, v in mid.items() if k != "uemp_pt"
    }
    for preset in ("low", "mid", "high"):
        assert participants.rates(JGParams(uptake=preset))["une_lt6"] == 0.0


def test_params_refuse_bad_values():
    with pytest.raises(ValueError):
        JGParams(uptake="huge")
    with pytest.raises(ValueError):
        JGParams(ltu_months=9)
    with pytest.raises(ValueError):
        JGParams(uptake="mid", rates=(("uemp_pt", 0.2),))
    with pytest.raises(ValueError):
        JGParams(uptake="custom", rates=(("uemp_pt", 1.5),))


def _net_lookup(points: list[tuple[str, float, float, float]]) -> dict:
    """Synthetic earn_nt_net cases: (case, gross, net, total labour cost)."""
    rows = []
    for case, grs, net, total in points:
        for est, v in (("GRS", grs), ("NET", net), ("TOTAL", total)):
            rows.append(("AT", "EUR", est, case, 2025, v, ""))
    keys = ["geo", "currency", "estruct", "ecase", "year"]
    return {"net": data.Lookup(_frame(keys, rows), keys)}


def test_tax_rates_interpolate_between_cases():
    lk = _net_lookup(
        [
            ("P1_NCH_AW50", 20_000, 16_000, 22_000),
            ("P1_NCH_AW67", 30_000, 21_000, 36_000),
        ]
    )
    mid = costing.tax_rates(lk, "AT", 2025, 25_000)
    # Halfway: employer 10% -> 20%, net tax 20% -> 30%.
    assert mid["employer_rate"] == pytest.approx(0.15)
    assert mid["net_tax_rate"] == pytest.approx(0.25)
    low = costing.tax_rates(lk, "AT", 2025, 15_000)
    assert low["employer_rate"] == pytest.approx(0.10)
    assert low["net_tax_rate"] == pytest.approx(0.20)


def test_benefit_receipt_falls_back_to_not_receiving_share():
    cov = _frame(
        ["geo", "regis_es", "duration", "year"],
        [
            ("PL", "UNE_NBEN", "M_GE12", 2025, 97.5, ""),
            ("PL", "UNE_BEN", "M6-11", 2025, 14.0, ""),
            ("PL", "UNE_BEN", "M_LT12", 2025, 16.0, ""),
        ],
    )
    nrr = _frame(["geo", "month", "year"],
                 [("PL", m, 2025, 20.0, "") for m in range(1, 61)])  # fmt: skip
    empty = _frame(["geo"], [])
    lk = {
        "cov": data.Lookup(cov, ["geo", "regis_es", "duration", "year"]),
        "nrr": data.Lookup(nrr, ["geo", "month", "year"]),
        "net": data.Lookup(
            _frame(["geo", "currency", "estruct", "ecase", "year"],
                   [("PL", "EUR", "NET", "P1_NCH_AW67", 2025, 10_000.0, "")]),
            ["geo", "currency", "estruct", "ecase", "year"],
        ),  # fmt: skip
        "dur": data.Lookup(empty.assign(age="", duration="", year=0),
                           ["geo", "age", "duration", "year"]),  # fmt: skip
        "spr": data.Lookup(empty.assign(spfunc="", unit="", year=0),
                           ["geo", "spfunc", "unit", "year"]),  # fmt: skip
    }
    b = costing.benefit_inputs(lk, "PL", 2025)
    assert b["coverage"]["une_12plus"] == pytest.approx(0.025)
    assert b["coverage"]["une_6_11"] == pytest.approx(0.14)
    assert b["benefit"]["une_12plus"] == pytest.approx(2_000)


# Sign-off --------------------------------------------------------------


@pytest.fixture
def tmp_assumptions(tmp_path, monkeypatch):
    src = assumptions.ASSUMPTIONS_YAML.read_text(encoding="utf-8")
    a = tmp_path / "assumptions.yaml"
    a.write_text(src, encoding="utf-8")
    s = tmp_path / "signoffs.yaml"
    s.write_text("# header kept\nsignoffs: []\n", encoding="utf-8")
    monkeypatch.setattr(assumptions, "ASSUMPTIONS_YAML", a)
    monkeypatch.setattr(assumptions, "SIGNOFFS_YAML", s)
    assumptions.clear_cache()
    yield a, s
    assumptions.clear_cache()


def test_signoff_holds_until_the_assumption_changes(tmp_assumptions):
    a_path, s_path = tmp_assumptions
    a = assumptions.get("uptake_low")
    assert assumptions.review(a)["status"] == "not yet reviewed"
    assumptions.sign("uptake_low", by="A Reviewer, Somewhere", on="2026-12-07")
    assert s_path.read_text(encoding="utf-8").startswith("# header kept")
    assert assumptions.review(assumptions.get("uptake_low"))["status"] == "signed off"
    # A slider value, or an edit to the file, makes the review lapse.
    changed = a.with_value({**a.value, "une_6_11": 0.25})
    assert assumptions.review(changed)["status"] == "changed since review"
    a_path.write_text(
        a_path.read_text(encoding="utf-8").replace(
            "Everyone unemployed for a year or more", "Everyone unemployed a year+", 1
        ),
        encoding="utf-8",
    )
    assumptions.clear_cache()
    assert (
        assumptions.review(assumptions.get("uptake_low"))["status"]
        == "changed since review"
    )


def test_every_assumption_is_complete():
    for a in assumptions.load().values():
        assert a.kind in assumptions.KINDS, a.key
        for k in ("name", "url", "detail"):
            assert a.source.get(k), (a.key, k)
        if a.key.startswith("uptake_"):
            assert set(a.value) == set(GROUPS), a.key
            assert all(0 <= v <= 1 for v in a.value.values()), a.key


# Text ------------------------------------------------------------------


def test_jg_glossary_is_complete():
    slugs = [t["slug"] for t in jg_text.glossary()]
    assert len(slugs) == len(set(slugs))
    groups = set(jg_text.groups())
    for t in jg_text.glossary():
        assert t["group"] in groups, t["slug"]
        for k in ("term", "definition", "why"):
            assert t.get(k), (t["slug"], k)
        assert t["source"]["url"].startswith("https://"), t["slug"]
    assert jg_text.label() and jg_text.not_claimed()


def test_every_jg_term_in_templates_exists():
    slugs = {t["slug"] for t in jg_text.glossary()}
    used = set()
    for f in TEMPLATES.rglob("*.html"):
        used |= set(re.findall(r'jg_term "([a-z0-9-]+)"', f.read_text("utf-8")))
    assert used and used <= slugs, sorted(used - slugs)


def test_jg_glossary_markdown_is_in_sync():
    assert (
        jg_text.GLOSSARY_MD.read_text(encoding="utf-8") == jg_text.glossary_markdown()
    ), "docs/jg/glossary.md is out of date: run `python -m engine jg glossary`"


def test_jg_text_avoids_currency_user_wording():
    for name in ("jg_glossary", "jg_limits"):
        body = (jg_text.TEXT_DIR / f"{name}.yaml").read_text(encoding="utf-8")
        assert "currency user" not in body.lower(), name


# Fixed test set ----------------------------------------------------------


@needs_data
@pytest.mark.parametrize("name", list(testset.CASES))
def test_jg_case_reproduces(name):
    manifest = testset.FIXTURE_DIR / f"{name}_manifest.json"
    if not manifest.exists():
        pytest.skip("fixtures not present")
    expected = json.loads(manifest.read_text(encoding="utf-8"))
    res = testset.run_case(name)
    assert res.manifest["params"] == expected["params"]
    assert res.manifest["rates"] == expected["rates"]
    for table, got in testset.outputs(res).items():
        want = pd.read_csv(testset.FIXTURE_DIR / f"{name}_{table}.csv")
        pd.testing.assert_frame_equal(
            got.reset_index(drop=True),
            want,
            check_dtype=False,
            rtol=1e-9,
            atol=1e-9,
        )


@needs_data
@pytest.mark.parametrize("name", ["mid", "median60_nonwage_high"])
def test_net_cost_is_gross_minus_the_listed_items(name):
    c = testset.run_case(name).tables["costs"].dropna(subset=["net_meur"])
    back = sum(c[f"{k}_meur"] for k in costing.COST_ITEMS)
    assert ((c["gross_meur"] - back - c["net_meur"]).abs() < 1e-6).all()
    assert (c["net_meur"] < c["gross_meur"]).all()
    assert (c["net_meur"] > 0).all()
    gross = c["wage_bill_meur"] + c["employer_contributions_meur"] + c["nonwage_meur"]
    assert ((gross - c["gross_meur"]).abs() < 1e-6).all()


@needs_data
def test_wage_options():
    w = testset.run_case("mid").tables["wages"].set_index("country")
    # France pays the statutory minimum, twelve times the monthly rate.
    assert w.at["FR", "wage_basis"] == "statutory minimum wage"
    assert w.at["FR", "wage_annual"] == pytest.approx(
        w.at["FR", "minimum_monthly"] * 12
    )
    for geo in ("AT", "DK", "FI", "IT", "SE"):
        assert "no statutory minimum" in w.at[geo, "wage_basis"]
        assert w.at[geo, "wage_to_median"] == pytest.approx(0.6)
    m = testset.run_case("median_share_low").tables["wages"].set_index("country")
    assert (m["wage_to_median"].dropna() - 0.5).abs().max() < 1e-9


@needs_data
def test_eu_sum_matches_eurostat_aggregate():
    res = testset.run_case("mid")
    p = res.tables["participants"].set_index("country")
    eu = p.loc["EU27_2020"]
    assert eu["states_included"] == 27
    assert abs(eu["slack_persons"] - eu["eurostat_slack_persons"]) < 0.001 * (
        eu["eurostat_slack_persons"]
    )
    low = testset.run_case("low").tables["participants"].set_index("country")
    high = testset.run_case("high").tables["participants"].set_index("country")
    assert (
        low.loc["EU27_2020", "places"] < eu["places"] < high.loc["EU27_2020", "places"]
    )


# Web -------------------------------------------------------------------


@pytest.fixture
def users(db):
    from django.contrib.auth.models import User

    return {
        "staff": User.objects.create_user("staff", password="x", is_staff=True),
        "member": User.objects.create_user("member", password="x"),
    }


PAGES = ["/jg/", "/jg/assumptions/", "/jg/glossary/"]


@pytest.mark.django_db
@pytest.mark.parametrize("public", [False, True])
def test_section_absent_when_off(client, settings, users, public):
    settings.JG_ACCESS = "off"
    settings.PUBLIC_READ_ONLY = public
    client.force_login(users["staff"])
    for url in PAGES:
        assert client.get(url).status_code == 404, url


@pytest.mark.django_db
def test_login_required_even_in_public_read_only(client, settings):
    settings.JG_ACCESS = "login"
    settings.PUBLIC_READ_ONLY = True
    for url in PAGES:
        r = client.get(url)
        assert r.status_code == 302 and "/login/" in r["Location"], url


@pytest.mark.django_db
def test_staff_mode(client, settings, users):
    settings.JG_ACCESS = "staff"
    settings.PUBLIC_READ_ONLY = True
    client.force_login(users["member"])
    assert client.get("/jg/glossary/").status_code == 404
    client.force_login(users["staff"])
    assert client.get("/jg/glossary/").status_code == 200


@pytest.mark.django_db
def test_login_mode_opens_to_members(client, settings, users):
    settings.JG_ACCESS = "login"
    client.force_login(users["member"])
    page = client.get("/jg/assumptions/").content.decode()
    for a in assumptions.load().values():
        assert f'id="{a.key}"' in page
    assert jg_text.label() in page.replace("&#x27;", "'")


@pytest.mark.django_db
def test_capacity_nav_links_only_when_visible(client, settings, users):
    settings.PUBLIC_READ_ONLY = True
    client.force_login(users["member"])
    settings.JG_ACCESS = "off"
    assert "/jg/" not in client.get("/glossary/").content.decode()
    settings.JG_ACCESS = "staff"
    assert "/jg/" not in client.get("/glossary/").content.decode()
    settings.JG_ACCESS = "login"
    assert 'href="/jg/"' in client.get("/glossary/").content.decode()


@needs_data
@pytest.mark.django_db
def test_stored_rows_equal_engine_and_pages_render(client, settings, users):
    from web.jg import bridge
    from web.jg.models import JGRow, JGRun

    settings.JG_ACCESS = "login"
    client.force_login(users["member"])
    res = testset.run_case("mid")
    run = bridge.execute(res.params)
    assert run.run_id == res.run_id
    assert bridge.execute(res.params).pk == run.pk  # found, not rerun
    for table in ("participants", "groups"):
        stored = pd.DataFrame(
            [r.data for r in JGRow.objects.filter(run=run, table=table)]
        )
        want = res.tables[table].reset_index(drop=True)
        pd.testing.assert_frame_equal(
            stored[want.columns], want, check_dtype=False, rtol=0, atol=0
        )
    assert client.get("/jg/").status_code == 200
    assert JGRun.objects.count() == 3  # the three presets
    assert client.get(f"/jg/run/{run.run_id}/").status_code == 200
    assert client.get(f"/jg/run/{run.run_id}/country/FR/").status_code == 200
    assert client.get(f"/jg/run/{run.run_id}/country/XX/").status_code == 404
    lines = client.get(f"/jg/run/{run.run_id}/csv/participants.csv").content
    lines = lines.decode().splitlines()
    assert lines[0].startswith(f"# Job Guarantee run {run.run_id}")
    assert lines[1] == f"# {jg_text.label()}"
    r = client.get("/jg/start/?uptake=high&ltu=6")
    assert r.status_code == 302 and "/jg/run/" in r["Location"]


# Live preview (stage 3) ---------------------------------------------------


def test_params_for_rates_matches_presets_and_falls_back_to_custom():
    from engine.jg.participants import params_for_rates, preset_rates

    for months in (12, 6):
        for u, r in preset_rates(months).items():
            p = params_for_rates(r, months)
            assert (p.uptake, p.rates) == (u, ())
            assert p.ltu_months == months or preset_rates(p.ltu_months)[u] == r
    r = dict(preset_rates(12)["mid"], uemp_pt=0.05)
    p = params_for_rates(r, 12, wage="median60")
    assert p.uptake == "custom" and p.wage == "median60"
    assert dict(p.rates) == {g: round(v, 4) for g, v in r.items()}


@pytest.mark.django_db
def test_preview_and_save_need_access_and_post(client, settings, users):
    settings.JG_ACCESS = "off"
    client.force_login(users["member"])
    for url in ("/jg/explore/", "/jg/explore/preview/", "/jg/explore/save/"):
        assert client.post(url).status_code == 404, url
    settings.JG_ACCESS = "login"
    assert client.get("/jg/explore/preview/").status_code == 405
    assert client.get("/jg/explore/save/").status_code == 405
    client.logout()
    r = client.post("/jg/explore/preview/")
    assert r.status_code == 302 and "/login/" in r["Location"]


def _form(rates_pct: dict, **extra) -> dict:
    return {**{f"r_{g}": v for g, v in rates_pct.items()}, **extra}


@needs_data
@pytest.mark.django_db
def test_preview_stores_nothing_and_save_keeps_a_run(client, settings, users):
    from engine.jg.participants import preset_rates
    from web.jg.models import JGRow, JGRun

    settings.JG_ACCESS = "login"
    client.force_login(users["member"])
    page = client.get("/jg/explore/?uptake=low")
    assert page.status_code == 200
    assert "Preview, not saved" in page.content.decode()
    mid = {g: round(v * 100) for g, v in preset_rates(12)["mid"].items()}
    custom = dict(mid, uemp_pt=5)
    r = client.post("/jg/explore/preview/", _form(custom, ltu="12", wage="minimum"))
    body = r.content.decode()
    assert r.status_code == 200 and "<html" not in body
    assert "Your own uptake rates" in body and "custom uptake rates" in body
    assert JGRun.objects.count() == 0 and JGRow.objects.count() == 0

    # Saving the preset's rates gives the preset's run, not a custom one.
    r = client.post("/jg/explore/save/", _form(mid, ltu="12"))
    run = JGRun.objects.get()
    assert r["Location"].endswith(f"/jg/run/{run.run_id}/")
    assert run.params["uptake"] == "mid" and not run.user_defined
    r = client.post(
        "/jg/explore/save/",
        _form(custom, ltu="12", wage="median_share", share_pct="55"),
    )
    run = JGRun.objects.exclude(params__uptake="mid").get()
    assert run.user_defined and run.provisional
    assert run.params["wage_share"] == 0.55
    assert dict(map(tuple, run.params["rates"]))["uemp_pt"] == 0.05
    page = client.get(f"/jg/explore/?from={run.run_id}").content.decode()
    assert 'name="r_uemp_pt" min="0" max="100" step="5" value="5"' in page


# Fiscal rules, NAWRU, poverty line, evidence (stage 4) ----------------------

DASHES = "[" + chr(0x2013) + chr(0x2014) + "]"


def test_jg_hand_kept_files_avoid_dashes_and_currency_user_wording():
    here = Path(data.__file__).resolve().parent
    for name in ("assumptions.yaml", "fiscal_rules.yaml", "evidence.yaml"):
        body = (here / name).read_text(encoding="utf-8")
        assert not re.search(DASHES, body), name
        assert "currency user" not in body.lower(), name
    for t in (here.parents[1] / "web" / "jg" / "templates" / "jg").glob("*.html"):
        assert not re.search(DASHES, t.read_text(encoding="utf-8")), t.name


def test_rules_wording_by_euro_membership():
    from engine.jg import fiscal

    assert "rules-bound issuer of the euro" in fiscal.wording("FR")
    assert "own currency" in fiscal.wording("PL")
    assert "each state" in fiscal.wording("EU27_2020")
    r = fiscal.rules()
    assert r["reference_values"] == {**r["reference_values"], "deficit_pct_gdp": 3}
    for geo in list(r["edp"]["states"] or {}) + list(
        r["defence_clause"]["states"] or {}
    ):
        assert geo in data.member_states()["states"], geo


def _fiscal_lk(b9=-4.0, gd=110.0):
    class L:
        def __init__(self, d):
            self.d = d

        def get(self, **kw):
            v = self.d.get(tuple(kw.values()))
            return data.MISSING if v is None else data.Value(v)

    return {
        "gov": L({("FR", "B9", "PC_GDP", 2025): b9, ("FR", "GD", "PC_GDP", 2025): gd}),
        "ameco": L(
            {
                ("FR", "nawru", 2025): 7.0,
                ("FR", "unemployment_rate", 2025): 7.5,
                ("FR", "labour_force", 2025): 30000.0,
            }
        ),
        "pov": L({("FR", 2025): 16000.0}),
    }


def test_fiscal_sums_are_the_named_sums():
    from engine.jg import fiscal

    params = JGParams(countries=("FR",))
    part = pd.DataFrame([{"country": "FR", "persons_une_12plus": 500000.0}])
    costs = pd.DataFrame(
        [
            {
                "country": "FR",
                "net_pct_gdp": 0.01,
                "gross_pct_gdp": 0.015,
                "gross_meur": 45000.0,
                "benefits_saved_meur": 5000.0,
                "gdp_meur": 3000000.0,
                "net_pay_annual": 20000.0,
            }
        ]
    )
    f = fiscal.fiscal_table(params, part, costs, lk=_fiscal_lk()).iloc[0]
    assert f["deficit_pct_gdp"] == pytest.approx(0.04)
    assert f["deficit_with_jg_pct_gdp"] == pytest.approx(0.05)
    assert f["room_to_reference_pct_gdp"] == pytest.approx(-0.01)
    assert f["debt_pct_gdp"] == pytest.approx(1.10) and f["debt_over_reference"]
    assert f["net_expenditure_upper_pct_gdp"] == pytest.approx(0.015)
    assert f["net_expenditure_lower_pct_gdp"] == pytest.approx(40000 / 3000000)
    assert f["nawru_persons"] == pytest.approx(0.07 * 30000 * 1000)
    assert f["net_pay_to_poverty_line"] == pytest.approx(1.25)
    surplus = fiscal.fiscal_table(params, part, costs, lk=_fiscal_lk(b9=2.0)).iloc[0]
    assert surplus["deficit_pct_gdp"] == pytest.approx(-0.02)
    assert not surplus["deficit_over_reference"]


def test_balance_filter_reads_deficit_or_surplus():
    from web.jg.templatetags.jg_explain import balance

    assert balance(0.051) == "deficit 5.1%"
    assert balance(-0.036) == "surplus 3.6%"
    assert balance(None) == "n/a"


def test_evidence_file_is_complete():
    from engine.jg import evidence

    evidence.clear_cache()
    doc = evidence.load()
    assert doc["as_of"]
    keys = [s["key"] for s in evidence.schemes() + evidence.precedents()]
    assert len(keys) == len(set(keys))
    for s in evidence.schemes():
        assert s["country"] in data.member_states()["states"], s["key"]


@needs_data
def test_fiscal_table_in_every_run():
    res = testset.run_case("mid")
    f = res.tables["fiscal"].set_index("country")
    c = res.tables["costs"].set_index("country")
    assert len(f) == 29
    states = f.drop(index=["EU27_2020", "EA21"])
    want = states["deficit_pct_gdp"] + c.loc[states.index, "net_pct_gdp"]
    pd.testing.assert_series_equal(
        states["deficit_with_jg_pct_gdp"], want, check_names=False
    )
    assert states["nawru_persons"].notna().all()
    assert states["poverty_line"].notna().all()
    assert f.loc["EU27_2020", "nawru_persons"] == pytest.approx(
        states["nawru_persons"].sum()
    )


@needs_data
@pytest.mark.django_db
def test_rules_and_evidence_pages_render(client, settings, users):
    from web.jg import bridge

    settings.JG_ACCESS = "login"
    client.force_login(users["member"])
    run = bridge.execute(JGParams(uptake="low"))
    page = client.get(f"/jg/run/{run.run_id}/").content.decode()
    assert 'id="rules"' in page and 'id="poverty"' in page
    page = client.get(f"/jg/run/{run.run_id}/country/PL/").content.decode()
    assert "own currency" in page
    assert client.get("/jg/evidence/").status_code == 200
    assert client.get(f"/jg/run/{run.run_id}/csv/fiscal.csv").status_code == 200


# Supply chain (stage 5) ------------------------------------------------------


def test_purchases_add_up_and_use_known_codes():
    from engine import concordance
    from engine.jg import supply_chain

    doc = supply_chain.purchases()
    codes = set(concordance.load()["figaro_code"])
    for ln in doc["lines"]:
        assert ln["code"] in codes, ln
        assert ln["basis"] in ("P51G", "P3_S13"), ln
    assert not supply_chain.confirmed() or doc["confirmed_by"]


@needs_data
def test_supply_demand_is_purchases_plus_spending():
    res = testset.run_case("mid")
    s = res.tables["supply"].set_index("country")
    c = res.tables["costs"].set_index("country")
    d = res.tables["supply_demand"].groupby("country")["meur"].sum()
    staff = (
        1 - __import__("engine.jg.supply_chain", fromlist=["x"]).purchases()["staff"]
    )
    for geo in s.index:
        assert s.at[geo, "demand_meur"] == pytest.approx(d[geo], rel=1e-9)
        assert s.at[geo, "household_meur"] == pytest.approx(
            c.at[geo, "extra_spending_meur"]
        )
        assert s.at[geo, "purchases_meur"] == pytest.approx(
            c.at[geo, "nonwage_meur"] * staff
        )
    shares = s[
        ["required_home_share", "required_rest_eu_share", "required_non_eu_share"]
    ]
    assert (shares.sum(axis=1) - 1).abs().max() < 1e-9
    assert "the list of what the places buy not yet reviewed" in (
        res.manifest["provisional_reasons"]
    )


@needs_data
def test_preview_leaves_out_supply_but_keeps_the_run_id():
    from engine.jg import pipeline

    p = JGParams(uptake="low")
    quick, full = pipeline.run(p, supply=False), pipeline.run(p)
    assert quick.run_id == full.run_id
    assert "supply" not in quick.tables and "supply" in full.tables
    pd.testing.assert_frame_equal(quick.tables["costs"], full.tables["costs"])


@needs_data
@pytest.mark.django_db
def test_supply_sections_render(client, settings, users):
    from web.jg import bridge

    settings.JG_ACCESS = "login"
    client.force_login(users["member"])
    run = bridge.execute(JGParams(uptake="mid"))
    assert 'id="supply"' in client.get(f"/jg/run/{run.run_id}/").content.decode()
    page = client.get(f"/jg/run/{run.run_id}/country/DE/").content.decode()
    assert "Where the spending lands" in page and "Participants' spending" in page


# Prices (stage 6) --------------------------------------------------------------


def _tiny_price_model():
    import numpy as np

    from engine import prices

    A = np.array([[0.2, 0.1], [0.3, 0.4]])
    return prices.PriceModel(
        "test",
        0,
        ["XA"],
        ["i1", "i2"],
        A,
        np.array([0.5, 0.3]),
        {"XA": np.array([0.6, 0.3])},
        {"XA": 100.0},
        "none",
        "none",
    )


def test_price_trace_matches_hand_solution():
    import numpy as np

    from engine import prices

    pm = _tiny_price_model()
    dc = np.array([0.01, 0.02])
    # dp = (I - A')^-1 dc, solved by hand for the 2x2 case.
    a = pm.A
    det = (1 - a[0, 0]) * (1 - a[1, 1]) - a[1, 0] * a[0, 1]
    want = np.array(
        [
            ((1 - a[1, 1]) * dc[0] + a[1, 0] * dc[1]) / det,
            (a[0, 1] * dc[0] + (1 - a[0, 0]) * dc[1]) / det,
        ]
    )
    got = prices.trace(pm, dc)
    np.testing.assert_allclose(got, want)
    np.testing.assert_allclose(
        prices.trace(pm, dc, 0.5), np.linalg.solve(np.eye(2) - 0.5 * pm.A.T, 0.5 * dc)
    )
    assert prices.basket_change(pm, "XA", got) == pytest.approx(
        0.6 * want[0] + 0.3 * want[1]
    )


def test_spillover_cases():
    from engine.jg.prices_jg import spillover

    assert spillover(100, 150, 100, 0.2) == (0.0, 0.0, "")
    share, rise, note = spillover(100, 150, 125, 0.2)
    assert share == pytest.approx(0.1) and rise == pytest.approx(12.5) and not note
    share, rise, note = spillover(100, 150, 175, 0.2)
    assert (
        share == pytest.approx(0.2)
        and rise == pytest.approx(50)
        and "lower bound" in note
    )
    share, rise, note = spillover(160, 150, 170, 0.1)
    assert share == 0.1 and rise == 10 and "at or above" in note


@needs_data
def test_minimum_wage_has_no_price_effect_and_higher_wage_some():
    res = testset.run_case("mid")
    p = res.tables["prices"].set_index("country")
    assert (p["pay_bill_rise"].dropna() == 0).all()
    assert p["basket_change"].abs().max() < 1e-12
    hi = testset.run_case("median60_nonwage_high").tables["prices"].set_index("country")
    assert 0 < hi.at["EU27_2020", "basket_change"] < 0.01
    states = hi.drop(index=["EU27_2020", "EA21"])
    assert (states["basket_change"] >= states["basket_change_own"] - 1e-12).all()


@needs_data
@pytest.mark.django_db
def test_price_sections_render(client, settings, users):
    from web.jg import bridge

    settings.JG_ACCESS = "login"
    client.force_login(users["member"])
    run = bridge.execute(JGParams(uptake="mid", wage="median60"))
    page = client.get(f"/jg/run/{run.run_id}/").content.decode()
    assert 'id="prices"' in page and "not an inflation forecast" in page
    page = client.get(f"/jg/run/{run.run_id}/country/EE/").content.decode()
    assert "pay bill" in page
    r = client.post(
        "/jg/explore/preview/",
        {f"r_{g}": 50 for g in GROUPS} | {"ltu": "12", "wage": "median60"},
    )
    assert "Pay bill rise" in r.content.decode()


def test_method_note_exists_and_has_no_dashes():
    note = Path(__file__).resolve().parents[1] / "docs" / "jg" / "method-note.md"
    text_ = note.read_text(encoding="utf-8")
    assert "rules-bound issuers of the euro" in text_
    assert "–" not in text_ and "—" not in text_


@needs_data
def test_history_runs_from_2009_with_costs_from_2015():
    from engine.jg import history

    params = JGParams(uptake="mid", countries=("FR", "EL", "DE"))
    h = history.history_table(params)
    assert sorted(h["year"].unique()) == list(range(2009, params.year + 1))
    early = h[h["year"] < history.COST_FIRST_YEAR]
    assert early["net_meur"].isna().all() and (early["places"] > 0).all()
    assert (early["history_note"] == "costs from 2015").all()
    late = h[(h["year"] >= history.COST_FIRST_YEAR) & (h["country"] == "FR")]
    assert late["net_meur"].notna().all()
    # The run's own year matches the run's own tables.
    from engine.jg import pipeline

    res = pipeline.run(params, supply=False)
    now = h[h["year"] == params.year].set_index("country")
    costs = res.tables["costs"].set_index("country")
    for geo in ("FR", "EL", "DE"):
        assert now.at[geo, "places"] == pytest.approx(costs.at[geo, "places"])
        assert now.at[geo, "net_meur"] == pytest.approx(costs.at[geo, "net_meur"])


def test_run_id_includes_the_method():
    from engine.jg import pipeline as pl

    p = JGParams()
    srcs = [{"file": "x", "sha256": "0", "role": "data"}]
    a = pl.run_id_for(p, srcs)
    old = pl.METHOD
    try:
        pl.METHOD = old + " changed"
        assert pl.run_id_for(p, srcs) != a
    finally:
        pl.METHOD = old


@needs_data
def test_history_sections_render(client, settings, users):
    from web.jg import bridge

    settings.JG_ACCESS = "login"
    client.force_login(users["member"])
    run = bridge.execute(JGParams(uptake="mid"))
    page = client.get(f"/jg/run/{run.run_id}/").content.decode()
    assert 'id="history"' in page and "<svg" in page and "costs from 2015" in page
    page = client.get(f"/jg/run/{run.run_id}/country/EL/").content.decode()
    assert 'id="history"' in page and "2009" in page
    r = client.get(f"/jg/run/{run.run_id}/csv/history.csv")
    assert r.status_code == 200 and b"history_note" in r.content


@needs_data
def test_regions_add_up_to_about_the_national_figure():
    from engine.jg import regions

    params = JGParams(uptake="low")
    r = regions.regions_table(params)
    assert set(r["country"]) == set(params.countries)
    assert r["region"].str.len().eq(4).all() and r["region"].is_unique
    assert (r["places"] == r["ltu_persons"]).all()  # every preset: rate 1
    share = r.groupby("country")["share_of_state"].sum()
    assert share.round(6).eq(1).all()
    groups = participants.groups_table(params).set_index(["country", "group"])
    national = groups["persons"].xs("une_12plus", level="group")
    ratio = r.groupby("country")["ltu_persons"].sum() / national
    # Suppressed small regions make the sum fall short (Germany about 83%).
    assert ratio.between(0.75, 1.1).all(), ratio.sort_values().head()
    assert ratio[["FR", "IT", "ES"]].between(0.95, 1.05).all()


def test_region_map_covers_every_region_in_the_data():
    import json as js

    names = js.loads(
        (
            Path(__file__).resolve().parents[1] / "web/jg/static/jg/regions_map.json"
        ).read_text(encoding="utf-8")
    )["names"]
    assert len(names) == 244 and "ITF3" in names and "FRY5" in names


@needs_data
def test_regions_page_renders(client, settings, users):
    from web.jg import bridge

    settings.JG_ACCESS = "login"
    client.force_login(users["member"])
    run = bridge.execute(JGParams(uptake="mid"))
    page = client.get(f"/jg/run/{run.run_id}/regions/").content.decode()
    assert "<svg" in page and "Campania" in page and "Not on the map" in page
    page = client.get(f"/jg/run/{run.run_id}/").content.decode()
    assert 'id="regions"' in page
    page = client.get(f"/jg/run/{run.run_id}/country/IT/").content.decode()
    assert 'id="regions"' in page and "Sicilia" in page
    assert client.get(f"/jg/run/{run.run_id}/csv/regions.csv").status_code == 200


@pytest.fixture
def reviews_file(tmp_path, monkeypatch):
    from engine.jg import state_review

    f = tmp_path / "state_reviews.yaml"
    f.write_text("# test\nreviews: []\n", encoding="utf-8")
    monkeypatch.setattr(state_review, "REVIEWS_YAML", f)
    state_review.clear_cache()
    yield f
    state_review.clear_cache()


@needs_data
def test_state_review_counts_until_a_checked_value_changes(reviews_file):
    from engine.jg import state_review as sr

    tables = sr.reference_tables()
    assert sr.status(tables, "FR")["status"] == "not yet reviewed"
    entry = sr.review_state("FR", "A Reviewer, Somewhere", "2026-12-10")
    assert entry["figures"]["net_meur"] > 0
    assert "A Reviewer" in reviews_file.read_text(encoding="utf-8")
    assert sr.status(tables, "FR")["status"] == "reviewed"
    assert sr.status(tables, "DE")["status"] == "not yet reviewed"
    tables["costs"].loc["FR", "net_tax_rate"] += 0.01  # new data
    st = sr.status(tables, "FR")
    assert st["status"] == "changed since review"
    assert st["reviewed_net_meur"] == entry["figures"]["net_meur"]


def test_state_review_refuses_bad_input(reviews_file):
    from engine.jg import state_review as sr

    for args in (
        ("UK", "A", "2026-12-10"),
        ("FR", " ", "2026-12-10"),
        ("FR", "A", "10/12"),
    ):
        with pytest.raises(ValueError):
            sr.review_state(*args)


@needs_data
def test_review_pages_render(client, settings, users, reviews_file):
    from engine.jg import state_review as sr
    from web.jg import bridge

    sr.review_state("EL", "A Reviewer, Somewhere", "2026-12-10")
    settings.JG_ACCESS = "login"
    client.force_login(users["member"])
    page = client.get("/jg/reviews/").content.decode()
    assert "1 of 27 states reviewed" in page and "A Reviewer" in page
    run = bridge.execute(sr.REFERENCE)
    page = client.get(f"/jg/run/{run.run_id}/country/EL/").content.decode()
    assert 'id="review"' in page and "Reviewed by A Reviewer" in page
    page = client.get(f"/jg/run/{run.run_id}/country/FR/").content.decode()
    assert "Not yet reviewed" in page and "What a reviewer checks" in page
    page = client.get(f"/jg/run/{run.run_id}/").content.decode()
    assert "1 of 27 states so far" in page
