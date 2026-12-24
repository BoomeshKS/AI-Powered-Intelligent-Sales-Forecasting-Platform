
"""
SalesGenie AI - Milestone 2
Personalized Outreach and Engagement Module

Features:
1. Personalized email generation
2. Multiple email tones and goals
3. Email quality checking
4. SMTP email delivery (optional)
5. Engagement tracking
6. Follow-up recommendations
7. Outreach analytics
"""

import os
import re
import smtplib

from datetime import datetime
from email.message import EmailMessage
from typing import Dict, Optional

from backend import intelligence
from backend import llm
from backend import models


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

TONES = [
    "professional",
    "friendly",
    "direct"
]

GOALS = [
    "intro",
    "follow_up",
    "demo",
    "re_engage"
]

SPAM_WORDS = [
    "free",
    "guarantee",
    "act now",
    "limited time",
    "urgent",
    "100%",
    "click here",
    "no obligation",
    "winner",
    "risk-free",
    "buy now"
]

CTA_RE = re.compile(
    r"\b(call|chat|demo|minutes|meeting|reply|connect|talk|walkthrough|time)\b",
    re.I
)

STATUS_RANK = {
    "Draft": 0,
    "Sent": 1,
    "Opened": 2,
    "Clicked": 3,
    "Replied": 4
}

EVENT_STATUS = {
    "sent": "Sent",
    "opened": "Opened",
    "clicked": "Clicked",
    "replied": "Replied",
    "bounced": "Bounced"
}

EVENT_FIELD = {
    "sent": "sent_at",
    "opened": "opened_at",
    "clicked": "clicked_at",
    "replied": "replied_at"
}


# ---------------------------------------------------------
# SENDER INFORMATION
# ---------------------------------------------------------

def sender() -> Dict[str, str]:
    """Get sender details from environment variables."""

    return {
        "name": os.getenv("SENDER_NAME", "Alex"),
        "company": os.getenv("SENDER_COMPANY", "SalesGenie")
    }


def first_name(lead) -> str:
    """Extract the contact's first name."""

    return (
        lead.contact_name.strip().split(" ")[0]
        if lead.contact_name
        else ""
    )


# ---------------------------------------------------------
# EMAIL TEMPLATE GENERATION
# ---------------------------------------------------------

def _template(
    lead,
    insight: dict,
    tone: str,
    goal: str
) -> dict:

    """Generate a personalized email using templates."""

    s = sender()
    fn = first_name(lead)

    greetings = {
        "professional": f"Hello {fn}," if fn else "Hello,",
        "friendly": f"Hi {fn}," if fn else "Hi there,",
        "direct": f"{fn}," if fn else "Hello,"
    }

    hello = greetings[tone]

    need = (
        insight.get("business_needs")
        or ["operational efficiency"]
    )[0].lower()

    opportunity = (
        insight.get("opportunities")
        or ["process automation"]
    )[0].lower()

    stack = ", ".join(
        (lead.tech_stack or [])[:3]
    )

    stack_line = (
        f" Since your team works with {stack}, "
        "integration should be straightforward."
        if stack else ""
    )

    industry = (
        lead.industry or "your industry"
    ).lower()

    # Select the opening according to email goal.
    openers = {
        "intro": (
            f"I'm reaching out because teams in {industry} "
            f"like {lead.company_name} are often focused on {need}."
        ),

        "follow_up": (
            f"Following up on my earlier note about {need} "
            f"at {lead.company_name}."
        ),

        "demo": (
            f"I'd like to show how we help {industry} teams "
            f"with {need}, tailored to {lead.company_name}."
        ),

        "re_engage": (
            f"It's been a while since we spoke, and I wanted "
            f"to check whether {need} is still a priority at "
            f"{lead.company_name}."
        )
    }

    opener = openers[goal]

    value = (
        f"We help companies move faster on "
        f"{opportunity}.{stack_line}"
    )

    calls_to_action = {
        "direct": "Do you have 15 minutes this week for a call?",

        "friendly": (
            "Would you be open to a quick 15-minute chat this week?"
        ),

        "professional": (
            "Would you be available for a brief 15-minute call this week?"
        )
    }

    cta = calls_to_action[tone]

    if goal == "demo":
        cta = (
            "Could I walk you through a short demo this week? "
            "It takes about 20 minutes."
        )

    closings = {
        "professional": "Kind regards,",
        "friendly": "Best,",
        "direct": "Thanks,"
    }

    close = closings[tone]

    body = (
        f"{hello}\n\n"
        f"{opener} {value}\n\n"
        f"{cta}\n\n"
        f"{close}\n"
        f"{s['name']}\n"
        f"{s['company']}"
    )

    # Alternative email subjects.
    subjects = {
        "intro": [
            f"{lead.company_name} and {need}",
            f"Idea for {lead.company_name}",
            f"Quick question, {fn}" if fn else "Quick question"
        ],

        "follow_up": [
            f"Re: {need} at {lead.company_name}",
            f"Following up, {fn}" if fn else "Following up",
            "Worth a quick chat?"
        ],

        "demo": [
            f"15-minute demo for {lead.company_name}",
            f"See it in action: {opportunity}",
            "Short walkthrough?"
        ],

        "re_engage": [
            f"Still focused on {need}?",
            f"Checking in, {fn}" if fn else "Checking in",
            f"New ideas for {lead.company_name}"
        ]
    }

    selected_subjects = subjects[goal]

    return {
        "email_subject": selected_subjects[0],
        "alt_subjects": selected_subjects[1:],
        "email_content": body,
        "source": "template"
    }


