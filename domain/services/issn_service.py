"""Servicio de dominio para normalizar y comparar ISSNs."""
from domain.value_objects import IssnNormalizado


class IssnNormalizer:
    @staticmethod
    def normalize(raw: str) -> IssnNormalizado:
        return IssnNormalizado.parse(raw)
