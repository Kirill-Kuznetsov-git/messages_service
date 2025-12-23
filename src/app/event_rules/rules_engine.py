# src/app/event_rules/rules_engine.py

"""
RulesEngine - создаёт и применяет правила к событиям.

Объединяет функции Factory и Engine для простоты.
"""

import yaml
from typing import List, Type, Dict
import logging

from src.app.models import Event, CreateMessage
from src.app.event_rules.rules.base_rule import BaseRule
from src.app.event_rules.rules.welcome_email import WelcomeEmailRule
from src.app.event_rules.rules.bank_link_nudge import BankLinkNudgeSmsRule
from src.app.event_rules.rules.insufficient_funds import InsufficientFundsEmailRule
from src.app.event_rules.rules.high_risk_alert import HighRiskAlertRule

logger = logging.getLogger(__name__)

class RulesEngine:
    RULE_CLASSES: Dict[str, Type[BaseRule]] = {
        "WELCOME_EMAIL": WelcomeEmailRule,
        "BANK_LINK_NUDGE_SMS": BankLinkNudgeSmsRule,
        "INSUFFICIENT_FUNDS_EMAIL": InsufficientFundsEmailRule,
        "HIGH_RISK_ALERT": HighRiskAlertRule,
    }

    def __init__(self, config_path: str, storage):
        self.storage = storage
        
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        self.rules: List[BaseRule] = []
        for rule_name in config.get('rules', []):
            rule_class = self.RULE_CLASSES.get(rule_name)
            
            if not rule_class:
                raise ValueError(f"Unknown rule: {rule_name}")
            
            self.rules.append(rule_class(storage))
        
        logger.info(f"RulesEngine initialized with {len(self.rules)} rules")
    
    async def evaluate(self, event: Event) -> List[CreateMessage]:
        messages = []
        for rule in self.rules:
            try:
                if await rule.should_trigger(event):
                    is_suppressed, reason = await rule.should_suppress(event)
                    message = rule.create_message(event, is_suppressed, reason)
                    messages.append(message)
            except Exception as e:
                logger.error(f"Error in rule {rule.name}: {e}", exc_info=True)
        return messages
