import random
import base64
import json

from django.contrib.auth.decorators import login_required
from io import BytesIO
from PIL import Image
from django.core.files.storage import default_storage
from datetime import timedelta

import qrcode

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.core.mail import send_mail
from django.utils import timezone
import urllib

from .models import User, QRCode, AuditLog
from .audit import log_event                      # ← make sure audit.py is in your app folder

from pyzbar.pyzbar import decode
from PIL import Image

from django.http import JsonResponse
from django.views.decorators.http import require_POST


# ==========================
# Home View
# ==========================
@login_required
def home(request):
    return render(request, "index.html")


# ==========================
# QR Type Selection
# ==========================
@login_required
def select_qr_type(request):
    return render(request, "generator/forms/qr_type.html")


# ==========================
# QR Generator
# ==========================
@login_required
def create_qr(request, qr_type):

    qr_image = None

    if request.method == "POST":

        logo     = request.FILES.get("logo")
        fg_color = request.POST.get("fg_color", "#000000").strip() or "#000000"
        bg_color = request.POST.get("bg_color", "#ffffff").strip() or "#ffffff"
        formatted_data = ""
        qr_data = {}

        # TEXT
        if qr_type == "text":
            text = request.POST.get("text", "").strip()
            formatted_data = text
            qr_data = {"text": text}

        # URL
        elif qr_type == "url":
            url = request.POST.get("url", "").strip()
            formatted_data = url
            qr_data = {"url": url}

        # EMAIL
        elif qr_type == "email":
            email   = request.POST.get("email", "")
            subject = urllib.parse.quote(request.POST.get("subject", ""))
            message = urllib.parse.quote(request.POST.get("message", ""))
            formatted_data = f"mailto:{email}?subject={subject}&body={message}"
            qr_data = {"email": email, "subject": subject, "message": message}

        # WIFI
        elif qr_type == "wifi":
            ssid     = request.POST.get("ssid", "").strip()
            password = request.POST.get("password", "")
            security = request.POST.get("security", "WPA")
            formatted_data = f"WIFI:T:{security};S:{ssid};P:{password};;"
            qr_data = {"ssid": ssid, "password": password, "security": security}

        # PERSONAL INFO (vCard)
        elif qr_type == "personal_info":
            name    = request.POST.get("name", "").strip()
            phone   = request.POST.get("phone", "").strip()
            email   = request.POST.get("email", "").strip()
            company = request.POST.get("company", "").strip()
            website = request.POST.get("website", "").strip()
            address = request.POST.get("address", "").strip()
            note    = request.POST.get("note", "").strip()

            vcard_lines = ["BEGIN:VCARD", "VERSION:3.0", f"FN:{name}"]
            if company: vcard_lines.append(f"ORG:{company}")
            if phone:   vcard_lines.append(f"TEL:{phone}")
            if email:   vcard_lines.append(f"EMAIL:{email}")
            if website: vcard_lines.append(f"URL:{website}")
            if address: vcard_lines.append(f"ADR:;;{address};;;;")
            if note:    vcard_lines.append(f"NOTE:{note}")
            vcard_lines.append("END:VCARD")
            formatted_data = "\n".join(vcard_lines)

            qr_data = {
                "name": name, "phone": phone, "email": email,
                "company": company, "website": website,
                "address": address, "note": note,
            }

        # Generate QR image with user-chosen colors
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=10,
            border=4,
        )
        qr.add_data(formatted_data)
        qr.make(fit=True)
        img = qr.make_image(fill_color=fg_color, back_color=bg_color).convert("RGBA")

        # Overlay logo
        if logo:
            logo_image = Image.open(logo).convert("RGBA")
            qr_width, qr_height = img.size
            logo_size  = qr_width // 4
            logo_image = logo_image.resize((logo_size, logo_size))
            pos = ((qr_width - logo_size) // 2, (qr_height - logo_size) // 2)
            img.paste(logo_image, pos, mask=logo_image)
            qr_data["has_logo"] = True
        else:
            qr_data["has_logo"] = False

        qr_data["fg_color"] = fg_color
        qr_data["bg_color"] = bg_color

        # Encode to base64
        buffer  = BytesIO()
        img.save(buffer, format="PNG")
        img_str = base64.b64encode(buffer.getvalue()).decode()
        qr_image = f"data:image/png;base64,{img_str}"

        # Save to DB
        QRCode.objects.create(
            user=request.user,
            qr_type=qr_type,
            qr_json=qr_data,
            qr_image=qr_image
        )

        # ── AUDIT ──
        log_event(
            request, request.user,
            action="qr.created",
            description=f"Created a {qr_type.replace('_', ' ')} QR code",
            category="qr",
            extra={"qr_type": qr_type, "has_logo": qr_data.get("has_logo", False)},
        )

    return render(
        request,
        f"generator/forms/{qr_type}.html",
        {"qr_image": qr_image, "qr_type": qr_type}
    )


# ==========================
# Login View
# ==========================
def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user     = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)

            # ── AUDIT ──
            log_event(
                request, user,
                action="auth.login",
                description=f"User '{user.username}' logged in successfully",
                category="auth",
            )

            return redirect("home")

        else:
            # ── AUDIT — failed attempt ──
            log_event(
                request, None,
                action="auth.login_failed",
                description=f"Failed login attempt for username '{username}'",
                category="auth",
                severity="warning",
                extra={"attempted_username": username},
            )

            # ── Pass error to template ──            ← this was missing
            return render(request, "login/login.html", {
                "error": "Incorrect username or password. Please try again."
            })

    return render(request, "login/login.html")

