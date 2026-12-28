"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen; die Blattwert-Skizze hat für jede Lage Werte."""

import tfg_constants as C
import tfg_presets as P
import tfg_rumpf as R


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_valid_choices():
    for preset in C.PRESETS.values():
        assert preset["bp"] in R.BLUEPRINTS


def test_default_preset_equals_the_default_settings():
    first = next(iter(C.PRESETS.values()))
    assert first == {"bp": C.DEFAULT_BLUEPRINT} == {"bp": P.SETTING_SPECS["bp_select"].default}


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)
    assert set(C.BLUEPRINT_LABELS) == set(R.BLUEPRINTS)


def test_labels_for_every_leaf(cfg):
    keys = {R.leaf_key(s) for s in cfg.leaves}
    assert {h for _, h in keys} == set(C.HISTORY_LABELS)
    assert {cards for cards, _ in keys} == set(C.CARD_PAIRS)


def test_tables_have_leaf_values_for_every_selectable_situation(tables):
    for name in R.BLUEPRINTS:
        entries = tables["leaf_values"][name]
        assert len(entries) == 45
        for pair in C.CARD_PAIRS:
            for history in C.HISTORY_LABELS:
                assert len(entries[f"{pair[0]}{pair[1]}:{history}"]) == 4
