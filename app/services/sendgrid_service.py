from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from app.config import settings


class SendGridService:
    def __init__(self):
        self.client = SendGridAPIClient(api_key=settings.SENDGRID_API_KEY)

    async def send_email(self, to: str, subject: str, template_id: str = None, dynamic_data: dict = None) -> str:
        message = Mail(
            from_email="noreply@example.com",
            to_emails=to,
            subject=subject,
        )

        if template_id:
            message.template_id = template_id
            if dynamic_data:
                message.dynamic_template_data = dynamic_data

        response = self.client.send(message)
        return response.headers.get("X-Message-Id", "")