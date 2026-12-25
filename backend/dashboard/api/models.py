from django.db import models


class Siklus(models.Model):
    controller_id = models.CharField(max_length=128)
    session_id = models.CharField(max_length=128)
    turn_id_awal = models.PositiveBigIntegerField()
    mulai = models.DateTimeField()
    selesai = models.DateTimeField(db_index=True)
    durasi_ms = models.PositiveBigIntegerField()
    fase = models.JSONField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('controller_id', 'session_id', 'turn_id_awal'), name='siklus_per_sesi'
            )
        ]
