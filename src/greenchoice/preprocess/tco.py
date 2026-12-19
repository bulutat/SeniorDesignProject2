"""Uzun vadeli toplam kullanım maliyeti (TCO).

TCO = fiyat + ömür (yıl) x (yıllık kWh x elektrik fiyatı + yıllık su m3 x su fiyatı)

Buzdolabında yıllık kWh doğrudan etikette yazar. Çamaşır makinesinde etiket 100 yıkama
başına kWh verir; yıllık değer kategori yapılandırmasındaki annual_cycles ile bulunur.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from greenchoice.config import categories_config


def annual_kwh(row: pd.Series, cat_cfg: dict) -> float | None:
    if pd.notna(row.get("energy_kwh_per_year")):
        return float(row["energy_kwh_per_year"])
    cycles = cat_cfg.get("annual_cycles")
    if cycles and pd.notna(row.get("energy_kwh_per_100_cycles")):
        return float(row["energy_kwh_per_100_cycles"]) * cycles / 100
    return None


def annual_water_m3(row: pd.Series, cat_cfg: dict) -> float:
    cycles = cat_cfg.get("annual_cycles")
    if cycles and pd.notna(row.get("water_l_per_cycle")):
        return float(row["water_l_per_cycle"]) * cycles / 1000
    return 0.0


@dataclass(frozen=True)
class LifetimeCost:
    price_tl: float
    years: int
    electricity_tl_per_year: float
    water_tl_per_year: float

    @property
    def total_tl(self) -> float:
        return self.price_tl + self.years * (self.electricity_tl_per_year + self.water_tl_per_year)


WEEKS_PER_YEAR = 52


def lifetime_cost(row: pd.Series | dict, cfg: dict, electricity_price: float | None = None,
                  water_price: float | None = None, washes_per_week: float | None = None) -> LifetimeCost | None:
    """None without a price or an energy label. Arguments left out use the sourced defaults."""
    cat_cfg = cfg["categories"].get(row["category"], {})
    if washes_per_week is not None and cat_cfg.get("annual_cycles"):
        cat_cfg = cat_cfg | {"annual_cycles": washes_per_week * WEEKS_PER_YEAR}
    kwh = annual_kwh(row, cat_cfg)
    if kwh is None or pd.isna(row.get("price_tl")):
        return None
    defaults = cfg["defaults"]
    electricity = defaults["electricity_price_tl_per_kwh"] if electricity_price is None else electricity_price
    water = defaults["water_price_tl_per_m3"] if water_price is None else water_price
    return LifetimeCost(float(row["price_tl"]), cat_cfg.get("lifetime_years", 10), kwh * electricity,
                        annual_water_m3(row, cat_cfg) * water)


def add_tco(products: pd.DataFrame, cfg: dict | None = None) -> pd.DataFrame:
    cfg = cfg or categories_config()
    out = products.copy()
    kwh, tco = [], []
    for _, row in out.iterrows():
        kwh.append(annual_kwh(row, cfg["categories"].get(row["category"], {})))
        cost = lifetime_cost(row, cfg)
        tco.append(None if cost is None else cost.total_tl)
    out["annual_kwh"] = pd.to_numeric(pd.Series(kwh, index=out.index), errors="coerce")
    out["tco_tl"] = pd.to_numeric(pd.Series(tco, index=out.index), errors="coerce")
    return out
