import pytest
from decimal import Decimal
from datetime import date, datetime, timezone, timedelta
from app import api
from app.support.errors import DomainError
from app.support.types import Repository, CheckResult, Money, money


def error(code, operation):
    with pytest.raises(DomainError) as caught:
        operation()
    assert caught.value.code == code


def invoke(service, method, *args, **kwargs):
    return api.call(service, method, *args, **kwargs)

def test_consent_change_respects_closed():
    item = api.make('C1', "Alice", "STANDARD")
    item.set_online_consent(True)
    item.close()
    error("INVALID_STATE", lambda: item.set_online_consent(False))
    assert item.online_consent is True
