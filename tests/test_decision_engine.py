"""
tests/test_decision_engine.py
Unit tests for DecisionEngine.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from controller.decision_engine import DecisionEngine


def test_iat_below_threshold_returns_false():
    de = DecisionEngine(expiration_threshold=600, safety_factor=0.8)
    # threshold * safety_factor = 480; 479 < 480
    assert de.should_send_ping(479) is False


def test_iat_equal_to_threshold_times_safety_factor_returns_true():
    de = DecisionEngine(expiration_threshold=600, safety_factor=0.8)
    # exactly 480
    assert de.should_send_ping(480) is True


def test_iat_above_threshold_returns_true():
    de = DecisionEngine(expiration_threshold=600, safety_factor=0.8)
    assert de.should_send_ping(599) is True


def test_none_iat_returns_false():
    de = DecisionEngine(expiration_threshold=600, safety_factor=0.8)
    assert de.should_send_ping(None) is False


def test_different_safety_factor_values():
    # safety_factor=0.5: trigger at 300
    de = DecisionEngine(expiration_threshold=600, safety_factor=0.5)
    assert de.should_send_ping(299) is False
    assert de.should_send_ping(300) is True

    # safety_factor=1.0: trigger at 600
    de2 = DecisionEngine(expiration_threshold=600, safety_factor=1.0)
    assert de2.should_send_ping(599) is False
    assert de2.should_send_ping(600) is True


def test_small_threshold():
    de = DecisionEngine(expiration_threshold=100, safety_factor=0.8)
    # trigger at 80
    assert de.should_send_ping(79) is False
    assert de.should_send_ping(80) is True
    assert de.should_send_ping(100) is True
