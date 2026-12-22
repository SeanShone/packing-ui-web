from typing import Dict, List, Optional
from models import Batch


class BatchManager:
    def __init__(self):
        self._batches: Dict[str, Batch] = {}
        self._current: Optional[str] = None

    def add_batch(self, batch: Batch) -> bool:
        if batch.name in self._batches:
            return False
        self._batches[batch.name] = batch
        if self._current is None:
            self._current = batch.name
        return True

    def remove_batch(self, name: str):
        self._batches.pop(name, None)
        if self._current == name:
            self._current = next(iter(self._batches), None)

    def get_batch(self, name: str) -> Optional[Batch]:
        return self._batches.get(name)

    def current_batch(self) -> Optional[Batch]:
        return self._batches.get(self._current) if self._current else None

    def set_current(self, name: str) -> bool:
        if name in self._batches:
            self._current = name
            return True
        return False

    def batch_names(self) -> List[str]:
        return list(self._batches.keys())

    def is_empty(self) -> bool:
        return not self._batches