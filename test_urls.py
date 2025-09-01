from django.urls import path, include
from django.http import HttpResponse

def test_view(request):
    return HttpResponse("Test URL works!")

def register_view(request):
    return HttpResponse("Register URL works!")

urlpatterns = [
    path('test/', test_view),
    path('users/register/', register_view),
    path('users/', include('apps.users.urls')),
]