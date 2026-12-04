from app.support.types import CheckResult, checked
from abc import ABC, abstractmethod
from app.support.types import CheckResult, checked, identifier, choice, boolean, date_only, Repository
from app.support.types import name as valid_name, country as valid_country
from app.support.errors import DomainError

class CustomerEligibilityRule(ABC):
    @abstractmethod
    def check(self, entity, context):
        raise NotImplementedError

class AllowedCategoryRule(CustomerEligibilityRule):
    def __init__(self, values):
        self._values = frozenset(values)
        for value in self._values:
            choice(value, ('STANDARD', 'PREMIUM', 'BUSINESS'), "INVALID_CONFIG")

    def check(self, entity, context):
        if entity.category not in self._values:
            return CheckResult(False, 'CUSTOMER_CATEGORY_DENIED')
        return CheckResult(True)

class AllowedOperationRule(CustomerEligibilityRule):
    def __init__(self, values):
        self._values = frozenset(values)
        for value in self._values:
            choice(value, ('PURCHASE', 'CASH_WITHDRAWAL'), "INVALID_CONFIG")

    def check(self, entity, context):
        if context.operation_type not in self._values:
            return CheckResult(False, 'OPERATION_DENIED')
        return CheckResult(True)

class OnlineConsentRule(CustomerEligibilityRule):

    def check(self, entity, context):
        if context.channel == "ONLINE" and not entity.online_consent:
            return CheckResult(False, "ONLINE_CONSENT_REQUIRED")
        return CheckResult(True)


class EligibilityRuleGroup(CustomerEligibilityRule):
    """Последовательность правил: первый отказ, без изменения входных объектов."""

    def __init__(self, rules):
        try:
            self._rules = tuple(rules)
        except TypeError as error:
            raise DomainError("INVALID_CONFIG") from error
        if any(not isinstance(rule, CustomerEligibilityRule) for rule in self._rules):
            raise DomainError("INVALID_CONFIG")

    def check(self, entity, context):
        for rule in self._rules:
            result = checked(rule.check(entity, context))
            if not result.allowed:
                return result
        return CheckResult(True)


class ChannelEligibilityRule(CustomerEligibilityRule):
    def __init__(self, allowed_channels):
        if isinstance(allowed_channels, (str, bytes)):
            raise DomainError("INVALID_CONFIG")
        try:
            self._channels = frozenset(
                choice(channel, ("POS", "ONLINE"), "INVALID_CONFIG")
                for channel in allowed_channels
            )
        except TypeError as error:
            raise DomainError("INVALID_CONFIG") from error

    def check(self, entity, context):
        if context.channel not in self._channels:
            return CheckResult(False, "CUSTOMER_CHANNEL_DENIED")
        return CheckResult(True)
