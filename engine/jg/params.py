"""Parameters of a Job Guarantee run.

A run is fully described by these parameters, the assumptions file, the
sign-off file and the checksums of the data it read. Choices a reader makes
(uptake preset, wage option, ranges) are parameters; the values behind each
choice are assumptions in ``assumptions.yaml``.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass

from engine.sources._common import EU27

GROUPS = ("une_12plus", "une_6_11", "une_lt6", "uemp_pt", "nseek_avl", "seek_navl")
GROUP_LABELS = {
    "une_12plus": "Unemployed 12 months or more",
    "une_6_11": "Unemployed 6 to 11 months",
    "une_lt6": "Unemployed less than 6 months",
    "uemp_pt": "Part-time, want more hours",
    "nseek_avl": "Available, not seeking",
    "seek_navl": "Seeking, not yet available",
}
UPTAKES = ("low", "mid", "high", "custom")
UPTAKE_LABELS = {"low": "Low", "mid": "Middle", "high": "High", "custom": "Custom"}
WAGES = ("minimum", "median60", "median_share")
WAGE_LABELS = {
    "minimum": "National minimum wage",
    "median60": "60% of the median wage",
    "median_share": "Chosen share of the median wage",
}
NONWAGE = ("low", "mid", "high")
NONWAGE_LABELS = {"low": "Low", "mid": "Middle", "high": "High"}


@dataclass(frozen=True)
class JGParams:
    year: int = 2025  # labour force survey year
    uptake: str = "mid"
    # Long-term unemployment threshold for the low preset: 12 months
    # (Eurostat, both European pilots) or 6 (the MMTUK paper).
    ltu_months: int = 12
    # Custom uptake: (group, rate) pairs replacing the middle preset's rates.
    rates: tuple[tuple[str, float], ...] = ()
    countries: tuple[str, ...] = EU27
    # The wage a place pays (engine/jg/wages.py) and the non-wage costs.
    wage: str = "minimum"
    wage_share: float = 0.6  # used only by the "median_share" option
    nonwage: str = "mid"

    def __post_init__(self):
        if self.uptake not in UPTAKES:
            raise ValueError(f"uptake must be one of {UPTAKES}")
        if self.ltu_months not in (6, 12):
            raise ValueError("ltu_months must be 6 or 12")
        for g, r in self.rates:
            if g not in GROUPS:
                raise ValueError(f"unknown group {g!r}")
            if not 0.0 <= r <= 1.0:
                raise ValueError(f"rate for {g} must be between 0 and 1")
        if self.rates and self.uptake != "custom":
            raise ValueError("rates are only for the custom uptake")
        if self.wage not in WAGES:
            raise ValueError(f"wage must be one of {WAGES}")
        if not 0.3 <= self.wage_share <= 1.0:
            raise ValueError("wage_share must be between 0.3 and 1")
        if self.wage != "median_share" and self.wage_share != 0.6:
            raise ValueError("wage_share is only for the median_share option")
        if self.nonwage not in NONWAGE:
            raise ValueError(f"nonwage must be one of {NONWAGE}")
        unknown = set(self.countries) - set(EU27)
        if unknown:
            raise ValueError(f"not EU member states: {sorted(unknown)}")

    def as_dict(self) -> dict:
        d = asdict(self)
        d["countries"] = list(self.countries)
        d["rates"] = [list(p) for p in self.rates]
        return d

    def digest(self) -> str:
        blob = json.dumps(self.as_dict(), sort_keys=True).encode()
        return hashlib.sha256(blob).hexdigest()


def from_dict(d: dict) -> JGParams:
    d = dict(d)
    d["countries"] = tuple(d["countries"])
    d["rates"] = tuple((g, float(r)) for g, r in d.get("rates", ()))
    if "wage_share" in d:
        d["wage_share"] = float(d["wage_share"])
    return JGParams(**d)
