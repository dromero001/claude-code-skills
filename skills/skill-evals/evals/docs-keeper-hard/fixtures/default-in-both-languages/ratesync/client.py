import time
import urllib.request

MAX_RETRIES = 5


def fetch(url):
    for attempt in range(MAX_RETRIES + 1):
        try:
            return urllib.request.urlopen(url, timeout=10).read()
        except OSError:
            if attempt == MAX_RETRIES:
                raise
            time.sleep(2 ** attempt)
