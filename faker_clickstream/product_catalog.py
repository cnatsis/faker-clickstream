"""
Product catalog: the mobile phones the simulated shop sells. Every product-touching event (Search,
AddToCart) draws from here, so cart product ids are real catalog ids and searches name real products.

Which products a visitor looks at depends on their device: iPhone and Mac visitors favour Apple, Samsung
Internet users favour Samsung, other Android users rarely look at iPhones.
"""
import functools
import itertools
import random
import re

from faker_clickstream.mobile_phones import mobile_phones

PRODUCTS = tuple(mobile_phones)

# Brand weight multipliers per visitor platform (see user_agents.platform_of).
PLATFORM_BRAND_AFFINITY = {
    'apple': {'Apple': 4.0},
    'samsung': {'Samsung': 3.0, 'Apple': 0.5},
    'android': {'Apple': 0.4},
}

# How visitors phrase a search: "Samsung Galaxy A52", "Galaxy A52", "Samsung", or (rarely) "Android".
_QUERY_FORMS = ('brand_model', 'model', 'brand', 'os')
_QUERY_FORM_WEIGHTS = (45, 30, 20, 5)

_PARENTHESISED = re.compile(r'\(.*?\)')
_MEMORY = re.compile(r'^(\d+(GB|TB)?/\d+(GB|TB)?|\d+(GB|TB))$', re.IGNORECASE)
_SKU = re.compile(r'^(SM-[\w-]+|XT\d{3,}(-\d+)?|[A-Z]{2,}-[A-Z]?\d{3,}\w*)$')
_SIM_MARKERS = {'DS', 'DUAL', 'DUALSIM', 'SINGLE', 'SIM', 'NFC'}
_COLOUR_WORDS = {
    'black', 'blue', 'gray', 'grey', 'red', 'gold', 'green', 'white', 'silver', 'orange', 'purple', 'pink',
    'yellow', 'navy', 'cyan', 'violet', 'bronze', 'brown', 'graphite', 'starlight', 'space', 'midnight', 'just',
    'pacific', 'dark', 'mystic', 'cosmic', 'aurora', 'phantom', 'twilight', 'nebula', 'cloud', 'light', 'deep',
    'ocean', 'ice', 'noir', 'meteor', 'sierra', 'alpine', 'coral', 'mint', 'lavender', 'sky', 'forest', 'carbon',
    'titanium',
}


@functools.lru_cache(maxsize=None)
def _cum_weights(platform: str, affinity: float) -> list[float]:
    multipliers = PLATFORM_BRAND_AFFINITY.get(platform, {})
    return list(itertools.accumulate(
        p['popularity'] * multipliers.get(p['brand_name'], 1.0) ** affinity for p in PRODUCTS))


def pick_product(rng: random.Random, platform: str = 'other', affinity: float = 1.0) -> dict:
    """
    Pick a product, weighted by popularity and by how well its brand suits the visitor's platform.

    :param affinity: strength of the platform preference; 0 ignores the platform.
    """
    return rng.choices(PRODUCTS, cum_weights=_cum_weights(platform, affinity), k=1)[0]


def search_term(rng: random.Random, product: dict, lowercase_share: float = 0.4) -> str:
    """A query a visitor might type to find this product, e.g. "Samsung Galaxy A52" or "redmi note 9"."""
    form = rng.choices(_QUERY_FORMS, weights=_QUERY_FORM_WEIGHTS, k=1)[0]
    if form == 'os' and product['os'] in ('', 'Unknown'):
        form = 'brand'
    brand, model = display_brand(product['brand_name']), short_model(product['model_name'])
    query = {'brand_model': _brand_model(brand, model), 'model': model, 'brand': brand, 'os': product['os']}[form]
    return query.lower() if rng.random() < lowercase_share else query  # many don't bother with capitals


def candidate_search_terms(product: dict) -> tuple[str, ...]:
    """Every query ``search_term`` can produce for this product, ignoring case."""
    brand, model = display_brand(product['brand_name']), short_model(product['model_name'])
    return (_brand_model(brand, model), model, brand, product['os'])


def _brand_model(brand: str, model: str) -> str:
    """"Samsung Galaxy S25", but "Xiaomi 15" rather than "Xiaomi Xiaomi 15"."""
    return model if model.lower().startswith(brand.lower()) else f'{brand} {model}'


def display_brand(brand: str) -> str:
    """How people write the brand: "HUAWEI" -> "Huawei", but short acronyms like "LG" stay."""
    return brand.title() if brand.isupper() and len(brand) > 3 else brand


def short_model(model_name: str) -> str:
    """
    The model as people say it, without storage, SKU, SIM, colour or part-number noise:
    "Galaxy Note20 Ultra 5G SM-N986B 12/512GB Mystic Black (SM-N986BZKH)" -> "Galaxy Note20 Ultra 5G".
    """
    kept = []
    for token in _PARENTHESISED.sub(' ', model_name).split():
        if _SKU.match(token):
            continue
        parts = re.split(r'[-/]', token.lower())
        if _MEMORY.match(token) or token.upper() in _SIM_MARKERS or (kept and parts[0] in _COLOUR_WORDS):
            break
        kept.append(token)
    return ' '.join(kept) or model_name.split()[0]