# ==========================
# OTP Generator
# ==========================
def generate_otp():
    return str(random.randint(100000, 999999))


# ==========================
# Registration View
# ==========================
def register_view(request):

    if request.method == "POST":

        username = request.POST.get("username")
        email    = request.POST.get("email")
        password = request.POST.get("password")

        if User.objects.filter(email=email).exists():
            return render(request, "login/register.html", {"error": "Email already exists"})

        otp  = generate_otp()
        user = User.objects.create_user(username=username, email=email, password=password)
        user.is_active      = False
        user.is_verified    = False
        user.otp_code       = otp
        user.otp_created_at = timezone.now()
        user.save()

        send_mail(
            subject="QR Project OTP Verification",
            message=f"Your OTP is {otp}",
            from_email="you663319@gmail.com",
            recipient_list=[email],
            fail_silently=False
        )

        # ── AUDIT ──
        log_event(
            request, user,
            action="auth.register",
            description=f"New account registered — username '{username}', email '{email}'",
            category="admin",
            extra={"email": email},
        )

        return redirect("verify_otp")

    return render(request, "login/register.html")


# ==========================
# OTP Verification View
# ==========================
def verify_otp(request):

    if request.method == "POST":

        otp_input = request.POST.get("otp")
        user      = User.objects.filter(otp_code=otp_input, is_verified=False).first()

        if not user:
            return render(request, "login/verify_otp.html", {"error": "Invalid OTP"})

        if user.otp_created_at:
            if timezone.now() > user.otp_created_at + timedelta(minutes=5):

                # ── AUDIT ──
                log_event(
                    request, user,
                    action="auth.otp_expired",
                    description=f"OTP expired during email verification for '{user.username}'",
                    category="auth",
                    severity="warning",
                )

                return render(request, "login/verify_otp.html", {"error": "OTP expired"})

        user.is_active   = True
        user.is_verified = True
        user.otp_code    = None
        user.save()

        # ── AUDIT ──
        log_event(
            request, user,
            action="auth.verified",
            description=f"Email verified successfully for '{user.username}'",
            category="auth",
        )

        return redirect("login")

    return render(request, "login/verify_otp.html")


