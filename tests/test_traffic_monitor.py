"""
tests/test_traffic_monitor.py
Unit tests for TrafficMonitor.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from controller.traffic_monitor import TrafficMonitor


def test_single_invocation_returns_none_iat():
    tm = TrafficMonitor()
    tm.record_invocation(1000)
    assert tm.get_current_iat() is None


def test_two_invocations_returns_correct_iat():
    tm = TrafficMonitor()
    tm.record_invocation(1000)
    tm.record_invocation(1720)
    assert tm.get_current_iat() == 720


def test_average_iat_across_multiple_invocations():
    tm = TrafficMonitor()
    # IATs will be: 100, 200, 300  → average = 200
    tm.record_invocation(0)
    tm.record_invocation(100)
    tm.record_invocation(300)
    tm.record_invocation(600)
    assert tm.get_average_iat() == 200.0


def test_timestamps_stored_in_correct_order():
    tm = TrafficMonitor()
    times = [500, 1100, 1800, 2600]
    for t in times:
        tm.record_invocation(t)
    # Internal timestamps must match insertion order
    assert tm._timestamps == times


def test_average_iat_none_with_single_invocation():
    tm = TrafficMonitor()
    tm.record_invocation(42)
    assert tm.get_average_iat() is None


def test_current_iat_updates_with_each_invocation():
    tm = TrafficMonitor()
    tm.record_invocation(0)
    tm.record_invocation(300)
    assert tm.get_current_iat() == 300
    tm.record_invocation(700)
    assert tm.get_current_iat() == 400
