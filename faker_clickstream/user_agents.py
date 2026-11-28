"""
Browser user agents that match the date they are generated for.

Browser versions are calculated from the date: Chrome and Firefox ship a major version roughly every four
weeks, Safari follows Apple's September iOS releases, Android and Samsung Internet follow their usual
cadence. A session dated 2022 gets 2022 browsers and a session dated 2026 gets 2026 browsers. Visitors don't
all run the newest version: some lag a few versions behind, as auto-updates roll out.

Versions are approximations from release cadence, accurate to about one major version.
"""
from __future__ import annotations

import math
import random
from datetime import date, datetime, timezone
from typing import Callable, List, Mapping

# --- version models ----------------------------------------------------------------------------------

# (major, release date) of operating system versions.
_ANDROID = ((11, date(2020, 9, 8)), (12, date(2021, 10, 4)), (13, date(2022, 8, 15)), (14, date(2023, 10, 4)),
            (15, date(2024, 10, 15)), (16, date(2025, 6, 10)))
_IOS = ((14, date(2020, 9, 16)), (15, date(2021, 9, 20)), (16, date(2022, 9, 12)), (17, date(2023, 9, 18)),
        (18, date(2024, 9, 16)), (26, date(2025, 9, 15)), (27, date(2026, 9, 14)))
_LAST_IOS_MINOR = {14: 8, 15: 8, 16: 7, 17: 7, 18: 6}  # final point release of each finished major
_LAST_MAC_SAFARI_MINOR = {14: 1, 15: 6, 16: 6, 17: 6, 18: 6}  # Mac Safari's point releases differ from iOS

# How far behind the newest version visitors are: 0 = newest, 1 = one version behind, …
_LAG_WEIGHTS = (50, 28, 12, 6, 4)


def _day(moment: datetime | date) -> date:
    return moment.date() if isinstance(moment, datetime) else moment


def _days_since(moment: datetime | date, anchor: date) -> int:
    return (_day(moment) - anchor).days


def chrome_major(moment: datetime | date) -> int:
    """Newest stable Chrome at that date (Chrome 100 shipped 2022-03-29, a new major about every 32 days)."""
    return max(80, 100 + math.floor(_days_since(moment, date(2022, 3, 29)) / 31.9))


