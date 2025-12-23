"""
Bank Link Nudge SMS Rule

Sends SMS nudge when user links bank within 24h of signup.
"""

from typing import Tuple, Optional
from datetime import timedelta

from src.app.event_rules.rules.base_rule import BaseRule
from src.app.models import Event, MessageChannel, MessageTemplateName, EventType


class BankLinkNudgeSmsRule(BaseRule):
    name = MessageTemplateName.BANK_LINK_NUDGE_SMS
    trigger_event = EventType.LINK_BANK_SUCCESS
    channel = MessageChannel.SMS
    
    async def check_conditions(self, event: Event) -> bool:
        signup_events = await self.storage.get_user_events(
            user_id=event.user_id,
            event_type=EventType.SIGNUP_COMPLETED
        )
        
        if not signup_events:
            return False
        
        last_signup = max(signup_events, key=lambda e: e.event_timestamp)
        
        time_since_signup = event.event_timestamp - last_signup.event_timestamp
        
        return time_since_signup <= timedelta(hours=24)
    
    async def is_suppressed(self, event: Event) -> tuple[bool, str]:
        sent_message = await self.storage.get_last_sent_message(
            user_id=event.user_id,
            template_name=self.name
        )
        
        if sent_message:
            return True, f"BANK_LINK_NUDGE_SMS already sent to user {event.user_id} at {sent_message.timestamp.isoformat()}"
        
        return False, "Rule: BankLinkNudgeSmsRule"
