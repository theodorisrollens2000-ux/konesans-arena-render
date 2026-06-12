from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('quiz.api_urls')),
    path('kont/konekte/', auth_views.LoginView.as_view(template_name='quiz/login.html'), name='login'),
    path('kont/dekonekte/', auth_views.LogoutView.as_view(next_page='home'), name='logout'),
    path('', include('quiz.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
