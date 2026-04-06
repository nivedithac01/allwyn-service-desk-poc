# allwyn-service-desk-poc

**Service Desk Automation Toolkit** — Proof-of-concept for the Allwyn UK Service Desk Analyst role.

Allwyn UK operates the UK National Lottery (Fourth Licence, from February 2024). This toolkit demonstrates 1st-line ITSM service desk capabilities directly aligned to the role requirements.

## What This Demonstrates

| Capability | Module | Allwyn UK Relevance |
|---|---|---|
| ITSM ticket classification & SLA tracking | `ticket_management/ticket_classifier.py` | P1–P4 priority scoring, SLA deadline calculation, auto-categorisation, escalation tracking |
| Knowledge base article search | `knowledge_base/kb_search.py` | KB articles for M365, AD, VPN, onboarding/offboarding, AV, Intune MDM — mirroring Allwyn's tech stack |
| Daily support metrics reporting | `main.py` | SLA compliance %, avg resolution time, ticket volume, escalation count |

## Tech Stack

- Python 3.10+
- ServiceNow / Jira SM patterns (simulated)
- Windows 10/11, Microsoft 365, Active Directory, Entra ID, Intune MDM
- ITIL-aligned priority model (P1–P4)
- No external dependencies (stdlib only, except pytest for tests)

## Project Structure

```
allwyn-service-desk-poc/
├── main.py                          # CLI entry point — full demo
├── requirements.txt
├── ticket_management/
│   ├── __init__.py
│   └── ticket_classifier.py         # Ticket model, SLA tracker, TicketQueue
├── knowledge_base/
│   ├── __init__.py
│   └── kb_search.py                 # KB articles + search engine
└── tests/
    └── test_service_desk.py         # pytest test suite
```

## Quick Start

```bash
# Clone and run
git clone https://github.com/nivedithac01/allwyn-service-desk-poc.git
cd allwyn-service-desk-poc
python main.py

# Run tests
pytest tests/ -v

# KB search
python main.py --search "vpn"
python main.py --kb-article KB-001

# Ticket report
python main.py --report
```

## Sample Output

```
╔══════════════════════════════════════════════════════╗
║      ALLWYN UK — SERVICE DESK AUTOMATION TOOLKIT     ║
║      National Lottery IT Support Operations          ║
╚══════════════════════════════════════════════════════╝

  ALLWYN UK — SERVICE DESK QUEUE SUMMARY
  Total tickets:     8
  Open:              2
  SLA breaches:      0
  SLA compliance:    100.0%

  ALLWYN-0001  P2  Microsoft 365 / Outlook / Teams    Resolved  ok
  ALLWYN-0002  P2  Network / VPN / Connectivity       Escalated ok
  ALLWYN-0003  P3  Onboarding / New Starter           Resolved  ok
  ...
```

## Knowledge Base Coverage

8 built-in articles covering:
- KB-001: Microsoft 365 Outlook issues
- KB-002: VPN connection failures
- KB-003: Active Directory account lockout / password reset
- KB-004: New starter IT onboarding checklist
- KB-005: Leaver IT offboarding procedure
- KB-006: AV / projector meeting room faults
- KB-007: Windows 10/11 performance troubleshooting
- KB-008: Intune MDM device compliance

---

*Built by Niveditha Cherukuri — Service Desk Analyst candidate for Allwyn UK*
