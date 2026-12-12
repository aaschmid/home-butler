from collections.abc import Sequence
from typing import NamedTuple
from unittest.mock import AsyncMock, MagicMock

import pytest
from _pytest.fixtures import SubRequest
from fastapi import FastAPI
from PyViCare.PyViCare import PyViCare

from app.appletv import AppleTvClient
from app.dependencies import (
    get_appletv,
    get_request_tracker,
    get_settings,
    get_vicare,
)
from app.request_tracking import RequestTracker
from app.settings import Settings


def check_args(args) -> tuple[FastAPI, dict]:
    assert type(args) is FastAPI or (
        len(args) > 0 and type(args[0]) is FastAPI
    ), "First or only argument of `dependency_mocker` must be `app: FastAPI`"

    setting_values = {}
    if type(args) is FastAPI:
        app = args

    else:
        app = args[0]
        if len(args) > 1:
            assert isinstance(args[1], dict)
            setting_values = args[1]

    return app, setting_values


class DependencyMocker(NamedTuple):
    appletv: AppleTvClient
    settings: Settings
    vicare: MagicMock


@pytest.fixture
def dependency_mocker(request: SubRequest) -> DependencyMocker:
    app, setting_values = check_args(request.param)

    settings_dict = {
        "email": "test@example.com",
        "password": "password",
        "client_id": "test_client",
        "appletv_host": "192.168.1.100",
        "appletv_companion_identifier": "id42",
        "appletv_companion_credentials": "test-credentials",
        **setting_values,
    }
    # `_env_file=None` keeps the test hermetic: no real .env is read, values come only from the dict.
    settings = Settings(_env_file=None, **settings_dict)
    app.dependency_overrides[get_settings] = lambda: settings

    vicare: PyViCare = MagicMock()
    app.dependency_overrides[get_vicare] = lambda: vicare

    appletv: AppleTvClient = MagicMock()
    appletv.system_status = AsyncMock()
    appletv.connection_info = MagicMock(return_value={"host": "192.168.1.100", "port": 49153, "status": "connected"})
    app.dependency_overrides[get_appletv] = lambda: appletv

    return DependencyMocker(appletv, settings, vicare)


@pytest.fixture
def request_tracker() -> RequestTracker:
    """Fixture that provides a reset request tracker for testing."""
    tracker = get_request_tracker()
    tracker.reset()
    return tracker


def record_requests(
    tracker: RequestTracker,
    requests: Sequence[tuple[str, int] | tuple[str, int, str]],
) -> None:
    """Helper function to record multiple requests in a readable way.

    Args:
        tracker: The RequestTracker instance to record to
        requests: List of request tuples. Each tuple can be:
            - (endpoint, status_code) for successful requests
            - (endpoint, status_code, message) for failed requests with messages

    Example:
        record_requests(tracker, [
            ("/endpoint1", 200),
            ("/endpoint1", 201),
            ("/endpoint2", 404, "Not found"),
            ("/endpoint2", 500, "Server error"),
        ])
    """
    for request_tuple in requests:
        if len(request_tuple) == 2:
            endpoint, status_code = request_tuple
            tracker.record_request(endpoint, status_code, "n/a")
        else:
            endpoint, status_code, message = request_tuple
            tracker.record_request(endpoint, status_code, message)
