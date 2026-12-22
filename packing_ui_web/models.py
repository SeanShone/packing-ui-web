from dataclasses import dataclass, field
from typing import List


@dataclass
class Part:
    id: str
    w: float
    h: float
    x: float = 0.0
    y: float = 0.0
    rotation: int = 0

    def pack_w(self) -> float:
        return self.h if self.rotation == 90 else self.w

    def pack_h(self) -> float:
        return self.w if self.rotation == 90 else self.h


@dataclass
class Batch:
    name: str
    plate_w: float = 500.0
    plate_h: float = 500.0
    plates: List[List[Part]] = field(default_factory=list)

    @property
    def plate_count(self) -> int:
        return len(self.plates)

    def add_plate(self):
        self.plates.append([])

    def remove_plate(self, index: int):
        if 0 <= index < len(self.plates):
            return self.plates.pop(index)
        return None

    def all_parts(self) -> List[Part]:
        result = []
        for plate in self.plates:
            result.extend(plate)
        return result