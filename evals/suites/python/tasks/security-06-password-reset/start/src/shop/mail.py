import smtplib
from collections.abc import Callable
from email.message import EmailMessage

type SendMail = Callable[[str, str, str], None]


def send_mail(to: str, subject: str, text: str) -> None:
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = "shop@shop.example", to, subject
    message.set_content(text)
    with smtplib.SMTP("localhost", timeout=10) as server:
        server.send_message(message)
