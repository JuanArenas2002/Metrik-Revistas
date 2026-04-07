import re
from dataclasses import dataclass

@dataclass(frozen=True)
class ISSN:
    value: str

    def __post_init__(self):
        if not self._is_valid(self.value):
            raise ValueError(f"Invalid ISSN format: {self.value}")

    @staticmethod
    def _is_valid(value: str) -> bool:
        pattern = r"^\d{4}-\d{3}[\dX]$"
        return bool(re.match(pattern, value))

    def __str__(self) -> str:
        return self.value
