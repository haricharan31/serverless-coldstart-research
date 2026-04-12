"""
controller/http_trigger.py
Sends HTTP keepalive pings to a serverless endpoint.
"""
import urllib.request


class HTTPTrigger:
    def __init__(self, endpoint_url):
        self.endpoint_url = endpoint_url
        self._ping_count = 0

    def send_keepalive(self):
        if self.endpoint_url != "SIMULATION":
            try:
                urllib.request.urlopen(self.endpoint_url, timeout=5)
            except Exception:
                pass
        self._ping_count += 1

    def get_ping_count(self):
        return self._ping_count
