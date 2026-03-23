# backend/tests/test_scheduler.py
from app.scheduler import get_scheduler_status, start_scheduler

def test_get_scheduler_status_before_start():
    # Should return structure even if scheduler not started
    status = get_scheduler_status()
    assert "morning" in status
    assert "evening" in status
    assert "last" in status["morning"]
    assert "next_run" in status["morning"]
