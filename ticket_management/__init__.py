"""ticket_management — ITSM ticket classifier and SLA tracker."""
from .ticket_classifier import Ticket, TicketQueue, classify_ticket, SLA_HOURS, CATEGORIES

__all__ = ["Ticket", "TicketQueue", "classify_ticket", "SLA_HOURS", "CATEGORIES"]
