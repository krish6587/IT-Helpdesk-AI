import re
from datetime import datetime, timezone
from sqlalchemy import select
from db.database import KnowledgeDocument
from db.operations import ToolExecution
from db.workflows import Request, Asset
from services.workflows import stock, submit


async def request_tool(db, user, query, history):
    text = query.lower().strip()
    tool = "request assistant"
    sources = []
    if text == "confirm laptop":
        if len(history) < 2 or history[-1].agent_used != "laptop confirmation":
            answer = "Ask for a laptop first. An existing request can be tracked in Service Requests."
        else:
            req = await submit(db, user, "Laptop allocation", history[-2].content[:1000])
            answer = f"Request **{req.id}** submitted for approval. See Service Requests for updates."
            tool = "create_service_request"
    elif "laptop" in text and re.search(r"\b(i need|i want|please order|please request|allocate me)\b", text):
        available = await stock(db, "Laptop")
        if available:
            tool = "laptop confirmation"
            answer = f"{available} laptops available. Reply **confirm laptop** to submit your message as the business justification for manager approval."
        else:
            answer = "There are no available laptops."
    elif "my" in text and ("assets" in text or "assigned hardware" in text):
        tool = "get_my_assets"
        rows = await db.scalars(select(Asset).where(Asset.owner == user.id))
        answer = "\n\n".join(f"{r.serial} · {r.model}" for r in rows) or "No assigned assets."
    elif "my" in text and "request" in text and any(w in text for w in ("pending", "status", "show", "list")):
        tool = "get_approval_status"
        rows = await db.scalars(select(Request).where(Request.employee == user.id)
                                .order_by(Request.created.desc()).limit(10))
        answer = "\n\n".join(f"{r.kind} · {r.status} · {r.id}" for r in rows) or "No requests found."
    elif "company policy" in text or ("nexora" in text and any(term in text for term in (
            "leave", "policy", "benefit", "holiday", "work from home", "payroll", "payslip",
            "punch", "reimbursement", "helpdesk", "licence", "laptop", "attendance", "printer"))):
        tool = "search_company_knowledge"
        terms = set(re.findall(r"[a-z]{4,}", text)) - set(
            "nexora what when where many does employees employee company policy have days allowed allow your about".split())
        matches = []
        for doc in await db.scalars(select(KnowledgeDocument).where(KnowledgeDocument.source == "upload")):
            for paragraph in re.split(r"\n\s*\n", doc.content):
                words = set(re.findall(r"[a-z]{4,}", paragraph.lower()))
                score = len(words & terms)
                if terms and score >= max(1, len(terms) * 0.6):
                    matches.append((score, doc.title, paragraph))
        if not matches:
            answer = "I couldn't verify that in the uploaded company policies. Please check with HR or IT."
        else:
            _, title, passage = max(matches)
            sources = [{"source": title, "content": passage[:200]}]
            answer = f"{passage[:1200]}\n\nSource: **{title}**"
    else:
        return None
    db.add(ToolExecution(user_id=user.id, tool=tool, outcome="success", executed_at=datetime.now(timezone.utc)))
    return dict(final_response=answer, agent_used=tool, confidence=0, sources=sources)

