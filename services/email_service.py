import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import httpx
import logging
from typing import List, Tuple
from models import JobPost
from services.config_manager import ConfigManager

logger = logging.getLogger(__name__)
config_mgr = ConfigManager()

class EmailService:
    @staticmethod
    async def send_job_notification(
        to_email: str,
        role: str,
        jobs: List[JobPost],
        unsubscribe_token: str
    ) -> Tuple[bool, str]:
        """
        Sends a professional HTML email notification.
        Supports:
        1. Free SMTP (Gmail / Outlook / Yahoo).
        2. Free Brevo (Sendinblue) API Key (300 emails/day free).
        3. Simulated log mode with actionable guidance.
        """
        cfg = config_mgr.load_config()
        smtp_server = os.getenv("SMTP_SERVER") or cfg.get("smtp_server") or "smtp.gmail.com"
        smtp_port = int(os.getenv("SMTP_PORT") or cfg.get("smtp_port") or 587)
        smtp_username = os.getenv("SMTP_USERNAME") or cfg.get("smtp_username") or ""
        smtp_password = os.getenv("SMTP_PASSWORD") or cfg.get("smtp_password") or ""
        api_key = os.getenv("BREVO_API_KEY") or cfg.get("api_key") or ""
        from_email = os.getenv("NOTIFY_FROM_EMAIL") or cfg.get("from_email") or smtp_username or "alerts@velai.ai"
        app_url = os.getenv("APP_BASE_URL", "http://127.0.0.1:8000")

        unsubscribe_url = f"{app_url}/static/unsubscribe.html?token={unsubscribe_token}"
        subject = f"🔔 Velai (வேலை) Job Alerts: {len(jobs)} matches for '{role}'"

        html_content = EmailService._build_html_template(
            role=role,
            jobs=jobs,
            unsubscribe_url=unsubscribe_url
        )

        # Strategy 1: Free Brevo API if key is present
        if api_key:
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    res = await client.post(
                        "https://api.brevo.com/v3/smtp/email",
                        headers={
                            "api-key": api_key,
                            "Content-Type": "application/json"
                        },
                        json={
                            "sender": {"email": from_email, "name": "Velai"},
                            "to": [{"email": to_email}],
                            "subject": subject,
                            "htmlContent": html_content
                        }
                    )
                    if res.status_code in (200, 201, 202):
                        msg = f"Email delivered via Brevo API to {to_email}"
                        logger.info(f"✅ {msg}")
                        return True, msg
            except Exception as e:
                logger.error(f"Brevo API error: {e}")

        # Strategy 2: Free SMTP Delivery (Gmail / Outlook)
        if smtp_username and smtp_password:
            try:
                msg = MIMEMultipart("alternative")
                msg["Subject"] = subject
                msg["From"] = from_email
                msg["To"] = to_email

                part = MIMEText(html_content, "html")
                msg.attach(part)

                with smtplib.SMTP(smtp_server, smtp_port, timeout=12) as server:
                    server.starttls()
                    server.login(smtp_username, smtp_password)
                    server.sendmail(from_email, to_email, msg.as_string())

                msg_str = f"Real Email delivered directly to inbox: {to_email} via {smtp_server}"
                logger.info(f"✅ {msg_str}")
                return True, msg_str

            except Exception as e:
                err_msg = f"SMTP Delivery Failed: {str(e)}"
                logger.error(f"❌ {err_msg}")
                return False, err_msg

        # Fallback guidance if no credentials saved
        err_guidance = (
            "SMTP Configuration Missing: To receive real emails in your inbox, click the '⚙️ Settings' button "
            "in the top header of the web page and enter your Gmail address & Google App Password (or Brevo API Key)."
        )
        logger.warning(f"⚠️ {err_guidance}")
        return False, err_guidance

    @staticmethod
    def _build_html_template(role: str, jobs: List[JobPost], unsubscribe_url: str) -> str:
        job_rows = ""
        for job in jobs[:5]:
            job_rows += f"""
            <div style="background-color: #FFFFFF; border: 1px solid rgba(0,0,0,0.08); border-radius: 12px; padding: 16px; margin-bottom: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.03);">
                <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                    <h3 style="margin: 0 0 6px 0; color: #18181B; font-size: 16px; font-family: sans-serif;">{job.title}</h3>
                    <span style="background-color: #FDEBE7; color: #E05638; padding: 3px 10px; border-radius: 12px; font-size: 11px; font-weight: 700; font-family: sans-serif;">{job.source}</span>
                </div>
                <div style="color: #71717A; font-size: 14px; font-weight: 600; margin-bottom: 8px; font-family: sans-serif;">{job.company} • <span style="color: #A1A1AA; font-weight: normal;">{job.location}</span></div>
                <div style="color: #71717A; font-size: 12px; margin-bottom: 12px; font-family: sans-serif;">💰 {job.salary} | 💼 {job.experience_required}</div>
                <a href="{job.job_url}" target="_blank" style="display: inline-block; background: #E05638; color: #ffffff; text-decoration: none; padding: 8px 16px; border-radius: 18px; font-size: 13px; font-weight: 600; font-family: sans-serif;">View Job on Velai →</a>
            </div>
            """

        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>New Job Alert - Velai (வேலை)</title>
        </head>
        <body style="background-color: #F4F3EF; color: #18181B; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; padding: 24px;">
            <div style="max-width: 600px; margin: 0 auto; background-color: #FFFFFF; border: 1px solid rgba(0,0,0,0.08); border-radius: 18px; padding: 24px; box-shadow: 0 4px 20px rgba(0,0,0,0.04);">
                <div style="text-align: center; padding-bottom: 20px; border-bottom: 1px solid rgba(0,0,0,0.08);">
                    <h2 style="margin: 0; color: #18181B; font-size: 22px;">Velai <span style="color: #E05638;">(வேலை)</span> Alert</h2>
                    <p style="color: #71717A; font-size: 14px; margin-top: 6px;">New job listings matching your role interest: <strong>"{role}"</strong></p>
                </div>

                <div style="padding: 20px 0;">
                    {job_rows}
                </div>

                <div style="text-align: center; border-top: 1px solid rgba(0,0,0,0.08); padding-top: 20px; color: #A1A1AA; font-size: 12px;">
                    <p style="margin-bottom: 8px;">You received this automated notification because you subscribed to job alerts on Velai.</p>
                    <p><a href="{unsubscribe_url}" style="color: #E05638; text-decoration: underline;">Unsubscribe from these job alerts</a></p>
                </div>
            </div>
        </body>
        </html>
        """