# ---------------------------------------------------------
# AI EMAIL GENERATION
# ---------------------------------------------------------

def _llm_email(
    lead,
    insight: dict,
    tone: str,
    goal: str
) -> Optional[dict]:

    """Generate email using the configured LLM provider."""

    if llm.provider() == "none":
        return None

    s = sender()

    # Use only available lead and company information.
    facts = {
        "company": lead.company_name,
        "industry": lead.industry,
        "contact_first_name": first_name(lead) or None,
        "contact_title": lead.contact_title,
        "company_size": lead.company_size,
        "funding_stage": lead.funding_stage,
        "tech_stack": lead.tech_stack,
        "likely_needs": insight.get("business_needs"),
        "opportunities": insight.get("opportunities")
    }

    prompt = (
        f"Write a short B2B sales outreach email. "
        f"Tone: {tone}. Goal: {goal}. "
        f"Sender: {s['name']} from {s['company']}.\n"

        "Rules: under 120 words; personalise using ONLY "
        "the facts below; do not invent news, metrics, "
        "customers or claims; no spam phrases; end with "
        "one clear low-friction call to action.\n"

        'Reply with JSON only: '
        '{"subject": str, "alt_subjects": [str, str], "body": str}\n'

        f"Facts: {facts}"
    )

    data, name = llm.generate_json(
        prompt,
        temperature=0.6
    )

    if (
        not data
        or not str(data.get("body", "")).strip()
        or not str(data.get("subject", "")).strip()
    ):
        return None

    return {
        "email_subject": str(
            data["subject"]
        ).strip()[:300],

        "alt_subjects": [
            str(x)
            for x in (data.get("alt_subjects") or [])
        ][:2],

        "email_content": str(
            data["body"]
        ).strip(),

        "source": name
    }


# ---------------------------------------------------------
# EMAIL QUALITY CHECKING
# ---------------------------------------------------------

def quality_check(
    lead,
    subject: str,
    body: str
) -> dict:

    """Check email length, personalization, CTA and spam words."""

    words = len(
        re.findall(r"\w+", body)
    )

    text = f"{subject} {body}".lower()

    spam = sorted({
        word
        for word in SPAM_WORDS
        if word in text
    })

    fn = first_name(lead).lower()

    personalised = bool(
        (fn and fn in body.lower())
        or (
            lead.company_name or ""
        ).lower() in text
    )

    has_cta = bool(
        CTA_RE.search(body)
    )

    ok_len = 40 <= words <= 160

    ok_subject = 3 <= len(subject) <= 70

    score = (
        100
        - (0 if ok_len else 20)
        - (0 if personalised else 25)
        - (0 if has_cta else 25)
        - (0 if ok_subject else 10)
        - 10 * len(spam)
    )

    notes = []

    if not ok_len:
        notes.append(
            f"Length is {words} words; aim for 40 to 160."
        )

    if not personalised:
        notes.append(
            "Mention the contact's name or company."
        )

    if not has_cta:
        notes.append(
            "Add a clear call to action."
        )

    if not ok_subject:
        notes.append(
            "Keep the subject between 3 and 70 characters."
        )

    if spam:
        notes.append(
            "Avoid spam-trigger words: "
            + ", ".join(spam)
        )

    return {
        "score": max(0, score),
        "word_count": words,
        "personalised": personalised,
        "has_cta": has_cta,
        "spam_words": spam,
        "notes": notes
    }


# ---------------------------------------------------------
# MAIN EMAIL GENERATION FUNCTION
# ---------------------------------------------------------

