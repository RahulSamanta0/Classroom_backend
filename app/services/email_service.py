import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.core.config import settings

def send_otp_email(target_email: str, otp: str, purpose: str = "reset") -> bool:
    sender_email = settings.SMTP_EMAIL
    sender_password = settings.SMTP_PASSWORD
    smtp_server = settings.SMTP_SERVER
    smtp_port = settings.SMTP_PORT

    if purpose == "register":
        subject = "Remote_Classroom - Registration Verification Code"
        body = f"""
    Hello,

    Thank you for joining Remote_Classroom!
    To complete your registration, please use the following 4-digit verification code:
    
    Verification code: {otp}

    This code will expire in 10 minutes. If you did not request this, please ignore this email.

    Regards,
    Remote_Classroom Team
    """
    else:
        subject = "Remote_Classroom - Password Reset Verification Code"
        body = f"""
    Hello,

    You requested a password reset for your Remote_Classroom account.
    Your 4-digit verification code is: {otp}

    This code will expire in 10 minutes. If you did not request this, please ignore this email.

    Regards,
    Remote_Classroom Team
    """

    message = MIMEMultipart()
    message["From"] = sender_email
    message["To"] = target_email
    message["Subject"] = subject
    message.attach(MIMEText(body, "plain"))

    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(message)
        server.quit()
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        # For development purposes, we still log the OTP
        print(f"DEBUG: OTP for {target_email} is {otp}")
        return False
