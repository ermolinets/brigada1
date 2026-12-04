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

from app.support.types import CustomerContext

def context():
    return CustomerContext()

def entity(key='C1'):
    return api.make(key, "Alice", "STANDARD")

def prepared(key='C1'):
    service = api.create()
    item = entity(key)
    invoke(service, "register", item)
    return service, item

def test_basic_lifecycle_and_isolation():
    service, item = prepared()
    other = entity("OTHER")
    invoke(service, "register", other)
    assert invoke(service, "check", 'C1', context()).allowed
    invoke(service, 'block', 'C1')
    assert invoke(service, "check", 'C1', context()).code == 'CUSTOMER_BLOCKED'
    assert api.view(other)["status"] == 'ACTIVE'
    invoke(service, 'activate', 'C1')
    assert invoke(service, "check", 'C1', context()).allowed
    assert invoke(service, "get", 'C1') is item

def test_repositories_are_independent():
    service, item = prepared()
    error("NOT_FOUND", lambda: invoke(api.create(), "get", 'C1'))

def test_checks_do_not_change_entity():
    service, item = prepared()
    before = api.view(item)
    invoke(service, "check", 'C1', context())
    invoke(service, "check", 'C1', context())
    assert api.view(item) == before

def test_closed_is_terminal():
    service, item = prepared()
    item.close()
    error("INVALID_STATE", item.activate)
    assert item.status == "CLOSED"
    assert invoke(service, "check", 'C1', context()).code == 'CUSTOMER_CLOSED'

def test_repeat_pause_does_not_change_status():
    service, item = prepared()
    item.block()
    error("INVALID_STATE", item.block)
    assert item.status == 'BLOCKED'

def test_status_is_read_only():
    service, item = prepared()
    with pytest.raises(AttributeError):
        item.status = "CLOSED"
def test_name_is_validated():
    error("INVALID_NAME", lambda: api.make("X", "   ", "STANDARD"))
    assert api.make("X", " Alice ", "STANDARD").name == "Alice"

from app.domain.eligibility import CustomerEligibilityRule, AllowedCategoryRule, AllowedOperationRule

def test_abc_is_abstract():
    with pytest.raises(TypeError):
        CustomerEligibilityRule()

def test_first_rule_negative_and_immutable_config():
    values = set()
    rule = AllowedCategoryRule(values)
    values.clear()
    assert rule.check(entity(), context()).code == 'CUSTOMER_CATEGORY_DENIED'

def test_second_rule_negative():
    assert AllowedOperationRule(set()).check(entity(), context()).code == 'OPERATION_DENIED'

def test_rules_used_by_service(monkeypatch):
    calls = []
    def check(self, item, ctx):
        calls.append(item)
        return CheckResult(False, "CONTROL")
    monkeypatch.setattr(AllowedCategoryRule, "check", check)
    service, item = prepared()
    assert invoke(service, "check", 'C1', context()).code == "CONTROL"
    assert calls == [item]

from app.services.customer_service import CustomerService

def test_injection_and_container_copy():
    calls = []
    class Control(CustomerEligibilityRule):
        def check(self, item, ctx):
            calls.append(item)
            return CheckResult(False, "CONTROL")
    repository = Repository('customer_id')
    item = entity()
    repository.add(item)

    rules = [Control()]
    service = CustomerService(repository, rules)
    rules.clear()
    assert service.check('C1', context()).code == "CONTROL"
    assert calls == [item]
    assert CustomerService(repository, []).check('C1', context()).allowed
    item.close()
    assert CustomerService(repository, []).check('C1', context()).code == 'CUSTOMER_CLOSED'

def test_dependency_failure_is_not_permission():
    class Broken(CustomerEligibilityRule):
        def check(self, item, ctx):
            raise DomainError("RULE_FAILED")
    repository = Repository('customer_id')
    item = entity()
    repository.add(item)

    before = api.view(item)
    service = CustomerService(repository, [Broken()])
    error("RULE_FAILED", lambda: service.check('C1', context()))
    assert api.view(item) == before

def test_wrong_rule_result_is_rejected():
    class Wrong(CustomerEligibilityRule):
        def check(self, item, ctx):
            return None
    repository = Repository('customer_id')
    item = entity()
    repository.add(item)

    error("INVALID_RESULT", lambda: CustomerService(repository, [Wrong()]).check('C1', context()))

from app.domain.eligibility import OnlineConsentRule

def test_extension_denies_only_its_condition():
    item = entity()
    rule = OnlineConsentRule()
    assert rule.check(item, CustomerContext(channel="ONLINE")).code == 'ONLINE_CONSENT_REQUIRED'
    assert rule.check(entity(), context()).allowed

def test_extension_is_registered():
    item = entity()
    service = api.create()
    invoke(service, "register", item)

    key = api.view(item)['customer_id']
    assert invoke(service, "check", key, CustomerContext(channel="ONLINE")).code == 'ONLINE_CONSENT_REQUIRED'
