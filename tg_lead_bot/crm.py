from __future__ import annotations

import html
from urllib.parse import urlsplit

import httpx

from .storage import Lead


def format_manager_card(lead: Lead) -> str:
    user_ref = f"@{html.escape(lead.username.lstrip('@'))}" if lead.username else "не указан"
    return "\n".join(
        [
            f"<b>Новая заявка #{lead.id or '—'}</b>",
            f"<b>Услуга:</b> {html.escape(lead.service)}",
            f"<b>Бюджет:</b> {html.escape(lead.budget)}",
            f"<b>Срок:</b> {html.escape(lead.timeline)}",
            f"<b>Задача:</b> {html.escape(lead.details)}",
            f"<b>Контакт:</b> {html.escape(lead.contact)} ({user_ref})",
            f"<b>Создано:</b> {html.escape(lead.created_at)}",
        ]
    )


def lead_to_payload(lead: Lead) -> dict[str, object]:
    return {
        "id": lead.id,
        "service": lead.service,
        "budget": lead.budget,
        "timeline": lead.timeline,
        "details": lead.details,
        "contact": lead.contact,
        "username": lead.username,
        "created_at": lead.created_at,
        "status": lead.status,
    }


async def send_crm_webhook(
    webhook_url: str,
    lead: Lead,
    client: httpx.AsyncClient | None = None,
) -> dict[str, object]:
    url = webhook_url.strip()
    if not url:
        return {"sent": False, "reason": "unconfigured"}
    parsed = urlsplit(url)
    if parsed.scheme not in {"https", "http"} or not parsed.netloc:
        return {"sent": False, "reason": "invalid_url"}

    payload = lead_to_payload(lead)
    try:
        if client is not None:
            resp = await client.post(url, json=payload, timeout=10.0)
        else:
            async with httpx.AsyncClient() as owned:
                resp = await owned.post(url, json=payload, timeout=10.0)
        resp.raise_for_status()
        return {"sent": True, "status_code": resp.status_code}
    except httpx.HTTPError as exc:
        return {"sent": False, "reason": str(exc)}
