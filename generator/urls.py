from django.urls import path
from django.contrib.auth import views as auth_views
from . views import (
    
    home,
    create_qr, 
    login_view, 
    register_view, 
    verify_otp,
    forgot_password,
    reset_password,
    scan_result,
    select_qr_type,
    qr_preview,
    audit_trail
)

urlpatterns = [
    path("home/", home, name="home"),
    path("create/", select_qr_type, name="select_qr_type"),
    path("create/<str:qr_type>/", create_qr, name="create_qr"),
    path("login/", login_view, name="login"),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    path("register/", register_view, name="register"),
    path("verify_otp/", verify_otp, name="verify_otp"),
    path("forgot_password/", forgot_password, name="forgot_password"),
    path("reset_password/", reset_password, name="reset_password"),
    path("scan_result/", scan_result, name="scan_result"),
    path('qr/preview/', qr_preview, name='qr_preview'),
    path("audit_trail/", audit_trail, name="audit_trail"),
    
]