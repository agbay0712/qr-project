from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils import timezone


class UserManager(BaseUserManager):

    def create_user(self, username, email, password=None):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(username=username, email=email)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, email, password):
        user = self.create_user(username, email, password)
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        user.save(using=self._db)
        return user


class User(AbstractBaseUser, PermissionsMixin):

    username      = models.CharField(max_length=150, unique=True)
    email         = models.EmailField(unique=True)
    is_active     = models.BooleanField(default=False)
    is_staff      = models.BooleanField(default=False)
    date_joined   = models.DateTimeField(auto_now_add=True)
    otp_code      = models.CharField(max_length=6, blank=True, null=True)
    otp_created_at= models.DateTimeField(blank=True, null=True)
    is_verified   = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD  = "username"
    REQUIRED_FIELDS = ["email"]

    def __str__(self):
        return self.username


class QRCode(models.Model):
    user       = models.ForeignKey(User, on_delete=models.CASCADE)
    qr_type    = models.CharField(max_length=50)
    qr_json    = models.JSONField()
    qr_image   = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.user.username} - {self.created_at}"


# ══════════════════════════════════════════════
#  AUDIT TRAIL
# ══════════════════════════════════════════════

class AuditCategory(models.TextChoices):
    """
    Broad grouping of audit events.
    Regular users only see QR_CODE events on their own trail.
    Admins/superusers see everything.
    """
    AUTH   = "auth",   "Authentication"
    QR     = "qr",     "QR Code"
    ADMIN  = "admin",  "Admin Action"


class AuditSeverity(models.TextChoices):
    INFO    = "info",    "Info"
    WARNING = "warning", "Warning"
    ERROR   = "error",   "Error"


class AuditLog(models.Model):
    """
    One row per auditable event.

    - user        : who performed the action (null = anonymous / system)
    - actor_label : snapshot of username at time of event (survives user deletion)
    - category    : AUTH | QR | ADMIN
    - action      : short machine-readable slug, e.g. "qr.created"
    - description : human-readable sentence
    - severity    : info / warning / error
    - ip_address  : client IP at time of event
    - extra       : free-form JSON for any extra context (e.g. qr_type, target_user)
    - timestamp   : when it happened
    """

    user        = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="audit_logs"
    )
    actor_label = models.CharField(max_length=150, blank=True)   # snapshot
    category    = models.CharField(max_length=20, choices=AuditCategory.choices)
    action      = models.CharField(max_length=80)                # e.g. "qr.created"
    description = models.TextField()
    severity    = models.CharField(
        max_length=10,
        choices=AuditSeverity.choices,
        default=AuditSeverity.INFO
    )
    ip_address  = models.GenericIPAddressField(null=True, blank=True)
    extra       = models.JSONField(default=dict, blank=True)     # any extra context
    timestamp   = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-timestamp"]
        indexes  = [
            models.Index(fields=["user", "-timestamp"]),
            models.Index(fields=["category", "-timestamp"]),
            models.Index(fields=["action"]),
        ]

    def __str__(self):
        return f"[{self.timestamp:%Y-%m-%d %H:%M}] {self.actor_label} — {self.action}"
    
    