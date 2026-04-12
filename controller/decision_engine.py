"""
controller/decision_engine.py
Decides whether to send a keepalive ping based on inter-arrival time.
"""


class DecisionEngine:
    def __init__(self, expiration_threshold, safety_factor=0.8):
        self.expiration_threshold = expiration_threshold
        self.safety_factor = safety_factor

    def should_send_ping(self, current_iat):
        if current_iat is None:
            return False
        return current_iat >= self.expiration_threshold * self.safety_factor
