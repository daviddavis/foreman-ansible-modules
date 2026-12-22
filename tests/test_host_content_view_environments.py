from types import SimpleNamespace
from unittest.mock import Mock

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


@pytest.fixture
def legacy_host():
    module = Mock(entity_name='host')
    module.foremanapi.validate_payload.return_value = ({}, {'content_view_id'})
    module.foreman_params = {'content_view': {'id': 1}, 'lifecycle_environment': {'id': 2}, 'organization': {'id': 3}}
    module.foreman_spec = {'content_view': {}, 'lifecycle_environment': {}}
    module.lookup_entity.side_effect = module.foreman_params.get
    module.find_content_view_environment.return_value = {'id': 4}
    return module


def test_legacy_host_assignment_on_servers_accepting_separate_ids(legacy_host):
    legacy_host.foremanapi.validate_payload.return_value = ({'content_view_id': 1}, set())
    HostMixin._convert_cv_lce_to_cve(legacy_host, None)

    legacy_host.warn.assert_not_called()
    legacy_host.find_content_view_environment.assert_not_called()
    assert 'content_view_environment_ids' not in legacy_host.foreman_params


def test_legacy_host_assignment_converts_to_environment_id(legacy_host):
    HostMixin._convert_cv_lce_to_cve(legacy_host, None)

    legacy_host.find_content_view_environment.assert_called_once_with(1, 2, 3)
    assert legacy_host.foreman_params['content_view_environment_ids'] == [4]
    assert not legacy_host.foreman_spec['content_view']['ensure']
    assert not legacy_host.foreman_spec['lifecycle_environment']['ensure']
    legacy_host.warn.assert_called_once()


def test_legacy_host_assignment_preserves_multiple_environments(legacy_host):
    def fail_json(msg):
        raise ValueError(msg)

    entity = {'content_facet_attributes': {'content_view_environments': [{'id': 4}, {'id': 5}]}}
    legacy_host.fail_json.side_effect = fail_json
    with pytest.raises(ValueError, match='cannot safely update'):
        HostMixin._convert_cv_lce_to_cve(legacy_host, entity)

    legacy_host.find_content_view_environment.assert_not_called()
    assert 'content_view_environment_ids' not in legacy_host.foreman_params
