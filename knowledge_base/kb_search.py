"""
kb_search.py
Knowledge Base Article Search Simulation for Allwyn UK Service Desk.

Provides a searchable index of IT troubleshooting articles covering
common issues in a lottery/gaming operator environment.
Supports keyword search, category filtering, and article retrieval.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class KBArticle:
    """A knowledge base article."""
    article_id: str
    title: str
    category: str
    keywords: list[str]
    symptoms: str
    resolution_steps: list[str]
    escalation_note: str = ""
    views: int = 0

    def matches(self, query: str) -> bool:
        """Return True if query matches title, keywords, or symptoms."""
        q = query.lower()
        if q in self.title.lower():
            return True
        if any(q in kw.lower() for kw in self.keywords):
            return True
        if q in self.symptoms.lower():
            return True
        return False

    def summary(self) -> str:
        return (
            f"[{self.article_id}] {self.title}\n"
            f"  Category: {self.category}\n"
            f"  Keywords: {', '.join(self.keywords)}\n"
            f"  Symptoms: {self.symptoms[:120]}..."
        )

    def full_text(self) -> str:
        steps = "\n".join(f"    {i+1}. {s}" for i, s in enumerate(self.resolution_steps))
        lines = [
            f"{'='*60}",
            f"KB Article: {self.article_id}",
            f"Title:      {self.title}",
            f"Category:   {self.category}",
            f"Keywords:   {', '.join(self.keywords)}",
            f"{'='*60}",
            f"SYMPTOMS",
            f"  {self.symptoms}",
            f"",
            f"RESOLUTION STEPS",
            steps,
        ]
        if self.escalation_note:
            lines += ["", f"ESCALATION NOTE", f"  {self.escalation_note}"]
        lines.append(f"{'='*60}")
        return "\n".join(lines)


# ─── Built-in knowledge base articles ─────────────────────────────────────────

ARTICLES: list[KBArticle] = [

    KBArticle(
        article_id="KB-001",
        title="Microsoft 365 Outlook Not Loading or Sending Emails",
        category="M365",
        keywords=["outlook", "email", "microsoft 365", "not loading", "stuck", "send receive"],
        symptoms=(
            "User cannot open Outlook, emails stuck in outbox, repeated password prompts, "
            "or 'Disconnected' status shown in status bar."
        ),
        resolution_steps=[
            "Check Microsoft 365 service health at admin.microsoft.com for active incidents.",
            "Restart the Outlook application and verify network connectivity.",
            "Clear the Outlook cache: File > Account Settings > Data Files > Open File Location, delete .ost file.",
            "Re-add the user's Microsoft 365 account: File > Account Settings > Remove and re-add.",
            "If issue persists, use Outlook Web App (outlook.office.com) as a workaround.",
            "Check that the user's M365 licence is active in Entra ID admin portal.",
        ],
        escalation_note="Escalate to 2nd line if issue affects multiple users or persists after re-adding account.",
    ),

    KBArticle(
        article_id="KB-002",
        title="VPN Connection Failure — Cannot Connect to Office Network",
        category="Networking",
        keywords=["vpn", "remote access", "connection failed", "tunnel", "cisco anyconnect", "dns"],
        symptoms=(
            "User working remotely cannot establish VPN. Error messages: 'Authentication failed', "
            "'Unable to contact the VPN server', or connection drops immediately."
        ),
        resolution_steps=[
            "Verify internet connectivity on the user's device without VPN.",
            "Check VPN client version — update if outdated.",
            "Have user re-enter VPN credentials; confirm username format (domain\\username).",
            "Clear VPN client cache and re-import the VPN profile.",
            "Check DNS settings: ensure DNS is set to automatic (DHCP), not a static entry.",
            "Temporarily disable firewall/antivirus on local device and retry.",
            "Confirm VPN gateway is reachable: ping vpn.allwyn.internal (from office network).",
        ],
        escalation_note="If VPN gateway is unreachable, escalate to Network Team with full error log.",
    ),

    KBArticle(
        article_id="KB-003",
        title="Active Directory Account Locked — Password Reset Procedure",
        category="Active Directory",
        keywords=["active directory", "account locked", "password reset", "cannot login", "entra id", "ad"],
        symptoms=(
            "User receives 'Account locked out' or 'Incorrect password' on Windows login. "
            "Multiple failed login attempts recorded in AD."
        ),
        resolution_steps=[
            "Verify identity: confirm name, employee ID, and manager name before resetting.",
            "Log in to Active Directory Users and Computers (ADUC) as service desk admin.",
            "Search for user account, right-click > Unlock Account if locked.",
            "Reset password: right-click user > Reset Password. Set a temporary password.",
            "Ensure 'User must change password at next logon' is checked.",
            "Inform user of temporary password via phone (never email passwords).",
            "For Entra ID (Azure AD) accounts, perform reset via Entra admin portal (entra.microsoft.com).",
            "Check for account sync issues between on-prem AD and Entra ID (Azure AD Connect).",
        ],
        escalation_note="If account cannot be unlocked or sync issue suspected, escalate to Identity Team.",
    ),

    KBArticle(
        article_id="KB-004",
        title="New Starter IT Setup — Onboarding Checklist",
        category="Onboarding",
        keywords=["new starter", "onboarding", "device setup", "account creation", "first day"],
        symptoms=(
            "New employee starting — requires device provisioning, Active Directory account, "
            "Microsoft 365 licence, Teams/SharePoint/OneDrive access, and IT orientation."
        ),
        resolution_steps=[
            "Receive onboarding request via HR system at least 5 working days before start date.",
            "Create Active Directory user account with correct OU placement and group memberships.",
            "Sync account to Entra ID (Azure Active Directory) via Azure AD Connect.",
            "Assign Microsoft 365 licence and configure Outlook, Teams, SharePoint, OneDrive.",
            "Image device with standard Allwyn UK build via Intune Autopilot.",
            "Enrol device in Intune MDM and apply compliance policies.",
            "Set up device-based conditional access and MFA for the new user.",
            "Prepare welcome pack and conduct IT orientation walkthrough on Day 1.",
            "Confirm all access is working and log ticket as resolved.",
        ],
        escalation_note="Requests received less than 2 working days before start date require manager approval.",
    ),

    KBArticle(
        article_id="KB-005",
        title="Leaver Process — IT Offboarding Procedure",
        category="Offboarding",
        keywords=["leaver", "offboarding", "account disable", "access removal", "exit"],
        symptoms=(
            "Employee leaving the organisation — accounts, licences, and device must be "
            "deprovisioned following Allwyn UK's data protection and security policies."
        ),
        resolution_steps=[
            "Receive leaver notification from HR with confirmed last working day.",
            "On last day at close of business: disable Active Directory and Entra ID account.",
            "Revoke all Microsoft 365 sessions and remove licences within 24 hours.",
            "Retrieve device and confirm full wipe via Intune MDM remote wipe.",
            "Transfer Outlook mailbox delegate access to line manager for 30 days.",
            "Remove user from all security groups and distribution lists.",
            "Archive mailbox per Allwyn UK data retention policy.",
            "Confirm completion and log all actions in the ITSM ticket with timestamps.",
        ],
        escalation_note=(
            "For users in sensitive or regulated roles, notify IT Security and Legal before "
            "disabling accounts. Do not proceed without authorisation for privileged accounts."
        ),
    ),

    KBArticle(
        article_id="KB-006",
        title="AV / Projector Not Working in Meeting Room",
        category="AV",
        keywords=["av", "projector", "meeting room", "screen", "hdmi", "display", "conference call"],
        symptoms=(
            "Projector or display screen not showing image. Microsoft Teams Rooms device "
            "unresponsive. HDMI connection not detected."
        ),
        resolution_steps=[
            "Check all cable connections: HDMI, DisplayPort, and power cables.",
            "Restart the meeting room display device and the source laptop.",
            "Try a different HDMI cable or port on the display.",
            "For Teams Rooms device: restart from the touchscreen console (More > Restart).",
            "Check that the display is set to correct input source (HDMI 1/2, DisplayPort).",
            "For wireless presentation (Mersive Solstice/Barco): reconnect the dongle.",
            "Test with a known-working laptop to isolate whether the issue is device or room AV.",
            "Log AV issue in the asset management system with room number and fault description.",
        ],
        escalation_note="For persistent or recurring AV faults, escalate to AV/Facilities Team for hardware inspection.",
    ),

    KBArticle(
        article_id="KB-007",
        title="Windows 10/11 Device Running Slow — Performance Troubleshooting",
        category="Endpoint",
        keywords=["slow", "performance", "windows 10", "windows 11", "freezing", "hanging", "cpu", "ram"],
        symptoms=(
            "User's laptop or desktop is slow to boot, applications freeze, "
            "or high CPU/memory usage reported."
        ),
        resolution_steps=[
            "Open Task Manager (Ctrl+Shift+Esc) — identify high CPU/memory processes.",
            "End non-essential processes and check for malware (run Windows Defender scan).",
            "Check disk space: Windows 10/11 requires at least 10% free space.",
            "Run Disk Cleanup and clear temporary files.",
            "Disable startup programs: Task Manager > Startup tab.",
            "Check for Windows Update and driver updates — apply pending updates.",
            "If performance does not improve, escalate to 2nd line for hardware assessment.",
            "Consider device refresh/reimage if device is >4 years old.",
        ],
        escalation_note="Escalate to 2nd line if issue is hardware-related (failing SSD/RAM) or requires reimaging.",
    ),

    KBArticle(
        article_id="KB-008",
        title="Intune MDM Device Compliance — Enrolment and Policy Issues",
        category="MDM",
        keywords=["intune", "mdm", "device compliance", "enrolment", "policy", "azure ad joined"],
        symptoms=(
            "User's device shows as non-compliant in Intune. Device cannot access "
            "company resources. Conditional access blocking sign-in."
        ),
        resolution_steps=[
            "Check device enrolment status in Intune admin centre (intune.microsoft.com).",
            "Verify device is Azure AD Joined (not just registered): Settings > Accounts > Access work or school.",
            "Sync device policies: Settings > Accounts > Access work or school > Info > Sync.",
            "Check compliance policy assignments — ensure device falls within the correct group.",
            "Review compliance policy failures: Intune portal > Devices > [Device] > Device compliance.",
            "For BitLocker compliance failures: enable BitLocker from Settings > Update & Security > Device Encryption.",
            "Re-enrol device if enrolment is broken: unenrol from Settings, then re-enrol via Company Portal app.",
        ],
        escalation_note="Escalate to Identity/MDM Team if device cannot be remediated via standard steps.",
    ),
]


class KnowledgeBase:
    """Searchable knowledge base for Allwyn UK IT service desk."""

    def __init__(self, articles: Optional[list[KBArticle]] = None):
        self._articles: dict[str, KBArticle] = {}
        for art in (articles or ARTICLES):
            self._articles[art.article_id] = art

    def search(self, query: str) -> list[KBArticle]:
        """Return all articles matching the query string."""
        query = query.strip()
        if not query:
            return list(self._articles.values())
        return [a for a in self._articles.values() if a.matches(query)]

    def get(self, article_id: str) -> Optional[KBArticle]:
        art = self._articles.get(article_id)
        if art:
            art.views += 1
        return art

    def by_category(self, category: str) -> list[KBArticle]:
        cat_lower = category.lower()
        return [a for a in self._articles.values() if cat_lower in a.category.lower()]

    def top_articles(self, n: int = 5) -> list[KBArticle]:
        return sorted(self._articles.values(), key=lambda a: a.views, reverse=True)[:n]

    def article_count(self) -> int:
        return len(self._articles)


# ─── Demo ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    kb = KnowledgeBase()
    print(f"Knowledge Base loaded: {kb.article_count()} articles\n")

    queries = ["outlook", "vpn dns", "password reset", "new starter", "intune compliance", "projector"]
    for q in queries:
        results = kb.search(q)
        print(f"Search: '{q}' -> {len(results)} result(s)")
        for r in results:
            print(f"  {r.article_id}: {r.title}")
        print()

    print("Full article: KB-001")
    art = kb.get("KB-001")
    if art:
        print(art.full_text())
