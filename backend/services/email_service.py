import resend
from config import settings

resend.api_key = settings.resend_api_key


def send_verification_email(to_email: str, name: str, token: str) -> None:
    verify_url = f"{settings.app_url}/verify?token={token}"
    resend.Emails.send({
        "from": settings.email_from,
        "to": [to_email],
        "subject": "Verify your CreateThrough account",
        "html": f"""
            <p>Hi {name},</p>
            <p>Click below to verify your email address:</p>
            <p><a href="{verify_url}">Verify Email</a></p>
            <p>Link expires in 24 hours.</p>
        """,
    })


def send_payment_warning_email(to_email: str, name: str) -> None:
    resend.Emails.send({
        "from": settings.email_from,
        "to": [to_email],
        "subject": "Payment failed — action required",
        "html": f"""
            <p>Hi {name},</p>
            <p>Your CreateThrough subscription payment failed. Please update your payment method
            within 3 days to avoid losing premium access.</p>
            <p><a href="{settings.app_url}/settings?tab=billing">Update Payment Method</a></p>
        """,
    })


def send_password_reset_email(to_email: str, name: str, token: str) -> None:
    reset_url = f"{settings.app_url}/reset-password?token={token}"
    resend.Emails.send({
        "from": settings.email_from,
        "to": [to_email],
        "subject": "Reset your CreateThrough password",
        "html": f"""
            <p>Hi {name},</p>
            <p>Click below to choose a new password:</p>
            <p><a href="{reset_url}">Reset Password</a></p>
            <p>This link expires in 1 hour. If you didn't ask for it, you can ignore
            this email — your password will not change.</p>
        """,
    })
