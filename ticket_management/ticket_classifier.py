"""
ticket_classifier.py
ITSM Ticket Classifier and SLA Tracker for a lottery/gaming operator (Allwyn UK model).

Classifies incoming service desk tickets by category and priority,
calculates SLA targets, and tracks resolution status.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional


# ─── SLA definitions (hours by priority) ─────────────────────────────────────
SLA_HOURS: dict[str, int] = {
    "P1": 1,    # Critical — lottery systems down, business-wide outage
    "P2": 4,    # High — significant service degradation for multiple users
    "P3": 8,    # Medium — single-user impact, workaround available
    "P4": 24,   # Low — minor issue, cosmetic or enhancement request
}

# ─── Ticket categories relevant to a National Lottery operator ───────────────
CATEGORIES = {
    "ITSM_PLATFORM": "ITSM Platform Issue",
    "M365": "Microsoft 365 / Outlook / Teams",
    "ACTIVE_DIRECTORY": "Active Directory / Entra ID",
    "ENDPOINT": "Endpoint / Device Issue",
    "NETWORKING": "Network / VPN / Connectivity",
    "ACCESS": "Access Provisioning / Permissions",
    "ONBOARDING": "Onboarding / New Starter",
    "OFFBOARDING": "Offboarding / Leaver",
    "AV": "AV / Conferencing Equipment",
    "PRINTING": "Printing / Peripherals",
    "GENERAL": "General IT Request",
}

# ─── Keyword-to-category mapping for auto-classification ─────────────────────
KEYWORD_MAP: dict[str, str] = {
    "outlook":          "M365",
    "teams":            "M365",
    "sharepoint":       "M365",
    "onedrive":         "M365",
    "email":            "M365",
    "microsoft":        "M365",
    "active directory": "ACTIVE_DIRECTORY",
    "entra":            "ACTIVE_DIRECTORY",
    "azure ad":         "ACTIVE_DIRECTORY",
    "password reset":   "ACTIVE_DIRECTORY",
    "account locked":   "ACTIVE_DIRECTORY",
    "laptop":           "ENDPOINT",
    "desktop":          "ENDPOINT",
    "device":           "ENDPOINT",
    "blue screen":      "ENDPOINT",
    "bsod":             "ENDPOINT",
    "slow":             "ENDPOINT",
    "vpn":              "NETWORKING",
    "wifi":             "NETWORKING",
    "internet":         "NETWORKING",
    "network":          "NETWORKING",
    "dns":              "NETWORKING",
    "dhcp":             "NETWORKING",
    "tcp":              "NETWORKING",
    "access":           "ACCESS",
    "permission":       "ACCESS",
    "provisioning":     "ACCESS",
    "new starter":      "ONBOARDING",
    "onboarding":       "ONBOARDING",
    "leaver":           "OFFBOARDING",
    "offboarding":      "OFFBOARDING",
    "projector":        "AV",
    "screen":           "AV",
    "av":               "AV",
    "conference":       "AV",
    "printer":          "PRINTING",
    "printing":         "PRINTING",
    "servicenow":       "ITSM_PLATFORM",
    "jira":             "ITSM_PLATFORM",
}


def classify_ticket(description: str) -> str:
    """Return the best-matching category key for a ticket description."""
    desc_lower = description.lower()
    for keyword, category in KEYWORD_MAP.items():
        if keyword in desc_lower:
            return category
    return "GENERAL"


@dataclass
class Ticket:
    ticket_id: str
    summary: str
    description: str
    priority: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    category: str = field(init=False)
    sla_deadline: datetime = field(init=False)
    resolved_at: Optional[datetime] = None
    status: str = "Open"
    assigned_to: str = "1st Line Team"
    escalated: bool = False

    def __post_init__(self):
        if self.priority not in SLA_HOURS:
            raise ValueError(f"Priority must be one of {list(SLA_HOURS.keys())}")
        self.category = classify_ticket(self.description)
        self.sla_deadline = self.created_at + timedelta(hours=SLA_HOURS[self.priority])

    @property
    def sla_remaining_hours(self) -> float:
        ref = self.resolved_at or datetime.utcnow()
        delta = (self.sla_deadline - ref).total_seconds() / 3600
        return round(delta, 2)

    @property
    def sla_breached(self) -> bool:
        ref = self.resolved_at or datetime.utcnow()
        return ref > self.sla_deadline

    @property
    def resolution_time_hours(self) -> Optional[float]:
        if self.resolved_at:
            return round((self.resolved_at - self.created_at).total_seconds() / 3600, 2)
        return None

    def resolve(self, resolved_at: Optional[datetime] = None) -> None:
        self.resolved_at = resolved_at or datetime.utcnow()
        self.status = "Resolved"

    def escalate(self, team: str = "2nd Line Team") -> None:
        self.escalated = True
        self.assigned_to = team
        self.status = "Escalated"

    def to_dict(self) -> dict:
        return {
            "ticket_id":       self.ticket_id,
            "summary":         self.summary,
            "priority":        self.priority,
            "category":        CATEGORIES.get(self.category, self.category),
            "status":          self.status,
            "assigned_to":     self.assigned_to,
            "escalated":       self.escalated,
            "created_at":      self.created_at.isoformat(),
            "sla_deadline":    self.sla_deadline.isoformat(),
            "resolved_at":     self.resolved_at.isoformat() if self.resolved_at else None,
            "sla_breached":    self.sla_breached,
            "sla_remaining_h": self.sla_remaining_hours,
            "resolution_h":    self.resolution_time_hours,
        }


class TicketQueue:
    """Manages a queue of ITSM tickets for a service desk team."""

    def __init__(self):
        self._tickets: dict[str, Ticket] = {}
        self._counter = 0

    def _next_id(self) -> str:
        self._counter += 1
        return f"ALLWYN-{self._counter:04d}"

    def create_ticket(
        self,
        summary: str,
        description: str,
        priority: str = "P3",
        ticket_id: Optional[str] = None,
        created_at: Optional[datetime] = None,
    ) -> Ticket:
        tid = ticket_id or self._next_id()
        kwargs: dict = {}
        if created_at:
            kwargs["created_at"] = created_at
        t = Ticket(tid, summary, description, priority, **kwargs)
        self._tickets[tid] = t
        return t

    def get(self, ticket_id: str) -> Optional[Ticket]:
        return self._tickets.get(ticket_id)

    def open_tickets(self) -> list[Ticket]:
        return [t for t in self._tickets.values() if t.status == "Open"]

    def breached_tickets(self) -> list[Ticket]:
        return [t for t in self._tickets.values() if t.sla_breached and t.status != "Resolved"]

    def sla_compliance_pct(self) -> float:
        resolved = [t for t in self._tickets.values() if t.status == "Resolved"]
        if not resolved:
            return 100.0
        compliant = sum(1 for t in resolved if not t.sla_breached)
        return round(compliant / len(resolved) * 100, 1)

    def summary_report(self) -> str:
        total = len(self._tickets)
        open_c = len(self.open_tickets())
        breached = len(self.breached_tickets())
        compliance = self.sla_compliance_pct()
        lines = [
            "=" * 50,
            "  ALLWYN UK — SERVICE DESK QUEUE SUMMARY",
            "=" * 50,
            f"  Total tickets:     {total}",
            f"  Open:              {open_c}",
            f"  SLA breaches:      {breached}",
            f"  SLA compliance:    {compliance}%",
            "=" * 50,
        ]
        return "\n".join(lines)

    def to_csv(self) -> str:
        buf = io.StringIO()
        if not self._tickets:
            return ""
        fieldnames = list(next(iter(self._tickets.values())).to_dict().keys())
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        for t in self._tickets.values():
            writer.writerow(t.to_dict())
        return buf.getvalue()


# ─── Demo ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    queue = TicketQueue()

    base_time = datetime(2026, 4, 6, 9, 0, 0)

    t1 = queue.create_ticket(
        "HUMANA Outlook not loading",
        "User cannot access Outlook. Microsoft 365 email not loading on Windows 10 laptop.",
        priority="P2",
        created_at=base_time,
    )
    t1.resolve(base_time + timedelta(hours=2))

    t2 = queue.create_ticket(
        "VPN connection failure",
        "User working from home — VPN fails to connect. DNS resolution not working.",
        priority="P2",
        created_at=base_time + timedelta(minutes=30),
    )
    t2.escalate("Network Team")

    t3 = queue.create_ticket(
        "New starter access request",
        "New starter onboarding required. Active Directory account creation, M365 licence, Teams setup.",
        priority="P3",
        created_at=base_time + timedelta(hours=1),
    )
    t3.resolve(base_time + timedelta(hours=6))

    t4 = queue.create_ticket(
        "Projector not working in meeting room",
        "AV equipment in Board Room not displaying. Conference call affected.",
        priority="P2",
        created_at=base_time + timedelta(hours=2),
    )

    t5 = queue.create_ticket(
        "Password reset request",
        "User locked out of Active Directory account. Password reset required.",
        priority="P3",
        created_at=base_time + timedelta(hours=3),
    )
    t5.resolve(base_time + timedelta(hours=3, minutes=20))

    print(queue.summary_report())
    print()
    for t in queue._tickets.values():
        d = t.to_dict()
        print(f"  [{d['priority']}] {d['ticket_id']} | {d['category'][:30]:30s} | "
              f"{d['status']:10s} | SLA breach: {d['sla_breached']}")
