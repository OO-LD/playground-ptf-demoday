"""AC 12: the YAML/JSON switch shows the same document in JSON and back in YAML without data loss."""

import json

import pytest
import yaml
from conftest import ORG_INSTANCE, ORG_SCHEMA, PERSON_INSTANCE, PERSON_SCHEMA

TITLES = (PERSON_INSTANCE, PERSON_SCHEMA, ORG_INSTANCE, ORG_SCHEMA)


def switch(pg, title, label):
    pg.expand(title)
    pg.card(title).get_by_role("button", name=label, exact=True).click()


@pytest.mark.parametrize("title", TITLES)
def test_format_round_trip(pg, title):
    pg.run_steps(5)
    original = yaml.safe_load(pg.text(title))
    assert isinstance(original, dict) and original

    switch(pg, title, "JSON")
    text = pg.wait_text(title, lambda t: t.lstrip().startswith("{"))
    assert json.loads(text) == original
    assert pg.blocks(title) == []  # the switch removes the color blocks of the editor (SPEC 12.4)

    switch(pg, title, "YAML")
    text = pg.wait_text(title, lambda t: not t.lstrip().startswith("{"))
    assert yaml.safe_load(text) == original
    # the other editors are not changed by the switch
    for other in TITLES:
        if other != title:
            assert not pg.text(other).lstrip().startswith("{")
