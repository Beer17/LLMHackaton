#!/usr/bin/env python3
"""
NightShift-SecOps Guard — Loop principal controlado por OMEGA.

El pipeline real vive en :mod:`orchestrator`; este módulo conserva el punto de
entrada histórico ``python main.py`` y reexporta los helpers de checkpoint que
usa el resto del proyecto.

Uso:
    python main.py --run-id ns-2026-12-20-01 --min-hours 6 --unattended
"""

import orchestrator
from orchestrator import load_checkpoint, reset_for_new_run, save_checkpoint

__all__ = ["load_checkpoint", "main", "reset_for_new_run", "save_checkpoint"]


def main() -> None:
    """Ejecuta el pipeline supervisado por Omega."""
    orchestrator.main()


if __name__ == "__main__":  # pragma: no cover
    main()
