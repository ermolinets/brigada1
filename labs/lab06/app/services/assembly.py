from app.domain.eligibility import (
    AllowedCategoryRule,
    AllowedOperationRule,
    EligibilityRuleGroup,
    OnlineConsentRule,
)
from app.services.customer_service import CustomerService
from app.support.types import Repository


def build_service(repository=None, rules=None):
    repository = repository if repository is not None else Repository("customer_id")
    if rules is None:
        rules = [EligibilityRuleGroup([
            AllowedCategoryRule({"STANDARD", "PREMIUM"}),
            AllowedOperationRule({"PURCHASE"}),
            OnlineConsentRule(),
        ])]
    return CustomerService(repository, rules)
