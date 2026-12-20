"""Tests del entry point main.py."""

import main


def test_main_delegates_to_orchestrator(monkeypatch):
    called = []
    monkeypatch.setattr(main.orchestrator, "main", lambda: called.append(True))
    main.main()
    assert called == [True]


def test_main_reexports_checkpoint_helpers():
    assert main.load_checkpoint is main.orchestrator.load_checkpoint
    assert main.save_checkpoint is main.orchestrator.save_checkpoint
    assert main.reset_for_new_run is main.orchestrator.reset_for_new_run
    assert set(main.__all__) == {
        "load_checkpoint",
        "main",
        "reset_for_new_run",
        "save_checkpoint",
    }
