from abc import ABC, abstractmethod
from datetime import datetime, timezone

from src.app.models import Event, MessageChannel, MessageType, EventType, CreateMessage
from src.app.db.storage import Storage

class BaseRule(ABC):
    """
    Abstract base class for messaging rules.
    """
    
    def __init__(self, storage):
        """
        Args:
            storage: Storage instance for database access
        """
        self.storage: Storage = storage
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Template name (MessageTemplateName)"""
        pass
    
    @property
    @abstractmethod
    def channel(self) -> MessageChannel:
        """Channel (MessageChannel)"""
        pass
    
    @property
    @abstractmethod
    def trigger_event(self) -> EventType:
        """Event type that triggers this rule (e.g., 'signup_completed')"""
        pass
    
    @abstractmethod
    async def check_conditions(self, event: Event) -> bool:
        """
        Check if rule-specific conditions are met.
        
        Args:
            event: Incoming event
            
        Returns:
            True if conditions are satisfied
        """
        pass
    
    @abstractmethod
    async def is_suppressed(self, event: Event) -> tuple[bool, str]:
        """
        Check if message should be suppressed (not sent).
        
        Args:
            event: Incoming event
            
        Returns:
            (is_suppressed, reason) - True if should suppress, with reason
        """
        pass
    
    async def should_trigger(self, event: Event) -> bool:
        if event.event_type != self.trigger_event:
            return False
        
        if not await self.check_conditions(event):
            return False
        
        return True
    
    async def should_suppress(self, event: Event) -> tuple[bool, str]:
        return await self.is_suppressed(event)
    
    def create_message(self, event: Event, is_suppressed: bool, reason: str) -> CreateMessage:
        return CreateMessage(
            user_id=event.user_id,
            event_id=event.event_id,
            timestamp=datetime.now(timezone.utc),
            message_type=MessageType.SUPPRESS if is_suppressed else MessageType.SEND,
            template_name=self.name,
            channel=self.channel,
            reason=reason
        )
