import pandas as pd
import pytest

from greenchoice.preprocess.capacity import apply_title_capacity, capacity_from_title


@pytest.mark.parametrize(("name", "category", "expected"), [
    ("Altus AL CM 81050 1000 Devir 8 kg Çamaşır Makinesi", "washing_machine", 8.0),
    ("Grundig GPWM 92633 9KG 1200 Devir Çamaşır Makinesi", "washing_machine", 9.0),
    ("Electrolux EW6F9452T 10,5kg 1400 Dev", "washing_machine", 10.5),
    ("Hoover Hbr 410bl10-17 10 Kg Çamaşır Makinesi", "washing_machine", 10.0),
    ("Marka X 10/6 kg Kurutmalı Çamaşır Makinesi", "washing_machine", 10.0),
    ("Profilo 631 Lt Buzdolabı 479 Lt Soğutucu 152 Lt Dondurucu", "refrigerator", 631.0),
    ("Siemens KG86PFIC0N 624 L Alttan Donduruculu", "refrigerator", 624.0),
    ("Samsung RB50RS334WW/TR Kombi Buzdolabı", "refrigerator", None),
    ("Beko 970477 MB No Frost Buzdolabı", "refrigerator", None),
    ("Buzdolabı 70 kg ağırlık", "refrigerator", None),
    ("Çamaşır Makinesi 70 kg", "washing_machine", None),
    (None, "refrigerator", None),
])
def test_capacity_is_read_from_the_title_with_its_unit(name, category, expected):
    assert capacity_from_title(name, category) == expected


def test_title_outranks_the_shop_value_and_the_source_is_kept():
    out = apply_title_capacity(pd.DataFrame({
        "name": ["Altus 8 kg", "Arçelik 9120", "Beko 9120"],
        "category": ["washing_machine"] * 3, "capacity": [11.0, 9.0, None]}))
    assert out["capacity"].tolist()[:2] == [8.0, 9.0] and pd.isna(out.loc[2, "capacity"])
    assert out["capacity_source"].tolist()[:2] == ["title", "data"]
    assert pd.isna(out.loc[2, "capacity_source"])
