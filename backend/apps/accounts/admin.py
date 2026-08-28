from django.contrib import admin

from .models import MetaConnection, Workspace

admin.site.register(Workspace)
admin.site.register(MetaConnection)
