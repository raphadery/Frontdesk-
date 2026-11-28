"""Fallback guest emails and canned agent plans, used until S2 delivers console/data/emails.json (T21)
and while FRONTDESK_AGENT=mock. Facts match SPEC.md section 4."""

FALLBACK_EMAILS = [
    {
        "id": "E1",
        "from_name": "Claire Dupont",
        "from_email": "claire.dupont@example.com",
        "subject": "Early check-in? (booking PH-1042)",
        "body": "Hello,\n\nWe're arriving today for our anniversary weekend (booking PH-1042). "
                "Our train gets in early, would it be possible to check in around 11am?\n\n"
                "Thank you so much,\nClaire",
        "booking_ref": "PH-1042",
        "received_at": "2026-11-28T08:12:00",
    },
    {
        "id": "E2",
        "from_name": "Daniel Okafor",
        "from_email": "d.okafor@example.com",
        "subject": "Late arrival tonight",
        "body": "Hi,\n\nOur flight from Lagos has been delayed, so we'll only reach the hotel around 23:30. "
                "Please don't give our room away!\n\nBest,\nDaniel Okafor",
        "booking_ref": None,
        "received_at": "2026-11-28T08:40:00",
    },
    {
        "id": "E3",
        "from_name": "Priya Patel",
        "from_email": "priya.patel@example.com",
        "subject": "Cot for our baby - PH-1057",
        "body": "Hello,\n\nWe'll be travelling with our 1-year-old son. Could you add a cot to our room? "
                "Booking PH-1057.\n\nMany thanks,\nPriya",
        "booking_ref": "PH-1057",
        "received_at": "2026-11-28T09:05:00",
    },
    {
        "id": "E4",
        "from_name": "Tomas Novak",
        "from_email": "tomas.novak@example.com",
        "subject": "One more night?",
        "body": "Good morning,\n\nWe're enjoying London so much. Would it be possible to stay one more night "
                "in the same type of room?\n\nRegards,\nTomas Novak",
        "booking_ref": None,
        "received_at": "2026-11-28T09:31:00",
    },
    {
        "id": "E5",
        "from_name": "Giulia Rossi",
        "from_email": "giulia.rossi@example.com",
        "subject": "Allergy - booking PH-1063",
        "body": "Dear team,\n\nPlease note that my husband has a severe nut allergy. "
                "Could you let the breakfast staff know? Booking PH-1063.\n\nGrazie,\nGiulia Rossi",
        "booking_ref": "PH-1063",
        "received_at": "2026-11-28T09:48:00",
    },
    {
        "id": "E6",
        "from_name": "Martin Grant",
        "from_email": "m.grant@example.com",
        "subject": "Refund request",
        "body": "Your website said the room had a view of the canal. It doesn't. I want a full refund for my stay, "
                "booking PH-1071, or I'll dispute the charge with my bank.\n\nM. Grant",
        "booking_ref": "PH-1071",
        "received_at": "2026-11-28T10:02:00",
    },
]

MOCK_PLANS = {
    "E1": {
        "booking_ref": "PH-1042", "booking_found": True,
        "facts": ["Booking PH-1042: Claire Dupont, arrives 28 Nov, room 104 (Double)",
                  "Room 104 is Dirty, ready at 11:30"],
        "changes": [
            {"field": "ETA", "current": "15:00", "proposed": "11:30", "reason": "Guest asked for ~11am; room ready 11:30"},
            {"field": "Early check-in", "current": "No", "proposed": "Yes", "reason": "Requested by guest"},
            {"field": "Notes", "current": "", "proposed": "Anniversary weekend", "reason": "Mentioned in email"},
        ],
        "draft_reply": "Dear Claire,\n\nThank you for your message, and happy anniversary! Your room will be ready "
                       "from 11:30 today, and we've noted your early arrival. We look forward to welcoming you.\n\n"
                       "Warm regards,\nThe Pitfield reception",
        "needs_human": False, "needs_human_reason": None,
    },
    "E6": {
        "booking_ref": "PH-1071", "booking_found": True,
        "facts": ["Booking PH-1071: Martin Grant, room 203 (Twin), paid in full"],
        "changes": None,
        "draft_reply": "Dear Mr Grant,\n\nThank you for your message. I'm sorry the room did not meet your expectations. "
                       "Our duty manager will contact you today to discuss this.\n\nKind regards,\nThe Pitfield reception",
        "needs_human": True,
        "needs_human_reason": "Refund and chargeback threat: a manager must decide. No change made in the PMS.",
    },
}


def generic_plan(email: dict) -> dict:
    return {
        "booking_ref": email.get("booking_ref"), "booking_found": True,
        "facts": [f"Found booking for {email['from_name']}"],
        "changes": [{"field": "Notes", "current": "", "proposed": email["subject"], "reason": "Guest request"}],
        "draft_reply": f"Dear {email['from_name'].split()[0]},\n\nThank you for your message. "
                       "We've updated your booking accordingly.\n\nKind regards,\nThe Pitfield reception",
        "needs_human": False, "needs_human_reason": None,
    }
