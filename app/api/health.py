import time
import typing as t
from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel
from PyViCare.PyViCare import PyViCare
from starlette import status

from app import dependencies
from app.request_tracking import LastFailureMessage, LastSuccessMessage, RequestTracker

# TODO maybe use basic auth? configured?
start_time = time.time()

ROUTE_PREFIX_HEALTH = "/health"


# Failure expiration time: 30 minutes in seconds
FAILURE_EXPIRATION_SECONDS = 30 * 60


router = APIRouter(prefix=ROUTE_PREFIX_HEALTH)


AuthTokenStatus = t.Literal["invalid", "expired", "valid"]


class ChecksModel(BaseModel):
    auth_token: AuthTokenStatus
    no_of_installations: int
    session_available: bool
    trust_env: bool


class LastSuccessModel(BaseModel):
    endpoint: str
    status_code: int
    timestamp: str


class LastFailureModel(LastSuccessModel):
    message: str | None


class RequestsModel(BaseModel):
    request_stats: dict[str, t.Any]
    last_success_message: LastSuccessModel | None
    last_failure_message: LastFailureModel | None


class HealthModel(BaseModel):
    status: t.Literal["UP"]
    """
    Numeric status code (1-10):
    - 1: Online
    - 2-8: Error types
    - 9-10: Reserved
    """
    status_code: int
    status_message: str
    """
    Format is %d.%h.%m.%s.%m
    """
    uptime: str
    checks: ChecksModel
    requests: RequestsModel


@router.get("")
def health(
    response: Response,
    vicare: Annotated[PyViCare, Depends(dependencies.get_vicare)],
    request_tracker: Annotated[RequestTracker, Depends(dependencies.get_request_tracker)],
) -> HealthModel:
    response.headers["Cache-Control"] = "no-cache"

    auth_token_status: AuthTokenStatus = (
        "invalid"
        if vicare.oauth_manager.oauth_session.token is None
        else "expired" if vicare.oauth_manager.oauth_session.token.is_expired() else "valid"
    )

    uptime = str(timedelta(seconds=(time.time() - start_time)))

    last_success = request_tracker.get_last_success_message()
    last_success_model = (
        None
        if not last_success
        else LastSuccessModel(
            endpoint=last_success["endpoint"],
            status_code=last_success["status_code"],
            timestamp=datetime.fromtimestamp(last_success["timestamp"]).isoformat(),
        )
    )

    last_failure = request_tracker.get_last_failure_message()
    last_failure_model = (
        None
        if not last_failure
        else LastFailureModel(
            endpoint=last_failure["endpoint"],
            message=last_failure["message"],
            status_code=last_failure["status_code"],
            timestamp=datetime.fromtimestamp(last_failure["timestamp"]).isoformat(),
        )
    )

    status_code, status_message = _get_error_status(auth_token_status, last_success, last_failure)

    return HealthModel(
        status="UP",
        status_code=status_code,
        status_message=status_message,
        uptime=uptime,
        checks=ChecksModel(
            auth_token=auth_token_status,
            no_of_installations=len(vicare.installations),
            session_available=vicare.oauth_manager.oauth_session.session is not None,
            trust_env=vicare.oauth_manager.oauth_session.trust_env,
        ),
        requests=RequestsModel(
            request_stats=request_tracker.get_statistics(),
            last_success_message=last_success_model,
            last_failure_message=last_failure_model,
        ),
    )


def _get_error_status(
    auth_token_status: str,
    last_success_message: LastSuccessMessage | None,
    last_failure_message: LastFailureMessage | None,
) -> tuple[int, str]:
    """
    Determine numeric status code (1-10) and human-readable message based on tracked history.
    Failures newer than `FAILURE_EXPIRATION_SECONDS` are ignored for status code calculation (give ViCare time to recover).
    Only persistent failures older than that affect the status code.
    """
    if auth_token_status == "invalid":
        return 2, "invalid authentication token"
    if not last_failure_message:
        return 1, "online"
    if not last_success_message:
        return 8, "uncategorized error"

    success_age = time.time() - last_success_message["timestamp"]
    failure_age = time.time() - last_failure_message["timestamp"]

    if success_age < failure_age or failure_age < FAILURE_EXPIRATION_SECONDS:
        return 1, "online"

    failure_status_code = last_failure_message["status_code"]
    if failure_status_code == status.HTTP_401_UNAUTHORIZED:
        return 3, "authentication error (401)"
    elif failure_status_code == status.HTTP_429_TOO_MANY_REQUESTS:
        return 4, "rate limit error (429)"
    elif failure_status_code == status.HTTP_424_FAILED_DEPENDENCY:
        return 5, "invalid configuration error (424)"
    elif failure_status_code == status.HTTP_405_METHOD_NOT_ALLOWED:
        return 6, "not supported/invalid data/command error (405)"
    elif failure_status_code == status.HTTP_500_INTERNAL_SERVER_ERROR:
        return 7, "internal server error (500)"
    elif failure_status_code == status.HTTP_503_SERVICE_UNAVAILABLE:
        return 9, "service unavailable error (503)"
    else:
        return 8, "uncategorized error"