# ==========================
# Forgot Password - Request OTP
# ==========================
def forgot_password(request):

    if request.method == "POST":

        email = request.POST.get("email")
        user  = User.objects.filter(email=email).first()

        if not user:

            # ── AUDIT ──
            log_event(
                request, None,
                action="auth.forgot_password_failed",
                description=f"Password reset attempted for unregistered email '{email}'",
                category="auth",
                severity="warning",
                extra={"attempted_email": email},
            )

            return render(request, "login/forgot_password.html", {"error": "Email not registered"})

        otp = generate_otp()
        user.otp_code       = otp
        user.otp_created_at = timezone.now()
        user.save()

        send_mail(
            subject="QR Project Password Reset OTP",
            message=f"Your password reset OTP is {otp}",
            from_email="you663319@gmail.com",
            recipient_list=[email],
            fail_silently=False
        )

        # ── AUDIT ──
        log_event(
            request, user,
            action="auth.otp_sent",
            description=f"Password reset OTP sent to '{user.username}' ({email})",
            category="auth",
        )

        return redirect("reset_password")

    return render(request, "login/forgot_password.html")


# ==========================
# Reset Password
# ==========================
def reset_password(request):

    if request.method == "POST":

        otp_input    = request.POST.get("otp")
        new_password = request.POST.get("password")
        user         = User.objects.filter(otp_code=otp_input).first()

        if not user:
            return render(request, "login/reset_password.html", {"error": "Invalid OTP"})

        if user.otp_created_at:
            if timezone.now() > user.otp_created_at + timedelta(minutes=5):

                # ── AUDIT ──
                log_event(
                    request, user,
                    action="auth.otp_expired",
                    description=f"Password reset OTP expired for '{user.username}'",
                    category="auth",
                    severity="warning",
                )

                return render(request, "login/reset_password.html", {"error": "OTP expired"})

        user.set_password(new_password)
        user.otp_code = None
        user.save()

        # ── AUDIT ──
        log_event(
            request, user,
            action="auth.password_reset",
            description=f"Password successfully reset for '{user.username}'",
            category="auth",
        )

        return redirect("login")

    return render(request, "login/reset_password.html")


# ==========================
# QR Code Scanning View
# ==========================
@login_required
def scan_qr(request):
    return render(request, "scanner/scan_qr.html")

@login_required
def scan_result(request):
    result         = None
    error          = None
    uploaded_image = None
    source         = None   # "camera" or "upload" — used in template

    if request.method == "POST":

        # ── Path 1: camera scan sends decoded text directly ──
        decoded_text = request.POST.get("decoded_text", "").strip()

        if decoded_text:
            result = decoded_text
            source = "camera"

            # ── AUDIT ──
            log_event(
                request,
                request.user if request.user.is_authenticated else None,
                action="qr.scanned",
                description="QR code scanned via camera",
                category="qr",
            )

        # ── Path 2: image upload — decode server-side with pyzbar ──
        else:
            image_file = request.FILES.get("qr_image")

            if not image_file:
                error = "Please upload an image."
            else:
                try:
                    buffer = BytesIO()
                    img    = Image.open(image_file)
                    img.save(buffer, format=img.format or "PNG")
                    buffer.seek(0)
                    mime           = image_file.content_type or "image/png"
                    uploaded_image = "data:{};base64,{}".format(
                        mime,
                        base64.b64encode(buffer.read()).decode("utf-8"),
                    )

                    buffer.seek(0)
                    decoded_objects = decode(Image.open(buffer))

                    if decoded_objects:
                        result = decoded_objects[0].data.decode("utf-8")
                        source = "upload"

                        # ── AUDIT ──
                        log_event(
                            request,
                            request.user if request.user.is_authenticated else None,
                            action="qr.scanned",
                            description="QR code scanned via image upload",
                            category="qr",
                        )

                    else:
                        error = "No QR code found in image."
                except Exception:
                    error = "Invalid image file."

    return render(
        request,
        "scanner/scan_result.html",
        {"result": result, "error": error, "uploaded_image": uploaded_image, "source": source}
    )


