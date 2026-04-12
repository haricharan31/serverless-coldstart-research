"""
controller/traffic_monitor.py
Tracks invocation timestamps and computes inter-arrival times.
"""


class TrafficMonitor:
    def __init__(self):
        self._timestamps = []
        self._iats = []

    def record_invocation(self, timestamp):
        if self._timestamps:
            iat = timestamp - self._timestamps[-1]
            self._iats.append(iat)
        self._timestamps.append(timestamp)

    def get_current_iat(self):
        if len(self._timestamps) < 2:
            return None
        return self._iats[-1]

    def get_average_iat(self):
        if not self._iats:
            return None
        return sum(self._iats) / len(self._iats)