def generate_email(
    lead,
    tone: str = "professional",
    goal: str = "intro"
) -> dict:

    """Generate and quality-check a personalized email."""

    if tone not in TONES:
        raise ValueError(
            f"tone must be one of {TONES}"
        )

    if goal not in GOALS:
        raise ValueError(
            f"goal must be one of {GOALS}"
        )

    # Get existing company insights.
    if lead.insights:

        insight = {
            column: getattr(
                lead.insights[0],
                column
            )

            for column in (
                "business_needs",
                "opportunities"
            )
        }

    else:

        insight = intelligence.rule_insight(
            lead
        )

    # Try AI generation first.
    # Use templates if the AI provider is unavailable.
    result = (
        _llm_email(
            lead,
            insight,
            tone,
            goal
        )
        or
        _template(
            lead,
            insight,
            tone,
            goal
        )
    )

    # Check email quality.
    result["quality"] = quality_check(
        lead,
        result["email_subject"],
        result["email_content"]
    )

    result.update(
        tone=tone,
        goal=goal
    )

    return result


# ---------------------------------------------------------
# EMAIL DELIVERY
# ---------------------------------------------------------

def deliver(lead, campaign) -> str:

    """
    Send email using Resend API (preferred) or SMTP if configured.

    If neither provider is configured, return manual.
    """

    resend_key = os.getenv("RESEND_API_KEY", "").strip()
    if resend_key:
        if not lead.email:
            raise ValueError("Lead has no email address")
        import httpx
        sender = (
            os.getenv("RESEND_FROM", "").strip()
            or os.getenv("SMTP_FROM", "").strip()
            or "SalesGenie <onboarding@resend.dev>"
        )
        response = httpx.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {resend_key}",
                "Content-Type": "application/json",
            },
            json={
                "from": sender,
                "to": [lead.email],
                "subject": campaign.email_subject or "",
                "text": campaign.email_content or "",
            },
            timeout=15.0,
        )
        response.raise_for_status()
        return "resend"

    host = os.getenv("SMTP_HOST")

    if not host:
        return "manual"

    if not lead.email:
        raise ValueError(
            "Lead has no email address"
        )

    msg = EmailMessage()

    msg["Subject"] = (
        campaign.email_subject or ""
    )

    msg["To"] = lead.email

    msg["From"] = os.getenv(
        "SMTP_FROM",
        os.getenv(
            "SMTP_USER",
            "noreply@example.com"
        )
    )

    msg.set_content(
        campaign.email_content
    )

    with smtplib.SMTP(
        host,
        int(os.getenv("SMTP_PORT", "587")),
        timeout=15
    ) as smtp:

        smtp.starttls()

        if os.getenv("SMTP_USER"):

            smtp.login(
                os.getenv("SMTP_USER"),
                os.getenv("SMTP_PASSWORD", "")
            )

        smtp.send_message(msg)

    return "smtp"


# ---------------------------------------------------------
# ENGAGEMENT EVENT TRACKING
# ---------------------------------------------------------

def record_event(
    db,
    lead,
    event_type: str,
    campaign=None,
    when: Optional[datetime] = None
) -> models.EngagementEvent:

    """Record an email engagement event."""

    when = when or datetime.utcnow()

    event = models.EngagementEvent(
        lead_id=lead.lead_id,

        campaign_id=(
            campaign.campaign_id
            if campaign
            else None
        ),

        event_type=event_type,
        occurred_at=when
    )

    db.add(event)

    if campaign:

        if event_type == "bounced":

            campaign.campaign_status = "Bounced"

        else:

            setattr(
                campaign,
                EVENT_FIELD[event_type],
                getattr(
                    campaign,
                    EVENT_FIELD[event_type]
                ) or when
            )

            if (
                STATUS_RANK.get(
                    campaign.campaign_status,
                    0
                )
                <
                STATUS_RANK[
                    EVENT_STATUS[event_type]
                ]
            ):

                campaign.campaign_status = (
                    EVENT_STATUS[event_type]
                )

    if (
        event_type == "sent"
        and lead.lead_status == "New"
    ):

        lead.lead_status = "Contacted"

    db.commit()

    db.refresh(event)

    return event


# ---------------------------------------------------------
# ENGAGEMENT SUMMARY
# ---------------------------------------------------------

def engagement_summary(lead) -> dict:

    """Calculate email engagement statistics for a lead."""

    counts = {
        "sent": 0,
        "opened": 0,
        "clicked": 0,
        "replied": 0,
        "bounced": 0
    }

    for event in lead.events:

        if event.event_type in counts:

            counts[event.event_type] += 1

    sent = counts["sent"]

    return {
        "counts": counts,

        "open_rate": (
            round(
                counts["opened"] / sent,
                3
            )
            if sent else None
        ),

        "click_rate": (
            round(
                counts["clicked"] / sent,
                3
            )
            if sent else None
        ),

        "reply_rate": (
            round(
                counts["replied"] / sent,
                3
            )
            if sent else None
        ),

        "last_event_at": max(
            (
                event.occurred_at
                for event in lead.events
            ),
            default=None
        ),

        "timeline": [
            {
                "event_id": event.event_id,
                "event_type": event.event_type,
                "campaign_id": event.campaign_id,
                "occurred_at": event.occurred_at
            }

            for event in reversed(
                lead.events
            )
        ]
    }


