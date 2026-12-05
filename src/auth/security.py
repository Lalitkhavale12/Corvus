"""Security utilities: password hashing and JWT."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from jwt import PyJWTError as JWTError
import jwt
import bcrypt
import secrets
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from src.auth.schemas import TokenData
from src.utils.config import load_config


def get_settings() -> dict:
    cfg = load_config()
    return cfg.get("auth", {})


def hash_password(password: str) -> str:
    """Hash a password with bcrypt. Returns the encoded hash string."""
    pwd_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(pwd_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against a bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except ValueError:
        return False


def get_secret_key() -> str:
    """JWT signing key, or a hard failure.

    There is deliberately no baked-in default: a published fallback key
    would let anyone forge tokens against a deployment that forgot to set
    SECRET_KEY. Unset means the process must not serve.
    """
    key = str(get_settings().get("secret_key", "") or "").strip()
    if not key:
        raise RuntimeError(
            "SECRET_KEY is not set: export it before starting the API "
            "(e.g. SECRET_KEY=$(python -c 'import secrets;print(secrets.token_urlsafe(48))'))"
        )
    return key


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    settings = get_settings()
    secret_key = get_secret_key()
    algorithm = settings.get("algorithm", "HS256")
    expire_minutes = int(settings.get("access_token_expire_minutes", 30))

    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=expire_minutes)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, secret_key, algorithm=algorithm)
    return encoded_jwt


def decode_token(token: str) -> TokenData | None:
    settings = get_settings()
    secret_key = get_secret_key()
    algorithm = settings.get("algorithm", "HS256")
    try:
        payload = jwt.decode(token, secret_key, algorithms=[algorithm])
        user_id: int | None = payload.get("sub")
        role: str | None = payload.get("role")
        if user_id is None:
            return None
        return TokenData(user_id=user_id, role=role)
    except JWTError:
        return None


# ---------------------------------------------------------------------------
# Email verification & password reset token functions (Task 1)
# ---------------------------------------------------------------------------

def generate_email_verification_token() -> str:
    """Generate a secure random token for email verification."""
    return secrets.token_urlsafe(32)


def generate_password_reset_token() -> str:
    """Generate a secure random token for password reset."""
    return secrets.token_urlsafe(32)


def generate_email_verification_token_with_expiry() -> tuple[str, datetime]:
    """Generate email verification token with 24-hour expiry."""
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=24)
    return token, expires_at


def generate_password_reset_token_with_expiry() -> tuple[str, datetime]:
    """Generate password reset token with 1-hour expiry."""
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
    return token, expires_at


def send_email(to_email: str, subject: str, body: str) -> bool:
    """Send an email via SMTP. Falls back to logging if SMTP is not configured."""
    cfg = load_config()
    smtp_cfg = cfg.get("smtp", {})

    smtp_host = smtp_cfg.get("host", "")
    smtp_port = int(smtp_cfg.get("port", 587))
    smtp_user = smtp_cfg.get("username", "")
    smtp_password = smtp_cfg.get("password", "")
    smtp_use_tls = smtp_cfg.get("use_tls", True)

    if not smtp_host or not smtp_user:
        # Log the email content for development (no SMTP configured)
        print(f"\n{'='*60}")
        print(f"EMAIL WOULD BE SENT:")
        print(f"To: {to_email}")
        print(f"Subject: {subject}")
        print(f"Body:\n{body}")
        print(f"{'='*60}\n")
        return True  # Pretend success in dev mode

    try:
        msg = MIMEMultipart()
        msg["From"] = smtp_user
        msg["To"] = to_email
        msg["Subject"] = subject

        msg.attach(MIMEText(body, "html"))

        server = smtplib.SMTP(smtp_host, smtp_port)
        if smtp_use_tls:
            server.starttls()
        if smtp_user and smtp_password:
            server.login(smtp_user, smtp_password)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        log.warning(f"Failed to send email to {to_email}: {e}")
        return False


def send_verification_email(to_email: str, token: str) -> bool:
    """Send email verification email."""
    verification_url = f"{load_config().get('app', {}).get('base_url', 'http://localhost:3000')}/verify-email?token={token}"
    body = f"""
    <html>
    <body>
        <h2>Verify Your Email</h2>
        <p>Thank you for registering with Corvus! Please verify your email address by clicking the link below:</p>
        <p><a href="{verification_url}" style="background-color: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Verify Email Address</a></p>
        <p>This link will expire in 24 hours.</p>
        <p>If you did not request this, please ignore this email.</p>
        <p>Best regards,<br>The Corvus Team</p>
    </body>
    </html>
    """
    return send_email(to_email, "Verify Your Email - Corvus", body)


def send_password_reset_email(to_email: str, token: str) -> bool:
    """Send password reset email."""
    reset_url = f"{load_config().get('app', {}).get('base_url', 'http://localhost:3000')}/reset-password?token={token}"
    body = f"""
    <html>
    <body>
        <h2>Password Reset Request</h2>
        <p>You requested a password reset for your Corvus account. Click the link below to reset your password:</p>
        <p><a href="{reset_url}" style="background-color: #dc3545; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Reset Password</a></p>
        <p>This link will expire in 1 hour.</p>
        <p>If you did not request this, please ignore this email.</p>
        <p>Best regards,<br>The Corvus Team</p>
    </body>
    </html>
    """
    return send_email(to_email, "Password Reset - Corvus", body)
