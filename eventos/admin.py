from django.contrib import admin
from .models import TipoEvento, Paquete, Promocion, Cliente, Reservacion


@admin.register(TipoEvento)
class TipoEventoAdmin(admin.ModelAdmin):
    list_display = ('nombre',)
    search_fields = ('nombre',)


@admin.register(Paquete)
class PaqueteAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'tipo_evento', 'precio', 'capacidad', 'activo')
    list_filter = ('tipo_evento', 'activo')
    list_editable = ('precio', 'activo')
    search_fields = ('nombre',)


@admin.register(Promocion)
class PromocionAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'descuento_porcentaje', 'fecha_inicio',
                    'fecha_fin', 'activa', 'vigente')
    list_filter = ('activa',)
    filter_horizontal = ('paquetes',)


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'telefono', 'correo')
    search_fields = ('nombre', 'telefono', 'correo')


@admin.register(Reservacion)
class ReservacionAdmin(admin.ModelAdmin):
    list_display = ('cliente', 'tipo_evento', 'fecha', 'hora_inicio',
                    'hora_fin', 'invitados', 'estado')
    list_filter = ('estado', 'tipo_evento', 'fecha')
    search_fields = ('cliente__nombre', 'cliente__telefono')
    date_hierarchy = 'fecha'
    actions = ['confirmar', 'cancelar']

    @admin.action(description='Confirmar reservaciones seleccionadas')
    def confirmar(self, request, queryset):
        queryset.update(estado=Reservacion.Estado.CONFIRMADA)

    @admin.action(description='Cancelar reservaciones seleccionadas')
    def cancelar(self, request, queryset):
        queryset.update(estado=Reservacion.Estado.CANCELADA)