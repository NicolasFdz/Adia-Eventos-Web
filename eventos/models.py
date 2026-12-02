from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class TipoEvento(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True)
    imagen = models.ImageField(upload_to='tipos_evento/', blank=True, null=True)

    class Meta:
        verbose_name = 'tipo de evento'
        verbose_name_plural = 'tipos de evento'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Paquete(models.Model):
    tipo_evento = models.ForeignKey(
        TipoEvento, on_delete=models.CASCADE, related_name='paquetes'
    )
    nombre = models.CharField(max_length=100)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    capacidad = models.PositiveIntegerField(help_text='Máximo de invitados')
    incluye = models.TextField(blank=True, help_text='Qué incluye el paquete')
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['tipo_evento', 'precio']

    def __str__(self):
        return f'{self.nombre} - {self.tipo_evento} (${self.precio})'


class Promocion(models.Model):
    titulo = models.CharField(max_length=150)
    descripcion = models.TextField(blank=True)
    descuento_porcentaje = models.PositiveIntegerField(
        default=0, help_text='Ejemplo: 10 para 10%'
    )
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    activa = models.BooleanField(default=True)
    paquetes = models.ManyToManyField(
        Paquete, blank=True, related_name='promociones',
        help_text='Déjalo vacío si aplica a todos'
    )

    class Meta:
        verbose_name = 'promoción'
        verbose_name_plural = 'promociones'
        ordering = ['-fecha_inicio']

    def __str__(self):
        return self.titulo

    @property
    def vigente(self):
        hoy = timezone.localdate()
        return self.activa and self.fecha_inicio <= hoy <= self.fecha_fin

    def clean(self):
        if self.fecha_fin < self.fecha_inicio:
            raise ValidationError('La fecha final no puede ser anterior a la inicial.')
        if self.descuento_porcentaje > 100:
            raise ValidationError('El descuento no puede ser mayor a 100%.')


class Cliente(models.Model):
    nombre = models.CharField(max_length=150)
    telefono = models.CharField(max_length=20)
    correo = models.EmailField(blank=True)

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return f'{self.nombre} ({self.telefono})'


class Reservacion(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = 'PENDIENTE', 'Pendiente'
        CONFIRMADA = 'CONFIRMADA', 'Confirmada'
        CANCELADA = 'CANCELADA', 'Cancelada'

    cliente = models.ForeignKey(
        Cliente, on_delete=models.PROTECT, related_name='reservaciones'
    )
    tipo_evento = models.ForeignKey(TipoEvento, on_delete=models.PROTECT)
    paquete = models.ForeignKey(
        Paquete, on_delete=models.PROTECT, null=True, blank=True
    )
    promocion = models.ForeignKey(
        Promocion, on_delete=models.SET_NULL, null=True, blank=True
    )
    fecha = models.DateField()
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    invitados = models.PositiveIntegerField()
    estado = models.CharField(
        max_length=12, choices=Estado.choices, default=Estado.PENDIENTE
    )
    notas = models.TextField(blank=True)
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'reservación'
        verbose_name_plural = 'reservaciones'
        ordering = ['-fecha', 'hora_inicio']

    def __str__(self):
        return f'{self.tipo_evento} - {self.cliente.nombre} ({self.fecha})'

    def clean(self):
        if self.hora_fin and self.hora_inicio and self.hora_fin <= self.hora_inicio:
            raise ValidationError('La hora final debe ser posterior a la inicial.')

        if self.paquete and self.invitados > self.paquete.capacidad:
            raise ValidationError(
                f'El paquete admite máximo {self.paquete.capacidad} invitados.'
            )

        # Evitar empalmes con otras reservaciones activas el mismo día
        if self.estado != self.Estado.CANCELADA and self.fecha:
            empalmes = Reservacion.objects.filter(
                fecha=self.fecha,
                estado__in=[self.Estado.PENDIENTE, self.Estado.CONFIRMADA],
                hora_inicio__lt=self.hora_fin,
                hora_fin__gt=self.hora_inicio,
            ).exclude(pk=self.pk)
            if empalmes.exists():
                raise ValidationError(
                    'Ya existe una reservación en ese horario para esa fecha.'
                )