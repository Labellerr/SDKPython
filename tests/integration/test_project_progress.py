"""
Integration tests for project progress against the real API (read-only).

These parse whatever the API really sends, so a field the SDK expects but the API
doesn't send fails here even when the unit-test fixtures have it.

Requires API_KEY, API_SECRET and CLIENT_ID (and LABELLERR_BASE_URL for a non-default
environment) in the environment or .env; skipped otherwise.
"""

import pytest

from labellerr.core.exceptions import NotFoundError
from labellerr.core.projects import LabellerrProject, list_projects_with_progress
from labellerr.core.schemas import ProjectProgress

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def projects_with_progress(integration_client):
    """Every project with its stored progress, fetched once for this module."""
    return list_projects_with_progress(integration_client)


def _check(progress):
    assert isinstance(progress, ProjectProgress)
    assert 0 <= progress.finished <= progress.file_count
    assert 0 <= progress.percent_complete <= 100
    assert progress.is_complete == (
        progress.file_count > 0 and progress.finished == progress.file_count
    )


def test_list_projects_with_progress_parses_every_row(projects_with_progress):
    assert projects_with_progress, "the account has no projects to check"
    counted = [p for _project, p in projects_with_progress if p is not None]
    assert counted, "no project has stored progress yet"
    for progress in counted:
        _check(progress)


def test_progress_parses_a_live_count(projects_with_progress):
    project, stored = next(
        (pair for pair in projects_with_progress if pair.progress is not None),
        (None, None),
    )
    if project is None:
        pytest.skip("no project has stored progress yet")

    live = project.progress()

    _check(live)
    assert live.computed_at >= stored.computed_at


def test_progress_raises_not_found_for_an_unknown_project(integration_client):
    # Built from project_data, so no GET is made for the made-up ID.
    project = LabellerrProject(
        integration_client,
        "sdk_integration_test_no_such_project",
        project_data={"data_type": "image", "status_code": 300},
    )
    with pytest.raises(NotFoundError):
        project.progress()
