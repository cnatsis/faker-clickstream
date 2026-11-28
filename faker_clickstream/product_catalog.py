"""
Product catalog: the mobile phones the simulated shop sells. Every product-touching event (Search,
AddToCart) draws from here, so cart product ids are real catalog ids and searches name real products.
"""
import itertools
import random
import re
from typing import Tuple

from faker_clickstream.mobile_phones import mobile_phones

PRODUCTS = tuple(mobile_phones)
_CUM_WEIGHTS = list(itertools.accumulate(p['popularity'] for p in PRODUCTS))

# How visitors phrase a search: "Samsung Galaxy A52", "Galaxy A52", "Samsung", or (rarely) "Android".
_QUERY_FORMS = ('brand_model', 'model', 'brand', 'os')
_QUERY_FORM_WEIGHTS = (45, 30, 20, 5)
LOWERCASE_QUERY_SHARE = 0.4  # many visitors don't bother with capitals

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


def pick_product(rng: random.Random) -> dict:
    """Pick a product, weighted by popularity."""
    return rng.choices(PRODUCTS, cum_weights=_CUM_WEIGHTS, k=1)[0]


def search_term(rng: random.Random, product: dict) -> str:
    """A query a visitor might type to find this product, e.g. "Samsung Galaxy A52" or "redmi note 9"."""
    form = rng.choices(_QUERY_FORMS, weights=_QUERY_FORM_WEIGHTS, k=1)[0]
    if form == 'os' and product['os'] in ('', 'Unknown'):
        form = 'brand'
    brand, model = display_brand(product['brand_name']), short_model(product['model_name'])
    query = {'brand_model': '%s %s' % (brand, model), 'model': model, 'brand': brand, 'os': product['os']}[form]
    return query.lower() if rng.random() < LOWERCASE_QUERY_SHARE else query


def candidate_search_terms(product: dict) -> Tuple[str, ...]:
    """Every query ``search_term`` can produce for this product, ignoring case."""
    brand, model = display_brand(product['brand_name']), short_model(product['model_name'])
    return ('%s %s' % (brand, model), model, brand, product['os'])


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