# ==========================
# QR Preview — unified AJAX endpoint
# Replaces qr_preview_text, qr_preview_wifi, qr_preview_personal
# URL: path('qr/preview/', views.qr_preview, name='qr_preview')
# ==========================
@login_required
@require_POST
def qr_preview(request):
    """
    Single AJAX endpoint for all QR live preview types.
    Accepts qr_type + type-specific fields + fg_color + bg_color + logo.
    Returns {"qr_image": "data:image/png;base64,..."}
    """
    qr_type  = request.POST.get("qr_type", "text").strip()
    fg_color = request.POST.get("fg_color", "#000000").strip() or "#000000"
    bg_color = request.POST.get("bg_color", "#ffffff").strip() or "#ffffff"
    logo     = request.FILES.get("logo")

    # ── Build data string per type ──

    if qr_type == "wifi":
        ssid     = request.POST.get("ssid", "").strip()
        password = request.POST.get("password", "")
        security = request.POST.get("security", "WPA")
        if not ssid:
            return JsonResponse({"qr_image": None})
        formatted_data = f"WIFI:T:{security};S:{ssid};P:{password};;"

    elif qr_type == "personal_info":
        name    = request.POST.get("name", "").strip()
        phone   = request.POST.get("phone", "").strip()
        email   = request.POST.get("email", "").strip()
        company = request.POST.get("company", "").strip()
        website = request.POST.get("website", "").strip()
        address = request.POST.get("address", "").strip()
        note    = request.POST.get("note", "").strip()

        if not name:
            return JsonResponse({"qr_image": None})

        # vCard 3.0 — no photo (photos make QR data too large to encode)
        vcard_lines = ["BEGIN:VCARD", "VERSION:3.0", f"FN:{name}"]
        if company: vcard_lines.append(f"ORG:{company}")
        if phone:   vcard_lines.append(f"TEL:{phone}")
        if email:   vcard_lines.append(f"EMAIL:{email}")
        if website: vcard_lines.append(f"URL:{website}")
        if address: vcard_lines.append(f"ADR:;;{address};;;;")
        if note:    vcard_lines.append(f"NOTE:{note}")
        vcard_lines.append("END:VCARD")
        formatted_data = "\n".join(vcard_lines)

    else:
        # text / url / email / fallback
        text = request.POST.get("text", "").strip()
        if not text:
            return JsonResponse({"qr_image": None})
        formatted_data = text

    # ── Generate QR ──
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(formatted_data)
    qr.make(fit=True)

    img = qr.make_image(fill_color=fg_color, back_color=bg_color).convert("RGBA")

    # ── Overlay logo ──
    if logo:
        logo_image = Image.open(logo).convert("RGBA")
        qr_width, qr_height = img.size
        logo_size  = qr_width // 4
        logo_image = logo_image.resize((logo_size, logo_size), Image.LANCZOS)
        pos = ((qr_width - logo_size) // 2, (qr_height - logo_size) // 2)
        img.paste(logo_image, pos, mask=logo_image)

    # ── Encode ──
    buffer  = BytesIO()
    img.save(buffer, format="PNG")
    img_str = base64.b64encode(buffer.getvalue()).decode()

    return JsonResponse({"qr_image": f"data:image/png;base64,{img_str}"})


# ==========================
# Audit Trail View
# ==========================
@login_required
def audit_trail(request):
    """
    Regular users  → only their own QR code events.
    Staff/superuser → all events with category, severity, and search filters.
    """
    user = request.user

    if user.is_staff or user.is_superuser:
        logs = AuditLog.objects.select_related("user").all()

        category = request.GET.get("category", "")
        severity = request.GET.get("severity", "")
        search   = request.GET.get("search", "")

        if category:
            logs = logs.filter(category=category)
        if severity:
            logs = logs.filter(severity=severity)
        if search:
            logs = (
                logs.filter(description__icontains=search) |
                logs.filter(actor_label__icontains=search)
            )

        logs = logs[:500]
        is_admin_view = True

    else:
        logs     = AuditLog.objects.filter(user=user, category="qr").order_by("-timestamp")[:100]
        category = severity = search = ""
        is_admin_view = False

    return render(request, "audit/audit_trail.html", {
        "logs":            logs,
        "is_admin_view":   is_admin_view,
        "category_filter": category,
        "severity_filter": severity,
        "search_query":    search,
    })