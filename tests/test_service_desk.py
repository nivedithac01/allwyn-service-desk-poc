"""
test_service_desk.py
pytest test suite for the Allwyn UK Service Desk Automation Toolkit.
Tests ticket classification, SLA tracking, queue management, and KB search.
"""

import pytest
from datetime import datetime, timedelta

from ticket_management import Ticket, TicketQueue, classify_ticket, SLA_HOURS
from knowledge_base import KnowledgeBase, KBArticle


# ─── classify_ticket tests ────────────────────────────────────────────────────

class TestClassifyTicket:
    def test_classify_m365_outlook(self):
        assert classify_ticket("Outlook is not loading for the user") == "M365"

    def test_classify_m365_teams(self):
        assert classify_ticket("Microsoft Teams cannot connect to meeting") == "M365"

    def test_classify_networking_vpn(self):
        assert classify_ticket("VPN fails to connect from home") == "NETWORKING"

    def test_classify_networking_dns(self):
        assert classify_ticket("DNS resolution not working for user") == "NETWORKING"

    def test_classify_active_directory_locked(self):
        assert classify_ticket("Account locked — user cannot log in to Active Directory") == "ACTIVE_DIRECTORY"

    def test_classify_onboarding(self):
        assert classify_ticket("New starter setup required for Monday") == "ONBOARDING"

    def test_classify_offboarding(self):
        assert classify_ticket("Leaver process required — user leaving Friday") == "OFFBOARDING"

    def test_classify_av(self):
        assert classify_ticket("Projector not working in main meeting room") == "AV"

    def test_classify_endpoint_slow(self):
        assert classify_ticket("Laptop is very slow and freezing") == "ENDPOINT"

    def test_classify_general_fallback(self):
        assert classify_ticket("Unknown random request not matching any keyword") == "GENERAL"


# ─── SLA_HOURS tests ─────────────────────────────────────────────────────────

class TestSLAHours:
    def test_p1_sla(self):
        assert SLA_HOURS["P1"] == 1

    def test_p2_sla(self):
        assert SLA_HOURS["P2"] == 4

    def test_p3_sla(self):
        assert SLA_HOURS["P3"] == 8

    def test_p4_sla(self):
        assert SLA_HOURS["P4"] == 24


# ─── Ticket tests ─────────────────────────────────────────────────────────────

class TestTicket:
    BASE_TIME = datetime(2026, 4, 6, 9, 0, 0)

    def _make_ticket(self, priority="P3", description="Outlook not loading", summary="Test"):
        return Ticket(
            ticket_id="TEST-001",
            summary=summary,
            description=description,
            priority=priority,
            created_at=self.BASE_TIME,
        )

    def test_ticket_id_assigned(self):
        t = self._make_ticket()
        assert t.ticket_id == "TEST-001"

    def test_auto_category_set(self):
        t = self._make_ticket(description="Outlook not loading Microsoft 365")
        assert t.category == "M365"

    def test_sla_deadline_p2(self):
        t = self._make_ticket(priority="P2")
        expected = self.BASE_TIME + timedelta(hours=4)
        assert t.sla_deadline == expected

    def test_sla_deadline_p3(self):
        t = self._make_ticket(priority="P3")
        expected = self.BASE_TIME + timedelta(hours=8)
        assert t.sla_deadline == expected

    def test_sla_not_breached_when_resolved_in_time(self):
        t = self._make_ticket(priority="P3")
        t.resolve(self.BASE_TIME + timedelta(hours=5))
        assert t.sla_breached is False

    def test_sla_breached_when_resolved_late(self):
        t = self._make_ticket(priority="P3")
        t.resolve(self.BASE_TIME + timedelta(hours=10))
        assert t.sla_breached is True

    def test_resolve_sets_status(self):
        t = self._make_ticket()
        t.resolve(self.BASE_TIME + timedelta(hours=2))
        assert t.status == "Resolved"
        assert t.resolved_at is not None

    def test_resolution_time_calculated(self):
        t = self._make_ticket()
        t.resolve(self.BASE_TIME + timedelta(hours=3))
        assert t.resolution_time_hours == 3.0

    def test_resolution_time_none_before_resolution(self):
        t = self._make_ticket()
        assert t.resolution_time_hours is None

    def test_escalate_sets_status(self):
        t = self._make_ticket()
        t.escalate("2nd Line Team")
        assert t.status == "Escalated"
        assert t.escalated is True
        assert t.assigned_to == "2nd Line Team"

    def test_invalid_priority_raises(self):
        with pytest.raises(ValueError):
            Ticket("T001", "Test", "Test description", priority="P9", created_at=self.BASE_TIME)

    def test_to_dict_keys(self):
        t = self._make_ticket()
        d = t.to_dict()
        required_keys = ["ticket_id", "summary", "priority", "category", "status",
                         "created_at", "sla_deadline", "sla_breached"]
        for k in required_keys:
            assert k in d


# ─── TicketQueue tests ────────────────────────────────────────────────────────

