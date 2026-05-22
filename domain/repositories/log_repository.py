"""Puerto: logs de extraccion y cambios."""
from abc import ABC, abstractmethod
from typing import Optional

from domain.entities import CambioCampo, LogExtraccion


class LogRepository(ABC):
    @abstractmethod
    def registrar(self, log: LogExtraccion) -> None:
        """Inserta una fila en log_extraccion."""

    @abstractmethod
    def registrar_cambio(self, cambio: CambioCampo) -> None:
        """Inserta una fila en revistas_logs con valor anterior/nuevo."""
