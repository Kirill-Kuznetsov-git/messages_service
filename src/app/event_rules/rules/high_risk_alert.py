from src.app.event_rules.rules.base_rule import BaseRule
from src.app.models import Event, MessageChannel
from src.app.models import MessageTemplateName, EventType


class HighRiskAlertRule(BaseRule):
    name = MessageTemplateName.HIGH_RISK_ALERT
    trigger_event = EventType.PAYMENT_FAILED
    channel = MessageChannel.INTERNAL_ALERT
    
    async def check_conditions(self, event: Event) -> bool:
        """
        Check: attempt_number >= 3 with exponential escalation.
        
        Escalation thresholds: 3, 9, 27, 81, 243... (3^n)
        - First alert: attempt >= 3
        - Second alert: attempt >= 9
        - Third alert: attempt >= 27
        - Fourth alert: attempt >= 81
        
        Returns:
            True if escalation threshold is reached
        """
        attempt_number = event.properties.get("attempt_number", 0)
        
        if attempt_number < 3:
            return False
        
        sent_alerts = await self.storage.get_sent_messages(
            user_id=event.user_id,
            template_name=self.name
        )
        alerts_count = len(sent_alerts)
        
        next_threshold = self._calculate_threshold(alerts_count)
        
        return attempt_number >= next_threshold
    
    def _calculate_threshold(self, alerts_sent: int) -> int:
        exponent = alerts_sent + 1
        return 3 ** exponent
    
    async def is_suppressed(self, event: Event) -> tuple[bool, str]:
        return False, "Rule: HighRiskAlertRule"
