from django.urls import path
import qumail.views as vi

urlpatterns = [
    path("get-public-key/", vi.getUserPublicKey),
    path("post-email/", vi.postEmail),
    path("register-user/", vi.registerUser),
    path("check-uniqueness/", vi.checkForUniqueness),
    path("get-inbox/", vi.returnInbox),
    path("clear-inbox/", vi.clearInbox),
]
