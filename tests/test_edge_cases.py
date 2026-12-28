"""Randfälle: Verzerrung, Blätter, Anzeigeformate, gleiche Karten, unbekannte Werte."""

import pytest

import tfg_evaluation as V
import tfg_rumpf as R
import tfg_tables as TB


def test_45_blaetter_und_paarungen(cfg):
    keys = [R.leaf_key(s) for s in cfg.leaves]
    assert len(keys) == len(set(keys)) == 45
    assert {h for _, h in keys} == {"cc", "rc", "crc", "rrc", "crrc"}
    assert ((0, 0), "cc") in keys          # zwei Karten je Rang: auch Bube gegen Bube


def test_faktor_eins_ist_die_ausgangsstrategie(cfg, blueprints):
    bp = blueprints["cfr10"]
    for p, a in ((0, "f"), (1, "r")):
        out = R.biased(cfg.T, bp, p, a, factor=1.0)
        assert all(x == pytest.approx(y) for r1, r2 in zip(out[p], bp[p]) for x, y in zip(r1, r2))


def test_verzerrung_nur_in_runde_2_und_normiert(cfg, blueprints):
    bp = blueprints["cfr10"]
    out = R.biased(cfg.T, bp, 1, "f")
    assert out[0] == bp[0]
    for i, key in enumerate(cfg.T.ilist[1]):
        assert sum(out[1][i]) == pytest.approx(1.0)
        if key[2] is None:
            assert out[1][i] == bp[1][i]
    changed = [i for i, key in enumerate(cfg.T.ilist[1]) if out[1][i] != pytest.approx(bp[1][i])]
    assert changed and all(cfg.T.ilist[1][i][2] is not None for i in changed)


def test_vier_fortsetzungen_eine_bei_eins(cfg, blueprints):
    bp = blueprints["cfr10"]
    assert len(R.continuations(cfg.T, bp, 1, "eins")) == 1
    assert len(R.continuations(cfg.T, bp, 1, "vier")) == 4
    with pytest.raises(ValueError):
        R.continuations(cfg.T, bp, 1, "drei")


def test_rumpf_hat_keine_wahlknoten_bei_einem_wert(cfg, blueprints):
    bp = blueprints["cfr10"]
    one, _ = R.trunk_game(cfg, bp, 0, "eins")
    four, _ = R.trunk_game(cfg, bp, 0, "vier")
    assert not [k for k in one.ilist[1] if k[1] == "fort"]
    assert len([k for k in four.ilist[1] if k[1] == "fort"]) == 3 * 5      # Karte mal Verlauf


def test_zahlformate_an_den_grenzen():
    assert V.number(-1e-12) == "0,00" and V.number(-0.5) == "−0,50" and V.signed(0.0) == "0,00" and V.signed(0.5) == "+0,50"
    assert V.loss_text(0.0) == "0" and V.loss_text(-1e-9) == "0" and V.loss_text(1e-6) == "unter 0,001"
    assert V.loss_text(0.00099) == "unter 0,001" and V.loss_text(0.001) == "0,001" and V.loss_text(0.0099) == "0,010" and V.loss_text(0.01) == "0,01"
    assert V.exploit_text(0.0) == "0" and V.exploit_text(0.0005) == "0,0005" and V.exploit_text(0.0268) == "0,027" and V.exploit_text(1.2209) == "1,22"


def test_fehlende_oder_veraltete_reihen_geben_none(tmp_path, monkeypatch):
    monkeypatch.setattr(TB, "TABLES_FILE", tmp_path / "gibt_es_nicht.json")
    assert TB.load_tables() is None
    bad = tmp_path / "tables.json"
    bad.write_text('{"generator_hash": "0000"}', encoding="utf-8")
    monkeypatch.setattr(TB, "TABLES_FILE", bad)
    assert TB.load_tables() is None
    bad.write_text("kein json", encoding="utf-8")
    assert TB.load_tables() is None
