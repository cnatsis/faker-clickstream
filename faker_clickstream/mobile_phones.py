# Source: https://www.kaggle.com/datasets/artempozdniakov/ukrainian-market-mobile-phones-data
# Prices have been converted to Euros. The data lives in mobile_phones.json; this module keeps the
# ``mobile_phones`` name importable.
import json
import pkgutil

mobile_phones = json.loads(pkgutil.get_data(__name__.rsplit('.', 1)[0], 'mobile_phones.json').decode('utf-8'))
