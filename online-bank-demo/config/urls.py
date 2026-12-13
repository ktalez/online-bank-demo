from django.urls import path

from pages import views


urlpatterns = [
    path("", views.home, name="home"),
    path("login/", views.vulnerable_login, name="vulnerable_login"),
    path("fixed/login/", views.fixed_login, name="fixed_login"),
    path("logout/", views.logout, name="logout"),
    path("account/<int:customer_id>/", views.vulnerable_account, name="vulnerable_account"),
    path("fixed/account/<int:customer_id>/", views.fixed_account, name="fixed_account"),
    path("transactions/", views.transactions, name="transactions"),
    path("search/", views.vulnerable_search, name="vulnerable_search"),
    path("fixed/search/", views.fixed_search, name="fixed_search"),
    path("transfer/", views.vulnerable_transfer, name="vulnerable_transfer"),
    path("fixed/transfer/", views.fixed_transfer, name="fixed_transfer"),
    path("lab/password-storage/", views.vulnerable_password_storage, name="vulnerable_password_storage"),
    path("fixed/password-storage/", views.fixed_password_storage, name="fixed_password_storage"),
    path("lab/audit/", views.audit_log, name="audit_log"),
]