def firefox_major(moment: datetime | date) -> int:
    """Newest Firefox at that date (Firefox 100 shipped 2022-05-03, every four weeks since)."""
    return max(80, 100 + _days_since(moment, date(2022, 5, 3)) // 28)


def samsung_internet_major(moment: datetime | date) -> int:
    """Newest Samsung Internet at that date (roughly two majors a year; 27 around early 2025)."""
    return max(14, 27 + _days_since(moment, date(2025, 2, 1)) // 180)


def android_major(moment: datetime | date) -> int:
    return max(v for v, released in _ANDROID if released <= _day(moment)) if _day(moment) >= _ANDROID[0][1] else 11


def ios_version(moment: datetime | date) -> tuple[int, int]:
    """Newest (major, minor) iOS at that date: x.0 in September, then a point release every ~7 weeks up to x.6."""
    released = [(v, d) for v, d in _IOS if d <= _day(moment)] or [_IOS[0]]
    major, release_date = released[-1]
    return major, min(6, (_day(moment) - release_date).days // 50)


def _lag(rng: random.Random) -> int:
    return rng.choices(range(len(_LAG_WEIGHTS)), weights=_LAG_WEIGHTS, k=1)[0]


def _visitor_ios(rng: random.Random, moment: datetime | date,
                 last_minor: Mapping[int, int] = _LAST_IOS_MINOR) -> tuple[int, int]:
    """Most visitors run the current iOS major; some stay on the last point release of an older one."""
    major, minor = ios_version(moment)
    majors = [v for v, _ in _IOS]
    behind = rng.choices((0, 1, 2), weights=(65, 30, 5), k=1)[0]
    if behind == 0 or majors.index(major) < behind:
        return major, max(0, minor - rng.choice((0, 0, 1, 2)))
    older = majors[majors.index(major) - behind]
    return older, last_minor.get(older, 6)


def _chrome_token(rng: random.Random, major: int, reduced: bool) -> str:
    """Chrome's version token. Since the "reduced" user agent (2022–2023) the minor parts are zeros."""
    if reduced:
        return f'{major}.0.0.0'
    return f'{major}.0.{4896 + (major - 100) * 61}.{rng.randint(40, 200)}'


# --- user agent builders -----------------------------------------------------------------------------

_OLD_ANDROID_MODELS = ('SM-G991B', 'SM-A525F', 'Pixel 6', 'M2101K6G', 'SM-A127F', 'Pixel 5')
_OLD_ANDROID_TABLETS = ('SM-X200', 'SM-T505', 'SM-T870', 'Lenovo TB-J606F')
# Samsung phones and their launch dates, as Samsung Internet reports the model.
_SAMSUNG_MODELS = (('SM-S901B', date(2022, 2, 25)), ('SM-A536B', date(2022, 3, 24)), ('SM-S911B', date(2023, 2, 17)),
                   ('SM-A546B', date(2023, 3, 24)), ('SM-S921B', date(2024, 1, 31)), ('SM-A556B', date(2024, 3, 20)),
                   ('SM-S931B', date(2025, 2, 7)), ('SM-A566B', date(2025, 3, 19)), ('SM-S938B', date(2025, 2, 7)))


def _android_chrome(rng, moment, mobile=True):
    major = chrome_major(moment) - _lag(rng)
    if major >= 110:  # reduced user agent: fixed "Android 10; K", no device model
        platform = 'Linux; Android 10; K'
    else:
        model = rng.choice(_OLD_ANDROID_MODELS if mobile else _OLD_ANDROID_TABLETS)
        platform = f'Linux; Android {android_major(moment) - rng.choice((0, 1, 2))}; {model}'
    suffix = 'Mobile Safari/537.36' if mobile else 'Safari/537.36'
    return (f'Mozilla/5.0 ({platform}) AppleWebKit/537.36 (KHTML, like Gecko) '
            f'Chrome/{_chrome_token(rng, major, major >= 110)} {suffix}')


def _samsung_internet(rng, moment):
    models = [m for m, launched in _SAMSUNG_MODELS if launched <= _day(moment)] or [_SAMSUNG_MODELS[0][0]]
    major = samsung_internet_major(moment) - min(_lag(rng), 2)
    chromium = chrome_major(moment) - 7 - _lag(rng)  # Samsung Internet runs an older Chromium
    android = android_major(moment) - rng.choice((0, 0, 1))
    return (f'Mozilla/5.0 (Linux; Android {android}; SAMSUNG {rng.choice(models)}) AppleWebKit/537.36 '
            f'(KHTML, like Gecko) SamsungBrowser/{major}.0 Chrome/{chromium}.0.0.0 Mobile Safari/537.36')


def _firefox_android(rng, moment):
    v = firefox_major(moment) - _lag(rng)
    android = android_major(moment) - rng.choice((0, 0, 1, 2))
    return f'Mozilla/5.0 (Android {android}; Mobile; rv:{v}.0) Gecko/{v}.0 Firefox/{v}.0'


def _safari_version(major: int, minor: int) -> str:
    return f'{major}.{minor}'


def _ios_safari(rng, moment):
    major, minor = _visitor_ios(rng, moment)
    # From iOS 26, Safari reports a frozen OS version (18_6) and only the Safari version moves
    os_token = '18_6' if major >= 26 else (f'{major}_{minor}' if minor else f'{major}_0')
    return (f'Mozilla/5.0 (iPhone; CPU iPhone OS {os_token} like Mac OS X) AppleWebKit/605.1.15 '
            f'(KHTML, like Gecko) Version/{_safari_version(major, minor)} Mobile/15E148 Safari/604.1')


def _ios_chrome(rng, moment):
    major, minor = _visitor_ios(rng, moment)
    os_token = '18_6' if major >= 26 else (f'{major}_{minor}' if minor else f'{major}_0')
    chrome = chrome_major(moment) - _lag(rng)
    return (f'Mozilla/5.0 (iPhone; CPU iPhone OS {os_token} like Mac OS X) AppleWebKit/605.1.15 '
            f'(KHTML, like Gecko) CriOS/{_chrome_token(rng, chrome, False)} Mobile/15E148 Safari/604.1')


def _desktop_chrome(platform):
    def build(rng, moment):
        major = chrome_major(moment) - _lag(rng)
        return (f'Mozilla/5.0 ({platform}) AppleWebKit/537.36 (KHTML, like Gecko) '
                f'Chrome/{_chrome_token(rng, major, major >= 107)} Safari/537.36')
    return build


def _windows_edge(rng, moment):
    major = chrome_major(moment) - _lag(rng)
    token = _chrome_token(rng, major, major >= 107)
    return (f'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
            f'Chrome/{token} Safari/537.36 Edg/{token}')


def _desktop_firefox(platform):
    def build(rng, moment):
        v = firefox_major(moment) - _lag(rng)
        return f'Mozilla/5.0 ({platform}; rv:{v}.0) Gecko/20100101 Firefox/{v}.0'
    return build


def _mac_safari(rng, moment):
    # Mac Safari shares iOS's version numbers; macOS always reports 10_15_7
    major, minor = _visitor_ios(rng, moment, _LAST_MAC_SAFARI_MINOR)
    return (f'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) '
            f'Version/{_safari_version(major, minor)} Safari/605.1.15')


def _android_tablet(rng, moment):
    return _android_chrome(rng, moment, mobile=False)


_Builder = Callable[[random.Random, 'datetime | date'], str]

# Browser mix per device type: (builder, share).
_BROWSERS: Mapping[str, tuple[tuple[_Builder, float], ...]] = {
    'mobile': ((_android_chrome, 45), (_ios_safari, 30), (_samsung_internet, 12), (_ios_chrome, 9),
               (_firefox_android, 4)),
    'desktop': ((_desktop_chrome('Windows NT 10.0; Win64; x64'), 45), (_windows_edge, 14),
                (_desktop_chrome('Macintosh; Intel Mac OS X 10_15_7'), 15), (_mac_safari, 12),
                (_desktop_firefox('Windows NT 10.0; Win64; x64'), 7), (_desktop_chrome('X11; Linux x86_64'), 4),
                (_desktop_firefox('Macintosh; Intel Mac OS X 10.15'), 3)),
    # iPad Safari asks for the desktop site and so looks like a Mac
    'tablet': ((_mac_safari, 60), (_android_tablet, 40)),
}

DEFAULT_DEVICE_SHARES = {'mobile': 65, 'desktop': 30, 'tablet': 5}  # % of visitors per device type


def pick_user_agent(rng: random.Random, device_shares: Mapping[str, float] = DEFAULT_DEVICE_SHARES,
                    moment: datetime | date | None = None) -> str:
    """
    Pick a device type by its share of traffic, then a browser on it, with versions current at ``moment``.

    :param moment: The date the user agent should be current for; defaults to today.
    """
    moment = moment or datetime.now(timezone.utc)
    device = rng.choices(list(device_shares), weights=list(device_shares.values()), k=1)[0]
    browsers = _BROWSERS[device]
    build = rng.choices([b for b, _ in browsers], weights=[w for _, w in browsers], k=1)[0]
    return build(rng, moment)


def platform_of(user_agent: str) -> str:
    """Rough platform family, used for brand affinity: 'apple', 'samsung', 'android' or 'other'."""
    if any(marker in user_agent for marker in ('iPhone', 'iPad', 'Macintosh')):
        return 'apple'
    if 'SamsungBrowser' in user_agent:
        return 'samsung'
    if 'Android' in user_agent:
        return 'android'
    return 'other'


# --- backward compatible lists (0.2.0) ---------------------------------------------------------------

def _sample(device: str, n: int = 40) -> List[str]:
    rng = random.Random(device)
    today = datetime.now(timezone.utc)
    return sorted({pick_user_agent(rng, {device: 1}, today) for _ in range(n)})


# Samples of current user agents per device type. pick_user_agent() is the better source: it matches a date.
mobile_user_agents: List[str] = _sample('mobile')
desktop_user_agents: List[str] = _sample('desktop')
tablet_user_agents: List[str] = _sample('tablet')
user_agents: List[str] = mobile_user_agents + desktop_user_agents + tablet_user_agents
DEVICE_GROUPS = {'mobile': mobile_user_agents, 'desktop': desktop_user_agents, 'tablet': tablet_user_agents}
