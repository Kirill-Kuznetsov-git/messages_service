"""
Insufficient Funds Email Rule

Sends email when payment fails due to insufficient funds.
Limited to once per calendar day per user.
"""

from typing import Tuple, Optional
from datetime import datetime, timezone

from src.app.event_rules.rules.base_rule import BaseRule
from src.app.models import Event, MessageChannel, MessageTemplateName, EventType
from src.app.models import MessageTemplateName, EventType


class InsufficientFundsEmailRule(BaseRule):
    name = MessageTemplateName.INSUFFICIENT_FUNDS_EMAIL
    trigger_event = EventType.PAYMENT_FAILED
    channel = MessageChannel.EMAIL
    
    async def check_conditions(self, event: Event) -> bool:
        return event.properties.get("failure_reason") == "INSUFFICIENT_FUNDS"
    
    async def is_suppressed(self, event: Event) -> Tuple[bool, str]:
        sent_messages = await self.storage.get_sent_messages(
            user_id=event.user_id,
            template_name=self.name
        )
        if not sent_messages:
            return False, "Rule: InsufficientFundsEmailRule"

        now = event.event_timestamp
        today_start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
        
        for msg in sent_messages:
            if msg.timestamp >= today_start:
                # Already sent today
                reason = (
                    f"INSUFFICIENT_FUNDS_EMAIL already sent today "
                    f"at {msg.timestamp.isoformat()}"
                )
                return True, reason
        
        # Sent but not today - allow
        return False, "Rule: InsufficientFundsEmailRule"
