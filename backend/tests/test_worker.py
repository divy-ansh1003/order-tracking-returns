from app.notifications.worker import send_pending


def test_worker_placeholder_sends_nothing_yet():
    assert send_pending() == 0
