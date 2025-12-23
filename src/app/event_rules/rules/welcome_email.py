import json

from src.app.event_rules.rules.base_rule import BaseRule
from src.app.models import Event, MessageChannel, MessageTemplateName, EventType
import logging

logger = logging.getLogger(__name__)

class WelcomeEmailRule(BaseRule):
    name = MessageTemplateName.WELCOME_EMAIL
    trigger_event = EventType.SIGNUP_COMPLETED
    channel = MessageChannel.EMAIL
    

    async def check_conditions(self, event: Event) -> bool:
        marketing_opt_in = event.user_traits.get("marketing_opt_in", False)
        return marketing_opt_in
    
    async def is_suppressed(self, event: Event) -> tuple[bool, str]:
        sent_message = await self.storage.get_last_sent_message(
            user_id=event.user_id,
            template_name=self.name
        )
        
        if sent_message:
            return True, f"WELCOME_EMAIL already sent to user {event.user_id} at {sent_message.timestamp.isoformat()}"
        
        return False, "Rule: WelcomeEmailRule"
