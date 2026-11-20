"""AC 14: with all requests to hosts other than localhost aborted, the bundled page loads and passes
the checks of AC 1 to 6. The fixture `pg_offline` aborts them (see conftest.py)."""

import pytest
import test_ac_01_initial
import test_ac_02_schema_reference
import test_ac_03_context
import test_ac_04_json_schema
import test_ac_05_second_node
import test_ac_06_link_both

FLOWS = [
    test_ac_01_initial.test_initial_page,
    test_ac_02_schema_reference.test_schema_reference,
    test_ac_03_context.test_context_snippet,
    test_ac_04_json_schema.test_json_schema_snippet,
    test_ac_05_second_node.test_second_node,
    test_ac_06_link_both.test_link_both,
]


@pytest.mark.parametrize("flow", FLOWS, ids=lambda f: f.__module__)
def test_flow_without_internet(pg_offline, flow):
    flow(pg_offline)
    print("blocked requests:", pg_offline.blocked)


def test_external_requests_are_blocked(pg_offline):
    """The block works: a request to another host from the page fails."""
    result = pg_offline.page.evaluate(
        "() => fetch('https://cdn.jsdelivr.net/npm/vis-network/package.json').then(() => 'ok', () => 'blocked')"
    )
    assert result == "blocked"
