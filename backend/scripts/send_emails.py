"""Plays the part of the mail server: sends emails to POST /api/emails. Run from backend/:

    python -m scripts.send_emails                                      five ready-made conversations
    python -m scripts.send_emails --from jonas@example.com --subject "Printer is broken" --body "Help!"
    python -m scripts.send_emails --reply-to <id> --body "Same error"  answers an earlier email

It uses the default team's key; pass --key for a team made with scripts.add_team.
"""
import argparse
import json
import uuid
from datetime import UTC, datetime, timedelta

import httpx

from app.core.config import settings


class MailServer:
    def __init__(self, url: str, key: str):
        self._client = httpx.Client(base_url=url, headers={"X-API-Key": key}, timeout=10)

    def send(self, email: dict) -> dict:
        try:
            answer = self._client.post("/api/emails", json=email)
        except httpx.HTTPError as error:
            raise SystemExit(f"The app does not answer: {error}. Send the same email again later.") from None
        if answer.status_code not in (200, 201):
            raise SystemExit(f"Refused ({answer.status_code}): {answer.json().get('detail', answer.text)}")
        saved = answer.json()
        what = "already saved" if saved["duplicate"] else "saved"
        print(f"  {email['id']:<22} {email['subject'][:38]:<40} {what}, task {saved['task_id']}")
        return saved


def make(id: str, sender: str, subject: str, body: str, reply_to: str | None = None, minutes_ago: int = 0) -> dict:
    sent = datetime.now(UTC) - timedelta(minutes=minutes_ago)
    return {"id": id, "reply_to": reply_to, "from": sender, "subject": subject, "body": body, "sent_at": sent.isoformat()}


def demo(server: MailServer) -> None:
    run = uuid.uuid4().hex[:6]  # new ids each time, so the script can run again

    print("A conversation with two replies: one task")
    tasks = {server.send(email)["task_id"] for email in (
        make(f"{run}-printer-1", "jonas@example.com", "Printer is broken", "The printer on floor 2 shows error 50.", None, 30),
        make(f"{run}-printer-2", "jonas@example.com", "Re: Printer is broken", "I restarted it, same error.", f"{run}-printer-1", 20),
        make(f"{run}-printer-3", "lena@example.com", "Re: Printer is broken", "It fails for me too.", f"{run}-printer-2", 10),
    )}
    print("The last reply first, the first email last: still one task in the end")
    for email in (
        make(f"{run}-laptop-3", "maria@example.com", "Re: New laptop", "Thursday is fine.", f"{run}-laptop-2", 5),
        make(f"{run}-laptop-1", "maria@example.com", "New laptop", "I start on Monday. Can I get a laptop?", None, 50),
        make(f"{run}-laptop-2", "it@example.com", "Re: New laptop", "Is Thursday early enough?", f"{run}-laptop-1", 25),
    ):
        server.send(email)
    print("An HTML email")
    server.send(make(f"{run}-invoice-1", "billing@shop.example", "Invoice 2041",
                     "<h2>Invoice 2041</h2><table><tr><th>Item</th><th>Price</th></tr><tr><td>Paper</td><td>12.50</td></tr></table>"
                     "<p>Please pay by <b>15 January</b>.</p>", None, 8))
    print("The same email twice: saved once")
    twice = make(f"{run}-room-1", "omar@example.com", "Room booking", "Is room 4 free tomorrow?", None, 3)
    server.send(twice)
    server.send(twice)
    print("An email that tries to run code: shown, but harmless")
    server.send(make(f"{run}-attack-1", "stranger@example.com", "You have won",
                     "<p>Click <a href=\"javascript:document.title='HACKED'\">here</a></p><script>document.title='HACKED'</script>"
                     "<img src=x onerror=\"document.title='HACKED'\">", None, 1))
    if len(tasks) != 1:
        raise SystemExit("The replies did not land in one task.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--key", default=settings.ingest_api_key)
    parser.add_argument("--from", dest="sender", default="jonas@example.com")
    parser.add_argument("--subject")
    parser.add_argument("--body")
    parser.add_argument("--reply-to")
    args = parser.parse_args()
    server = MailServer(args.url, args.key)
    if args.body is None and args.subject is None and args.reply_to is None:
        demo(server)
        return
    if args.body is None:
        parser.error("--body is needed")
    email = make(f"mail-{uuid.uuid4().hex[:10]}", args.sender,
                 args.subject or ("Re: your email" if args.reply_to else "(no subject)"), args.body, args.reply_to)
    server.send(email)
    print(f"Answer it with:\n  python -m scripts.send_emails --reply-to {email['id']} --body {json.dumps('Your reply')}")


if __name__ == "__main__":
    main()
