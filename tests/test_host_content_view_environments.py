from types import SimpleNamespace

import pytest

from plugins.module_utils.foreman_helper import HostMixin


@pytest.mark.parametrize('current, requested, expected', [
    pytest.param(None, ['Prod/Z', 'Dev/A', 'Prod/Z'], {'content_view_environments': ['Prod/Z', 'Dev/A']}, id='create'),
    pytest.param(['Dev/A', 'Prod/Z'], ['Prod/Z', 'Dev/A'], {'content_view_environments': ['Prod/Z', 'Dev/A']}, id='reorder'),
    pytest.param(['Prod/Z', 'Dev/A'], ['Prod/Z', 'Dev/A'], {}, id='unchanged'),
    pytest.param(['Prod/Z', 'Dev/A'], ['Prod/Z', 'Dev/A', 'Prod/Z'], {}, id='duplicate'),
])
def test_host_content_view_environment_priority(current, requested, expected):
    module = SimpleNamespace(foreman_params={'content_view_environments': requested})
    entity = None
    if current is not None:
        entity = {'content_facet_attributes': {'content_view_environments': [{'label': label} for label in current]}}

    HostMixin._handle_content_view_environments(module, entity)

    assert module.foreman_params == expected
