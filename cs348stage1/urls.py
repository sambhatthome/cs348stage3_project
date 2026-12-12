"""
URL configuration for cs348stage1 project.
"""
from django.contrib import admin
from django.urls import include, path
from django.http import HttpResponse

def hello_world(request):
    return HttpResponse("<h1>Hello World</h1><p>CS348 Stage 1 - Samarth Bhatt</p>")

urlpatterns = [
    path('admin/', admin.site.urls),
    path('hello/', hello_world),
    path('', include('skilog.urls')),
]
