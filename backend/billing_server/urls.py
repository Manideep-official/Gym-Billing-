from pathlib import Path
from django.contrib import admin
from django.http import FileResponse, HttpResponse
from django.urls import include, path, re_path

FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / 'frontend' / 'dist'


def serve_spa(request, path_suffix=''):
    if path_suffix:
        asset_path = FRONTEND_DIST / path_suffix
        if asset_path.is_file():
            return FileResponse(open(asset_path, 'rb'))
    index_file = FRONTEND_DIST / 'index.html'
    if index_file.is_file():
        return FileResponse(open(index_file, 'rb'), content_type='text/html')
    return HttpResponse('Cloud Billing API is running. Build frontend to view dashboard.', status=200)


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('billing.urls')),
    re_path(r'^(?P<path_suffix>.*)$', serve_spa),
]
