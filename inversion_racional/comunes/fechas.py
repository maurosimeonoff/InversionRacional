"""Normalización pura de fechas compartida por las fuentes."""

import pandas as pd


def iso(valor):
    """Convierte una fecha reconocible a AAAA-MM-DD; devuelve None si es inválida."""
    fecha = pd.to_datetime(str(valor).strip()[:30], errors="coerce")
    return None if pd.isna(fecha) else fecha.strftime("%Y-%m-%d")
