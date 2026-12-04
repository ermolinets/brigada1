import pytest
from datetime import date, datetime, timezone
from decimal import Decimal
from app import api
from app.support.errors import DomainError


def code(expected, operation):
    with pytest.raises(DomainError) as caught:
        operation()
    assert caught.value.code == expected

from app.domain.customer import Customer
from app.support.types import CustomerContext

def test_progression_availability_does_not_cache_state():
    service = api.create()
    item = Customer("C", "Alice", "STANDARD")

    service.register(item)
    first = service.check("C", CustomerContext())
    assert first.allowed
    item.block()
    assert service.check("C", CustomerContext()).code == "CUSTOMER_BLOCKED"
    item.activate()
    assert service.check("C", CustomerContext()).allowed
    assert first.allowed and item.status == "ACTIVE"

from app.domain.eligibility import CustomerEligibilityRule
from app.support.types import Repository, CheckResult
from app.services.customer_service import CustomerService

def test_progression_dependency_called_once_and_retained():
    calls = []
    class Once(CustomerEligibilityRule):
        def check(self, item, ctx):
            calls.append(item)
            if len(calls) == 1: raise DomainError("TEMPORARY")
            return CheckResult(True)
    rules = [Once()]
    repo = Repository("customer_id")
    item = Customer("C", "Alice", "STANDARD")

    repo.add(item)
    service = CustomerService(repo, rules)
    rules.clear()
    code("TEMPORARY", lambda: service.check("C", CustomerContext()))
    assert len(calls) == 1 and item.status == "ACTIVE"
    assert service.check("C", CustomerContext()).allowed and calls == [item, item]

from app.domain.eligibility import EligibilityRuleGroup, CustomerEligibilityRule
from app.support.types import CheckResult

def test_progression_group_order_snapshot_and_identity():
    calls = []
    class Rule(CustomerEligibilityRule):
        def __init__(self, name, allowed=True): self.name, self.allowed = name, allowed
        def check(self, entity, context):
            calls.append(self.name)
            return CheckResult(True) if self.allowed else CheckResult(False, self.name)
    deny = Rule("DENIED", False)
    rules = [Rule("FIRST"), deny, Rule("NEVER")]
    group = EligibilityRuleGroup(rules)
    rules.clear()
    assert group.check(object(), object()).code == "DENIED"
    assert calls == ["FIRST", "DENIED"]
    calls.clear()
    deny.name = "SAME_INSTANCE"
    assert group.check(object(), object()).code == "SAME_INSTANCE"
    assert calls == ["FIRST", "SAME_INSTANCE"]
    assert EligibilityRuleGroup([]).check(object(), object()).allowed
    calls.clear()
    nested = EligibilityRuleGroup([EligibilityRuleGroup([Rule("A")]), Rule("B")])
    assert nested.check(object(), object()).allowed and calls == ["A", "B"]

def test_progression_group_bad_result_and_error():
    calls = []
    class Bad(CustomerEligibilityRule):
        def check(self, entity, context): calls.append("bad"); return None
    code("INVALID_RESULT", lambda: EligibilityRuleGroup([Bad()]).check(object(), object()))
    assert calls == ["bad"]
    class Broken(CustomerEligibilityRule):
        def check(self, entity, context): raise DomainError("RULE_FAILED")
    code("RULE_FAILED", lambda: EligibilityRuleGroup([Broken()]).check(object(), object()))
    code("INVALID_CONFIG", lambda: EligibilityRuleGroup([object()]))


def test_progression_default_assembly_uses_group(monkeypatch):
    calls = []
    def check(self, *args):
        calls.append(args)
        return CheckResult(False, "GROUP_USED")
    monkeypatch.setattr(EligibilityRuleGroup, "check", check)
    service = api.create()
    item = Customer("C", "Alice", "STANDARD")

    service.register(item)
    assert service.check("C", CustomerContext()).code == "GROUP_USED"
    assert len(calls) == 1

from app.domain.eligibility import ChannelEligibilityRule
from app.domain.customer import Customer
from app.support.types import CustomerContext

def test_progression_extra_lab06():
    customer = Customer("C", "Alice", "STANDARD")
    rule = ChannelEligibilityRule(("POS",))
    assert rule.check(customer, CustomerContext(channel="POS")).allowed
    assert rule.check(customer, CustomerContext(channel="ONLINE")).code == "CUSTOMER_CHANNEL_DENIED"
    assert ChannelEligibilityRule([]).check(customer, CustomerContext()).code == "CUSTOMER_CHANNEL_DENIED"
    code("INVALID_CONFIG", lambda: ChannelEligibilityRule(["UNKNOWN"]))
