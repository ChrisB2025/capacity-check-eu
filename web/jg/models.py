"""Stored Job Guarantee runs: the system of record for the section's figures.

Mirrors ``results.Run`` and ``results.ResultRow`` without the capacity
check's composition: one ``JGRow`` per row of each engine table, exactly as
the engine produced it.
"""

from django.db import models


class JGRun(models.Model):
    run_id = models.CharField(max_length=12, unique=True)
    created = models.DateTimeField()
    params = models.JSONField()
    manifest = models.JSONField()
    provisional = models.BooleanField()
    user_defined = models.BooleanField(default=False)
    editions = models.ManyToManyField("results.DataEdition")
    seconds = models.FloatField(null=True, blank=True)

    class Meta:
        ordering = ["-created"]
        verbose_name = "Job Guarantee run"

    def __str__(self):
        return self.run_id


class JGRow(models.Model):
    run = models.ForeignKey(JGRun, on_delete=models.CASCADE, related_name="rows")
    table = models.CharField(max_length=40)
    position = models.IntegerField()
    country = models.CharField(max_length=12, blank=True)
    data = models.JSONField()

    class Meta:
        ordering = ["position"]
        indexes = [models.Index(fields=["run", "table", "country"])]
