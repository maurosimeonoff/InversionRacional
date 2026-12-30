"""Formateadores numéricos puros compartidos por la aplicación."""


def fmt_mil_millones(valor):
    """Formatea importes en dólares en miles de millones, con un decimal."""
    return f"US$ {valor / 1e9:,.1f} mil millones"
