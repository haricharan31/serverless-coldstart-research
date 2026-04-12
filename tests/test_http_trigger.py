"""
tests/test_http_trigger.py
Unit tests for HTTPTrigger.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from controller.http_trigger import HTTPTrigger


def test_ping_count_starts_at_zero():
    ht = HTTPTrigger("SIMULATION")
    assert ht.get_ping_count() == 0


def test_single_keepalive_increments_count():
    ht = HTTPTrigger("SIMULATION")
    ht.send_keepalive()
    assert ht.get_ping_count() == 1


def test_multiple_keepalives_accumulate():
    ht = HTTPTrigger("SIMULATION")
    for _ in range(10):
        ht.send_keepalive()
    assert ht.get_ping_count() == 10


def test_simulation_mode_no_network_call():
    # SIMULATION endpoint must not raise even with no network; count must increment
    ht = HTTPTrigger("SIMULATION")
    ht.send_keepalive()
    ht.send_keepalive()
    assert ht.get_ping_count() == 2


def test_each_call_increments_by_exactly_one():
    ht = HTTPTrigger("SIMULATION")
    for expected in range(1, 6):
        ht.send_keepalive()
        assert ht.get_ping_count() == expected
