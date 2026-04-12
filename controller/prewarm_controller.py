"""
controller/prewarm_controller.py
Orchestrates TrafficMonitor, DecisionEngine, and HTTPTrigger
to proactively keep serverless containers warm.
"""
from controller.traffic_monitor import TrafficMonitor
from controller.decision_engine import DecisionEngine
from controller.http_trigger import HTTPTrigger


class PrewarmController:
    def __init__(self, endpoint_url, expiration_threshold, safety_factor=0.8):
        self.traffic_monitor = TrafficMonitor()
        self.decision_engine = DecisionEngine(expiration_threshold, safety_factor)
        self.http_trigger = HTTPTrigger(endpoint_url)

    def process_invocation(self, timestamp):
        self.traffic_monitor.record_invocation(timestamp)
        current_iat = self.traffic_monitor.get_current_iat()
        if self.decision_engine.should_send_ping(current_iat):
            self.http_trigger.send_keepalive()

    def get_ping_count(self):
        return self.http_trigger.get_ping_count()

    def get_average_iat(self):
        return self.traffic_monitor.get_average_iat()
