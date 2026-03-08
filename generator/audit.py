# yourapp/audit.py
#
# Drop this file in your app directory.
# Import and call `log_event(...)` from any view, signal, or utility.
#
# Usage examples:
#   from .audit import log_event
#
#   log_event(request, user, "qr.created",    "Created a WiFi QR code",           category="qr",   extra={"qr_type": "wifi"})
#   log_event(request, user, "auth.login",    "User logged in",                   category="auth")
#   log_event(request, user, "auth.failed",   "Failed login attempt",             category="auth",  severity="warning")
#   log_event(request, user, "auth.register", "New account registered",           category="admin", extra={"email": user.email})
#   log_event(request, user, "auth.otp_sent", "OTP sent for password reset",      category="auth")
#   log_event(request, user, "auth.verified", "Email verified via OTP",           category="auth")
#   log_event(request, user, "auth.password_reset", "Password was reset",         category="auth")
#   log_event(request, None, "auth.failed",   "Failed login for unknown user",    category="auth",  severity="warning")

from .models import AuditLog


def get_client_ip(request):
    """Extract real client IP, accounting for proxies."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_event(
    request,
    user,
    action: str,
    description: str,
    category: str = "auth",
    severity: str = "info",
    extra: dict = None,
):
    """
    Create an AuditLog entry.

    Args:
        request     : Django HttpRequest (used to extract IP). Pass None if unavailable.
        user        : User instance who performed the action (or None for anonymous).
        action      : Machine-readable slug like "qr.created" or "auth.login".
        description : Human-readable sentence shown in the UI.
        category    : "auth" | "qr" | "admin"
        severity    : "info" | "warning" | "error"
        extra       : Optional dict with any additional context.
    """
    ip = get_client_ip(request) if request else None

    AuditLog.objects.create(
        user        = user,
        actor_label = user.username if user else "anonymous",
        category    = category,
        action      = action,
        description = description,
        severity    = severity,
        ip_address  = ip,
        extra       = extra or {},
    )