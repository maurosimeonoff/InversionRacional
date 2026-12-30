"""Normalización pura de fechas compartida por las fuentes."""

from datetime import datetime

import pandas as pd


def dmy(valor):
    """Formatea AAAA-MM-DD como dd/mm/aaaa; devuelve s/d para valores ausentes."""
    return "s/d" if not valor else datetime.strptime(valor, "%Y-%m-%d").strftime("%d/%m/%Y")



def iso(valor):
    """Convierte una fecha reconocible a AAAA-MM-DD; devuelve None si es inválida."""
    fecha = pd.to_datetime(str(valor).strip()[:30], errors="coerce")
    return None if pd.isna(fecha) else fecha.strftime("%Y-%m-%d")