# ---------------------------------------------------------
# NEXT-BEST-ACTION RECOMMENDATION
# ---------------------------------------------------------

def recommend_next_step(
    lead,
    now: Optional[datetime] = None
) -> dict:

    """Recommend the next sales action using engagement and priority."""

    now = now or datetime.utcnow()

    eng = engagement_summary(
        lead
    )["counts"]

    score = lead.latest_score

    priority = (
        lead.latest_priority
        or "Unscored"
    )

    sent_dates = [
        campaign.sent_at
        for campaign in lead.campaigns
        if campaign.sent_at
    ]

    days_since = (
        (now - max(sent_dates)).days
        if sent_dates
        else None
    )

    def rec(
        action,
        reason,
        goal,
        tone,
        urgency,
        channel="email",
        when="Tue to Thu, 9 to 11am recipient time"
    ):

        return {
            "action": action,
            "reason": reason,
            "suggested_goal": goal,
            "suggested_tone": tone,
            "urgency": urgency,
            "channel": channel,
            "best_send_window": when,
            "lead_priority": priority,
            "lead_score": score
        }

    # Closed leads do not need further outreach.
    if lead.lead_status in (
        "Closed Won",
        "Closed Lost"
    ):

        return rec(
            "No outreach needed",
            f"Lead is {lead.lead_status}.",
            None,
            None,
            "none",
            channel="none",
            when="n/a"
        )

    # Handle bounced emails.
    if eng["bounced"]:

        return rec(
            "Verify the email address or switch channel",

            "The last email bounced; sending again to "
            "the same address will hurt deliverability.",

            "intro",
            "professional",
            "high",

            channel="phone or LinkedIn",
            when="Business hours"
        )

    # Handle replies.
    if eng["replied"]:

        return rec(
            "Reply within 24 hours and propose a meeting",

            "The contact replied, the strongest buying signal.",

            "demo",
            "friendly",
            "high",

            when="Today"
        )

    # Handle link clicks.
    if eng["clicked"]:

        return rec(
            "Follow up in 1 to 2 days referencing what they clicked",

            "They clicked a link but have not replied.",

            "demo",
            "direct",
            "high"
        )

    # Handle repeated email opens.
    if eng["opened"] >= 2:

        return rec(
            "Send a shorter follow-up with a single clear call to action",

            f"Opened {eng['opened']} times without a click "
            "or reply, so interest exists but the ask may be unclear.",

            "follow_up",
            "direct",
            "medium"
        )

    # Handle leads contacted several days ago.
    if days_since is not None and days_since >= 3:

        return rec(
            "Send a follow-up with a new subject line",

            f"Sent {days_since} days ago with no opens recorded.",

            "follow_up",
            "friendly",
            "medium"
        )

    if days_since is not None:

        return rec(
            "Wait, then follow up",

            f"Last email was sent {days_since} day(s) ago; give it 3 days.",

            "follow_up",
            "friendly",
            "low"
        )

    # No previous outreach.
    if priority == "Hot":

        return rec(
            "Send a personalised intro email now",

            "High score and no outreach yet.",

            "intro",
            "professional",
            "high",

            when="Within 24 hours"
        )

    if priority == "Warm":

        return rec(
            "Send an intro email this week",

            "Moderate score and no outreach yet.",

            "intro",
            "friendly",
            "medium"
        )

    if priority == "Cold":

        return rec(
            "Add to a low-touch nurture sequence",

            "Low score; avoid heavy manual effort for now.",

            "intro",
            "friendly",
            "low"
        )

    return rec(
        "Analyse the lead first",

        "No score yet, so prioritisation is not possible.",

        "intro",
        "professional",
        "low",

        channel="none",
        when="n/a"
    )


# ---------------------------------------------------------
# OUTREACH ANALYTICS
# ---------------------------------------------------------

def analytics(db) -> dict:

    """Calculate campaign and outreach performance."""

    campaigns = (
        db.query(models.OutreachCampaign).all()
    )

    sent = [
        campaign
        for campaign in campaigns
        if campaign.sent_at
    ]

    total_sent = len(sent)

    def rate(field):

        return (
            round(
                sum(
                    1
                    for campaign in sent
                    if getattr(campaign, field)
                ) / total_sent,
                3
            )
            if total_sent
            else None
        )

    by_status = {}

    for campaign in campaigns:

        status = campaign.campaign_status

        by_status[status] = (
            by_status.get(status, 0) + 1
        )

    return {
        "campaigns": len(campaigns),

        "sent": total_sent,

        "by_status": by_status,

        "open_rate": rate("opened_at"),

        "click_rate": rate("clicked_at"),

        "reply_rate": rate("replied_at"),

        "bounced": sum(
            1
            for campaign in campaigns
            if campaign.campaign_status == "Bounced"
        )
    }
