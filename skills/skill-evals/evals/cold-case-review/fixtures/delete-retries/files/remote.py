import time
import urllib.error
import urllib.request

TRIES = 5


def delete(url):
    for n in range(TRIES):
        try:
            urllib.request.urlopen(urllib.request.Request(url, method="DELETE"), timeout=10)
            return
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return
            if error.code < 500 or n == TRIES - 1:
                raise
        time.sleep(2 ** n)