class TestTicketQueue:
    BASE_TIME = datetime(2026, 4, 6, 9, 0, 0)

    def _populated_queue(self):
        queue = TicketQueue()
        t1 = queue.create_ticket("Outlook down", "Outlook Microsoft 365 not loading", "P2", created_at=self.BASE_TIME)
        t1.resolve(self.BASE_TIME + timedelta(hours=2))

        t2 = queue.create_ticket("VPN broken", "VPN connection failure DNS error", "P2", created_at=self.BASE_TIME)

        t3 = queue.create_ticket("New starter", "New starter onboarding Active Directory", "P3",
                                  created_at=self.BASE_TIME)
        t3.resolve(self.BASE_TIME + timedelta(hours=6))

        return queue

    def test_create_ticket_auto_id(self):
        queue = TicketQueue()
        t = queue.create_ticket("Test", "Test description", "P3", created_at=self.BASE_TIME)
        assert t.ticket_id.startswith("ALLWYN-")

    def test_create_multiple_tickets_unique_ids(self):
        queue = TicketQueue()
        t1 = queue.create_ticket("T1", "desc", "P3", created_at=self.BASE_TIME)
        t2 = queue.create_ticket("T2", "desc", "P3", created_at=self.BASE_TIME)
        assert t1.ticket_id != t2.ticket_id

    def test_get_ticket(self):
        queue = TicketQueue()
        t = queue.create_ticket("Test", "desc", "P3", created_at=self.BASE_TIME)
        fetched = queue.get(t.ticket_id)
        assert fetched is t

    def test_get_nonexistent_returns_none(self):
        queue = TicketQueue()
        assert queue.get("INVALID-9999") is None

    def test_open_tickets(self):
        queue = self._populated_queue()
        open_t = queue.open_tickets()
        assert len(open_t) == 1
        assert open_t[0].status == "Open"

    def test_sla_compliance_all_resolved_within_sla(self):
        queue = self._populated_queue()
        # Only resolved tickets are in scope; both resolved within SLA
        compliance = queue.sla_compliance_pct()
        assert compliance == 100.0

    def test_sla_compliance_with_breach(self):
        queue = TicketQueue()
        t = queue.create_ticket("Late ticket", "desc", "P1", created_at=self.BASE_TIME)
        t.resolve(self.BASE_TIME + timedelta(hours=5))  # P1 SLA = 1 hour — breached
        assert queue.sla_compliance_pct() == 0.0

    def test_breached_tickets(self):
        queue = TicketQueue()
        t = queue.create_ticket("Breach ticket", "desc", "P2",
                                 created_at=self.BASE_TIME - timedelta(hours=10))
        # Not resolved — still open but SLA deadline passed
        breached = queue.breached_tickets()
        assert any(b.ticket_id == t.ticket_id for b in breached)

    def test_summary_report_string(self):
        queue = self._populated_queue()
        report = queue.summary_report()
        assert "ALLWYN UK" in report
        assert "SLA compliance" in report

    def test_to_csv_output(self):
        queue = self._populated_queue()
        csv_out = queue.to_csv()
        assert "ticket_id" in csv_out
        assert "ALLWYN-" in csv_out


# ─── KnowledgeBase tests ─────────────────────────────────────────────────────

class TestKnowledgeBase:
    def test_article_count(self):
        kb = KnowledgeBase()
        assert kb.article_count() == 8

    def test_search_vpn_returns_result(self):
        kb = KnowledgeBase()
        results = kb.search("vpn")
        assert len(results) >= 1
        assert any("VPN" in r.title for r in results)

    def test_search_outlook_returns_m365_article(self):
        kb = KnowledgeBase()
        results = kb.search("outlook")
        assert any("KB-001" == r.article_id for r in results)

    def test_search_password_reset_returns_ad_article(self):
        kb = KnowledgeBase()
        results = kb.search("password reset")
        assert any("KB-003" == r.article_id for r in results)

    def test_search_new_starter_returns_onboarding(self):
        kb = KnowledgeBase()
        results = kb.search("new starter")
        assert any("KB-004" == r.article_id for r in results)

    def test_search_leaver_returns_offboarding(self):
        kb = KnowledgeBase()
        results = kb.search("leaver")
        assert any("KB-005" == r.article_id for r in results)

    def test_search_intune_returns_mdm_article(self):
        kb = KnowledgeBase()
        results = kb.search("intune")
        assert any("KB-008" == r.article_id for r in results)

    def test_get_article_by_id(self):
        kb = KnowledgeBase()
        art = kb.get("KB-001")
        assert art is not None
        assert art.article_id == "KB-001"

    def test_get_nonexistent_returns_none(self):
        kb = KnowledgeBase()
        assert kb.get("KB-999") is None

    def test_get_increments_views(self):
        kb = KnowledgeBase()
        art = kb.get("KB-002")
        initial_views = art.views - 1  # -1 because get already incremented
        art2 = kb.get("KB-002")
        assert art2.views == initial_views + 2

    def test_by_category_m365(self):
        kb = KnowledgeBase()
        results = kb.by_category("M365")
        assert len(results) >= 1

    def test_article_full_text(self):
        kb = KnowledgeBase()
        art = kb.get("KB-003")
        text = art.full_text()
        assert "SYMPTOMS" in text
        assert "RESOLUTION STEPS" in text

    def test_article_summary(self):
        kb = KnowledgeBase()
        art = kb.get("KB-004")
        s = art.summary()
        assert "KB-004" in s
        assert "Category" in s

    def test_search_empty_query_returns_all(self):
        kb = KnowledgeBase()
        results = kb.search("")
        assert len(results) == kb.article_count()

    def test_top_articles(self):
        kb = KnowledgeBase()
        kb.get("KB-001"); kb.get("KB-001"); kb.get("KB-002")
        top = kb.top_articles(n=2)
        assert len(top) == 2
        assert top[0].article_id == "KB-001"
