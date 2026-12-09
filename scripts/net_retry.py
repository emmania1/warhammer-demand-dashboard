"""net_retry.py — import this to make requests.get wait out a dropped connection (Wi-Fi off, Mac asleep) instead of
crashing. Retries every minute for up to 12 hours; the error it finally raises never includes the URL (Keepa keys sit in it)."""
import time, requests

_get = requests.get


def get(*a, **kw):
    for i in range(720):
        try:
            return _get(*a, **kw)
        except (requests.ConnectionError, requests.Timeout):
            if i % 10 == 0:
                print(f"  no connection, retrying every minute ({i} min so far)", flush=True)
            time.sleep(60)
    raise SystemExit("gave up after 12 hours without a connection")


requests.get = get
