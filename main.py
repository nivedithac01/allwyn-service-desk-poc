"""
main.py — Allwyn UK Service Desk Automation Toolkit

Demonstrates end-to-end service desk automation for a lottery/gaming operator:
  - ITSM ticket classification and SLA tracking (ticket_management)
  - Knowledge base article search and retrieval (knowledge_base)
  - Daily support metrics report

Usage:
    python main.py                  # Full demo
    python main.py --report         # SLA summary report only
    python main.py --search "vpn"   # Search KB for query
    python main.py --kb-article KB-003  # Show full KB article
"""

import argparse
from datetime import datetime, timedelta

from ticket_management import TicketQueue
from knowledge_base import KnowledgeBase


BANNER = """
╔══════════════════════════════════════════════════════╗
║      ALLWYN UK — SERVICE DESK AUTOMATION TOOLKIT     ║
║      National Lottery IT Support Operations          ║
╚══════════════════════════════════════════════════════╝
"""


def run_demo() -> None:
    print(BANNER)

    # ── Ticket Queue Demo ──────────────────────────────────────────────────────
    print("─" * 56)
    print("  TICKET MANAGEMENT — ITSM Classifier & SLA Tracker")
    print("─" * 56)

    queue = TicketQueue()
    base = datetime(2026, 4, 6, 8, 30, 0)

    scenarios = [
        ("Outlook not opening for finance team",
         "Microsoft 365 Outlook fails to load on Windows 10 machines in Finance. Error: cannot connect to server.",
         "P2", base),
        ("VPN failing for remote staff",
         "Multiple remote workers cannot connect to VPN. DNS resolution failure reported.",
         "P2", base + timedelta(minutes=15)),
        ("New starter Day 1 setup — Hannah Moore",
         "New starter onboarding required. Active Directory account, M365 licence, Intune device enrolment.",
         "P3", base + timedelta(minutes=30)),
        ("Meeting room projector down — Board Room",
         "AV equipment in Board Room not displaying. HDMI screen blank. Conference call affected.",
         "P2", base + timedelta(hours=1)),
        ("Account locked — John Smith",
         "User locked out of Active Directory account. Multiple failed login attempts. Password reset required.",
         "P3", base + timedelta(hours=1, minutes=30)),
        ("Laptop running extremely slow",
         "Device freezing on Windows 11, high CPU usage. Outlook and Teams both unresponsive.",
         "P3", base + timedelta(hours=2)),
        ("Intune device non-compliant for leaver",
         "Departing employee device showing non-compliant in Intune MDM. Remote wipe required after offboarding.",
         "P3", base + timedelta(hours=2, minutes=30)),
        ("SharePoint permissions issue",
         "User cannot access project SharePoint site. Permission denied error on OneDrive shared folder.",
         "P4", base + timedelta(hours=3)),
    ]

    for summary, desc, priority, created in scenarios:
        t = queue.create_ticket(summary, desc, priority=priority, created_at=created)

    # Resolve some tickets
    tickets = list(queue._tickets.values())
    tickets[0].resolve(base + timedelta(hours=2))   # Outlook — within P2 SLA
    tickets[2].resolve(base + timedelta(hours=5))   # New starter — within P3 SLA
    tickets[4].resolve(base + timedelta(minutes=45))  # Account locked — fast
    tickets[5].resolve(base + timedelta(hours=4))   # Slow laptop — within SLA
    tickets[1].escalate("Network Team")             # VPN — escalated
    tickets[3].escalate("AV/Facilities Team")       # AV — escalated

    print(queue.summary_report())
    print()
    print(f"  {'ID':<14} {'Priority':<8} {'Category':<32} {'Status':<12} {'SLA Breach'}")
    print(f"  {'-'*80}")
    for t in queue._tickets.values():
        d = t.to_dict()
        breach = "YES" if d["sla_breached"] else "ok"
        print(f"  {d['ticket_id']:<14} {d['priority']:<8} {d['category'][:30]:<32} {d['status']:<12} {breach}")

    # ── Knowledge Base Demo ───────────────────────────────────────────────────
    print()
    print("─" * 56)
    print("  KNOWLEDGE BASE — Article Search")
    print("─" * 56)

    kb = KnowledgeBase()
    print(f"\n  {kb.article_count()} articles loaded\n")

    search_queries = ["vpn", "password reset", "new starter", "outlook", "intune"]
    for q in search_queries:
        results = kb.search(q)
        print(f"  Search '{q}': {len(results)} article(s)")
        for r in results[:2]:
            print(f"    -> {r.article_id}: {r.title}")
    print()

    # Show one full article
    art = kb.get("KB-002")
    if art:
        print(art.full_text())

    # ── Daily Report ──────────────────────────────────────────────────────────
    print()
    print("─" * 56)
    print("  DAILY SUPPORT METRICS — Allwyn UK Service Desk")
    print("─" * 56)
    resolved = [t for t in queue._tickets.values() if t.status == "Resolved"]
    escalated = [t for t in queue._tickets.values() if t.escalated]
    avg_res = (
        sum(t.resolution_time_hours for t in resolved if t.resolution_time_hours) / len(resolved)
        if resolved else 0
    )
    print(f"\n  Date:                  {base.strftime('%Y-%m-%d')}")
    print(f"  Total tickets logged:  {len(queue._tickets)}")
    print(f"  Resolved:              {len(resolved)}")
    print(f"  Escalated:             {len(escalated)}")
    print(f"  SLA compliance:        {queue.sla_compliance_pct()}%")
    print(f"  Avg resolution time:   {avg_res:.1f} hours")
    print(f"  KB articles available: {kb.article_count()}")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="Allwyn UK Service Desk Automation Toolkit"
    )
    parser.add_argument("--report", action="store_true", help="Show SLA summary report only")
    parser.add_argument("--search", type=str, metavar="QUERY", help="Search knowledge base")
    parser.add_argument("--kb-article", type=str, metavar="ID", help="Show full KB article")
    args = parser.parse_args()

    if args.report:
        queue = TicketQueue()
        print(queue.summary_report())
        return

    if args.search:
        kb = KnowledgeBase()
        results = kb.search(args.search)
        print(f"\nSearch: '{args.search}' — {len(results)} result(s)\n")
        for r in results:
            print(r.summary())
            print()
        return

    if args.kb_article:
        kb = KnowledgeBase()
        art = kb.get(args.kb_article)
        if art:
            print(art.full_text())
        else:
            print(f"Article not found: {args.kb_article}")
        return

    run_demo()


if __name__ == "__main__":
    main()
