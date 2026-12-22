from neuro.core.countdown import Countdown


def test_expires_after_the_duration():
    countdown = Countdown(10)
    countdown.tick(4)
    assert (countdown.elapsed, countdown.remaining, countdown.expired) == (4, 6, False)
    countdown.tick(7)
    assert (countdown.elapsed, countdown.remaining, countdown.expired) == (11, 0, True)


def test_zero_never_expires():
    countdown = Countdown(0)
    countdown.tick(1e6)
    assert countdown.remaining is None
    assert not countdown.expired
