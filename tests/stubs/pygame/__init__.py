# Test-only stub so `import pygame` succeeds for headless --check (pygame is not installable offline here).
class _Any:
    def __getattr__(self, n): return _Any()
    def __call__(self, *a, **k): return _Any()
Surface = Rect = Event = _Any
font = _Any()
