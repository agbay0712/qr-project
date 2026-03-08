from django.contrib import admin
from .models import User, QRCode, AuditLog

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("username", "email", "is_active", "is_staff", "date_joined")
    search_fields = ("username", "email")
    list_filter = ("is_active", "is_staff")
    
@admin.register(QRCode)
class QRCodeAdmin(admin.ModelAdmin):
    list_display = ("user", "qr_type", "created_at")
    search_fields = ("user__username", "qr_type")
    list_filter = ("qr_type", "created_at")

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "actor_label", "category", "action", "severity")
    search_fields = ("actor_label", "category", "action", "description")
    list_filter = ("category", "severity", "timestamp")