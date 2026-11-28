"""
Browser user agents of the kind a phone shop sees today: mostly phones, then desktops, a few tablets.

Strings follow the current formats, including Chrome's reduced user agent (``Android 10; K``,
``Chrome/<major>.0.0.0``), which hides the real device model and OS version.
"""
import random
from typing import List, Mapping

_CHROME = range(128, 137)
_FIREFOX = range(130, 139)
_SAMSUNG_INTERNET = ('25.0', '26.0', '27.0', '28.0')
_SAMSUNG_DEVICES = ('SM-S921B', 'SM-S928B', 'SM-A556B', 'SM-A356B', 'SM-S911B', 'SM-A546B')
_IOS = ('17_6', '17_7', '18_1', '18_2', '18_3', '18_4', '18_5')
_MAC_SAFARI = ('17.6', '18.1', '18.2', '18.3', '18.4', '18.5')


def _ios_safari(device: str, ios: str) -> str:
    os_label = 'iPhone OS' if device == 'iPhone' else 'OS'
    version = '.'.join(ios.split('_')[:2])
    return ('Mozilla/5.0 (%s; CPU %s %s like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) '
            'Version/%s Mobile/15E148 Safari/604.1' % (device, os_label, ios, version))


mobile_user_agents: List[str] = (
    ['Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) '
     'Chrome/%d.0.0.0 Mobile Safari/537.36' % v for v in _CHROME]
    + [_ios_safari('iPhone', v) for v in _IOS]
    + ['Mozilla/5.0 (iPhone; CPU iPhone OS %s like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) '
       'CriOS/%d.0.0.0 Mobile/15E148 Safari/604.1' % (ios, v) for ios, v in zip(_IOS, _CHROME)]
    + ['Mozilla/5.0 (Linux; Android 14; SAMSUNG %s) AppleWebKit/537.36 (KHTML, like Gecko) '
       'SamsungBrowser/%s Chrome/%d.0.0.0 Mobile Safari/537.36' % (d, sb, v)
       for d, sb, v in zip(_SAMSUNG_DEVICES, _SAMSUNG_INTERNET * 2, _CHROME)]
    + ['Mozilla/5.0 (Android 14; Mobile; rv:%d.0) Gecko/%d.0 Firefox/%d.0' % (v, v, v) for v in _FIREFOX[-4:]]
)

desktop_user_agents: List[str] = (
    ['Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
     'Chrome/%d.0.0.0 Safari/537.36' % v for v in _CHROME]
    + ['Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
       'Chrome/%d.0.0.0 Safari/537.36 Edg/%d.0.0.0' % (v, v) for v in _CHROME]
    + ['Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:%d.0) Gecko/20100101 Firefox/%d.0' % (v, v) for v in _FIREFOX]
    + ['Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) '
       'Chrome/%d.0.0.0 Safari/537.36' % v for v in _CHROME]
    + ['Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) '
       'Version/%s Safari/605.1.15' % v for v in _MAC_SAFARI]
    + ['Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) '
       'Chrome/%d.0.0.0 Safari/537.36' % v for v in _CHROME[-3:]]
)

tablet_user_agents: List[str] = (
    [_ios_safari('iPad', v) for v in _IOS]
    + ['Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) '
       'Chrome/%d.0.0.0 Safari/537.36' % v for v in _CHROME[-4:]]
)

# All user agents, kept under the original name for backward compatibility.
user_agents: List[str] = mobile_user_agents + desktop_user_agents + tablet_user_agents

DEVICE_GROUPS = {'mobile': mobile_user_agents, 'desktop': desktop_user_agents, 'tablet': tablet_user_agents}
DEFAULT_DEVICE_SHARES = {'mobile': 65, 'desktop': 30, 'tablet': 5}  # % of visitors per device type


def pick_user_agent(rng: random.Random, device_shares: Mapping[str, float] = DEFAULT_DEVICE_SHARES) -> str:
    """Pick a device type by its share of traffic, then a browser on it."""
    device = rng.choices(list(device_shares), weights=list(device_shares.values()), k=1)[0]
    return rng.choice(DEVICE_GROUPS[device])


def platform_of(user_agent: str) -> str:
    """Rough platform family, used for brand affinity: 'apple', 'samsung', 'android' or 'other'."""
    if any(marker in user_agent for marker in ('iPhone', 'iPad', 'Macintosh')):
        return 'apple'
    if 'SamsungBrowser' in user_agent:
        return 'samsung'
    if 'Android' in user_agent:
        return 'android'
    return 'other'
