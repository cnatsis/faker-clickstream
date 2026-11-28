"""Builds faker_clickstream/mobile_phones.json from a hand-picked list of phones on sale in late 2026.

Edit PHONES below, then run from the repository root:

    python scripts/build_catalog.py

Values are approximate: launch prices are EU list prices (EUR) rounded, specs are headline figures,
popularity is an estimated relative share of interest in late 2026.
"""
import json
import sys
from pathlib import Path

DEFAULT_OUTPUT = Path(__file__).resolve().parent.parent / 'faker_clickstream' / 'mobile_phones.json'

REFERENCE_YEAR = 2026 + 10 / 12  # late 2026: used to turn launch prices into street prices

# brand, model, os, release (M-YYYY), screen (in), battery (mAh), popularity, [(memory, storage GB, colour, launch EUR)]
PHONES = [
    # --- Apple ---
    ('Apple', 'iPhone 17', 'iOS', '9-2025', 6.3, 3690, 950,
     [('256GB', 256, 'Lavender', 949), ('256GB', 256, 'Black', 949), ('512GB', 512, 'Mist Blue', 1199)]),
    ('Apple', 'iPhone 17 Pro', 'iOS', '9-2025', 6.3, 4000, 800,
     [('256GB', 256, 'Cosmic Orange', 1299), ('256GB', 256, 'Deep Blue', 1299), ('512GB', 512, 'Silver', 1549)]),
    ('Apple', 'iPhone 17 Pro Max', 'iOS', '9-2025', 6.9, 4830, 650,
     [('256GB', 256, 'Cosmic Orange', 1449), ('512GB', 512, 'Deep Blue', 1699), ('1TB', 1024, 'Silver', 1949)]),
    ('Apple', 'iPhone Air', 'iOS', '9-2025', 6.5, 3150, 280,
     [('256GB', 256, 'Sky Blue', 1199), ('512GB', 512, 'Space Black', 1449)]),
    ('Apple', 'iPhone 16e', 'iOS', '2-2025', 6.1, 3960, 450,
     [('128GB', 128, 'Black', 699), ('256GB', 256, 'White', 829)]),
    ('Apple', 'iPhone 16', 'iOS', '9-2024', 6.1, 3560, 600,
     [('128GB', 128, 'Ultramarine', 949), ('128GB', 128, 'Black', 949), ('256GB', 256, 'Teal', 1079)]),
    ('Apple', 'iPhone 16 Plus', 'iOS', '9-2024', 6.7, 4670, 180, [('128GB', 128, 'Pink', 1099)]),
    ('Apple', 'iPhone 16 Pro', 'iOS', '9-2024', 6.3, 3580, 300,
     [('128GB', 128, 'Desert Titanium', 1199), ('256GB', 256, 'Black Titanium', 1329)]),
    ('Apple', 'iPhone 16 Pro Max', 'iOS', '9-2024', 6.9, 4680, 280, [('256GB', 256, 'Natural Titanium', 1449)]),
    ('Apple', 'iPhone 15', 'iOS', '9-2023', 6.1, 3350, 300,
     [('128GB', 128, 'Blue', 949), ('128GB', 128, 'Black', 949)]),
    ('Apple', 'iPhone 14', 'iOS', '9-2022', 6.1, 3280, 110, [('128GB', 128, 'Midnight', 999)]),
    ('Apple', 'iPhone 13', 'iOS', '9-2021', 6.1, 3230, 70, [('128GB', 128, 'Starlight', 899)]),

    # --- Samsung ---
    ('Samsung', 'Galaxy S26 Ultra', 'Android', '3-2026', 6.9, 5000, 420,
     [('12/256GB', 256, 'Titanium Black', 1449), ('12/512GB', 512, 'Titanium Silver', 1569)]),
    ('Samsung', 'Galaxy S26+', 'Android', '3-2026', 6.7, 4900, 200, [('12/256GB', 256, 'Navy', 1199)]),
    ('Samsung', 'Galaxy S26', 'Android', '3-2026', 6.3, 4300, 380,
     [('12/256GB', 256, 'Black', 999), ('12/256GB', 256, 'Sky Blue', 999)]),
    ('Samsung', 'Galaxy S25 Ultra', 'Android', '2-2025', 6.9, 5000, 380,
     [('12/256GB', 256, 'Titanium Silverblue', 1449), ('12/512GB', 512, 'Titanium Black', 1569)]),
    ('Samsung', 'Galaxy S25+', 'Android', '2-2025', 6.7, 4900, 140, [('12/256GB', 256, 'Navy', 1149)]),
    ('Samsung', 'Galaxy S25', 'Android', '2-2025', 6.2, 4000, 360,
     [('12/128GB', 128, 'Navy', 899), ('12/256GB', 256, 'Icyblue', 959)]),
    ('Samsung', 'Galaxy S25 Edge', 'Android', '5-2025', 6.7, 3900, 90, [('12/256GB', 256, 'Titanium Silver', 1249)]),
    ('Samsung', 'Galaxy S25 FE', 'Android', '9-2025', 6.7, 4900, 300,
     [('8/128GB', 128, 'Navy', 749), ('8/256GB', 256, 'Icyblue', 809)]),
    ('Samsung', 'Galaxy S24 FE', 'Android', '10-2024', 6.7, 4700, 220, [('8/128GB', 128, 'Mint', 749)]),
    ('Samsung', 'Galaxy S24', 'Android', '1-2024', 6.2, 4000, 130, [('8/128GB', 128, 'Onyx Black', 899)]),
    ('Samsung', 'Galaxy Z Fold7', 'Android', '7-2025', 8.0, 4400, 90, [('12/256GB', 256, 'Blue Shadow', 2099)]),
    ('Samsung', 'Galaxy Z Flip7', 'Android', '7-2025', 6.9, 4300, 160,
     [('12/256GB', 256, 'Blue Shadow', 1199), ('12/512GB', 512, 'Jetblack', 1319)]),
    ('Samsung', 'Galaxy Z Flip7 FE', 'Android', '7-2025', 6.7, 4000, 80, [('8/128GB', 128, 'Black', 999)]),
    ('Samsung', 'Galaxy A56 5G', 'Android', '3-2025', 6.7, 5000, 700,
     [('8/128GB', 128, 'Awesome Graphite', 479), ('8/256GB', 256, 'Awesome Lightgray', 529)]),
    ('Samsung', 'Galaxy A36 5G', 'Android', '3-2025', 6.7, 5000, 650,
     [('6/128GB', 128, 'Awesome Black', 379), ('8/256GB', 256, 'Awesome Lavender', 449)]),
    ('Samsung', 'Galaxy A26 5G', 'Android', '3-2025', 6.7, 5000, 450, [('6/128GB', 128, 'Black', 299)]),
    ('Samsung', 'Galaxy A16', 'Android', '11-2024', 6.7, 5000, 550,
     [('4/128GB', 128, 'Black', 229), ('4/128GB', 128, 'Light Green', 229)]),
    ('Samsung', 'Galaxy A06', 'Android', '8-2024', 6.7, 5000, 250, [('4/64GB', 64, 'Black', 129)]),
    ('Samsung', 'Galaxy XCover7', 'Android', '1-2024', 6.6, 4050, 30, [('6/128GB', 128, 'Black', 349)]),

    # --- Google ---
    ('Google', 'Pixel 10', 'Android', '8-2025', 6.3, 4970, 300,
     [('12/128GB', 128, 'Obsidian', 899), ('12/256GB', 256, 'Indigo', 999)]),
    ('Google', 'Pixel 10 Pro', 'Android', '8-2025', 6.3, 4870, 200, [('16/128GB', 128, 'Moonstone', 1099)]),
    ('Google', 'Pixel 10 Pro XL', 'Android', '8-2025', 6.8, 5200, 160, [('16/256GB', 256, 'Obsidian', 1299)]),
    ('Google', 'Pixel 10 Pro Fold', 'Android', '10-2025', 8.0, 5015, 30, [('16/256GB', 256, 'Moonstone', 1899)]),
    ('Google', 'Pixel 9a', 'Android', '4-2025', 6.3, 5100, 350,
     [('8/128GB', 128, 'Obsidian', 549), ('8/128GB', 128, 'Iris', 549)]),
    ('Google', 'Pixel 9', 'Android', '8-2024', 6.3, 4700, 150, [('12/128GB', 128, 'Obsidian', 899)]),
    ('Google', 'Pixel 9 Pro', 'Android', '8-2024', 6.3, 4700, 80, [('16/128GB', 128, 'Porcelain', 1099)]),
    ('Google', 'Pixel 9 Pro XL', 'Android', '8-2024', 6.8, 5060, 70, [('16/128GB', 128, 'Obsidian', 1199)]),

    # --- Xiaomi (incl. Redmi and POCO) ---
    ('Xiaomi', 'Xiaomi 15', 'Android', '3-2025', 6.36, 5240, 150, [('12/256GB', 256, 'Black', 999)]),
    ('Xiaomi', 'Xiaomi 15 Ultra', 'Android', '3-2025', 6.73, 5410, 90, [('16/512GB', 512, 'Silver Chrome', 1499)]),
    ('Xiaomi', 'Xiaomi 15T', 'Android', '9-2025', 6.83, 5500, 200, [('12/256GB', 256, 'Gray', 649)]),
    ('Xiaomi', 'Xiaomi 15T Pro', 'Android', '9-2025', 6.83, 5500, 150, [('12/256GB', 256, 'Black', 799)]),
    ('Xiaomi', 'Xiaomi 14T', 'Android', '9-2024', 6.67, 5000, 100, [('12/256GB', 256, 'Titan Gray', 649)]),
    ('Xiaomi', 'Redmi Note 14', 'Android', '1-2025', 6.67, 5500, 500,
     [('6/128GB', 128, 'Midnight Black', 229), ('8/256GB', 256, 'Ocean Blue', 269)]),
    ('Xiaomi', 'Redmi Note 14 5G', 'Android', '1-2025', 6.67, 5110, 300, [('8/256GB', 256, 'Lime Green', 299)]),
    ('Xiaomi', 'Redmi Note 14 Pro 5G', 'Android', '1-2025', 6.67, 5110, 400,
     [('8/256GB', 256, 'Midnight Black', 399), ('12/512GB', 512, 'Coral Green', 469)]),
    ('Xiaomi', 'Redmi Note 14 Pro+ 5G', 'Android', '1-2025', 6.67, 5110, 250, [('8/256GB', 256, 'Lavender Purple', 499)]),
    ('Xiaomi', 'Redmi 14C', 'Android', '9-2024', 6.88, 5160, 300, [('4/128GB', 128, 'Midnight Black', 129)]),
    ('Xiaomi', 'Redmi A5', 'Android', '4-2025', 6.88, 5200, 150, [('3/64GB', 64, 'Black', 99)]),
    ('Xiaomi', 'POCO X7', 'Android', '1-2025', 6.67, 5500, 200, [('8/256GB', 256, 'Black', 299)]),
    ('Xiaomi', 'POCO X7 Pro', 'Android', '1-2025', 6.67, 6000, 250, [('8/256GB', 256, 'Yellow', 369)]),
    ('Xiaomi', 'POCO F7', 'Android', '6-2025', 6.83, 6500, 220, [('12/256GB', 256, 'Black', 449)]),
    ('Xiaomi', 'POCO F7 Pro', 'Android', '3-2025', 6.67, 6000, 120, [('12/256GB', 256, 'Blue', 599)]),
    ('Xiaomi', 'POCO F7 Ultra', 'Android', '3-2025', 6.67, 5300, 70, [('12/256GB', 256, 'Black', 749)]),
    ('Xiaomi', 'POCO M7 Pro 5G', 'Android', '1-2025', 6.67, 5110, 120, [('8/256GB', 256, 'Silver', 249)]),

    # --- OnePlus ---
    ('OnePlus', '15', 'Android', '11-2025', 6.78, 7300, 120, [('12/256GB', 256, 'Infinite Black', 949)]),
    ('OnePlus', '13', 'Android', '1-2025', 6.82, 6000, 100, [('12/256GB', 256, 'Midnight Ocean', 999)]),
    ('OnePlus', '13R', 'Android', '1-2025', 6.78, 6000, 90, [('12/256GB', 256, 'Astral Trail', 699)]),
    ('OnePlus', 'Nord 5', 'Android', '7-2025', 6.83, 6800, 110, [('8/256GB', 256, 'Phantom Grey', 449)]),
    ('OnePlus', 'Nord CE5', 'Android', '7-2025', 6.77, 7100, 100, [('8/256GB', 256, 'Black Infinity', 349)]),

    # --- Nothing ---
    ('Nothing', 'Phone 3', 'Android', '7-2025', 6.67, 5150, 60, [('12/256GB', 256, 'White', 799)]),
    ('Nothing', 'Phone 3a', 'Android', '3-2025', 6.77, 5000, 110, [('8/128GB', 128, 'Black', 329)]),
    ('Nothing', 'Phone 3a Pro', 'Android', '3-2025', 6.77, 5000, 70, [('8/256GB', 256, 'Grey', 479)]),
    ('Nothing', 'CMF Phone 2 Pro', 'Android', '4-2025', 6.77, 5000, 70, [('8/256GB', 256, 'Orange', 249)]),

    # --- Motorola ---
    ('Motorola', 'edge 60', 'Android', '4-2025', 6.67, 5200, 90, [('8/256GB', 256, 'Gibraltar Sea', 399)]),
    ('Motorola', 'edge 60 pro', 'Android', '4-2025', 6.67, 6000, 70, [('12/512GB', 512, 'Pantone Shadow', 599)]),
    ('Motorola', 'edge 60 fusion', 'Android', '4-2025', 6.67, 5200, 100, [('8/256GB', 256, 'Pantone Slipstream', 349)]),
    ('Motorola', 'moto g85 5G', 'Android', '7-2024', 6.67, 5000, 120, [('8/256GB', 256, 'Cobalt Blue', 329)]),
    ('Motorola', 'moto g75 5G', 'Android', '10-2024', 6.78, 5000, 80, [('8/256GB', 256, 'Charcoal Grey', 299)]),
    ('Motorola', 'moto g55 5G', 'Android', '9-2024', 6.49, 5000, 90, [('8/256GB', 256, 'Forest Grey', 249)]),
    ('Motorola', 'moto g35 5G', 'Android', '12-2024', 6.72, 5000, 120, [('4/128GB', 128, 'Midnight Black', 199)]),
    ('Motorola', 'moto g15', 'Android', '2-2025', 6.72, 5200, 110, [('4/128GB', 128, 'Gravity Grey', 129)]),
    ('Motorola', 'razr 60', 'Android', '5-2025', 6.9, 4500, 60, [('8/256GB', 256, 'Pantone Gibraltar Sea', 799)]),
    ('Motorola', 'razr 60 ultra', 'Android', '5-2025', 7.0, 4700, 50, [('16/512GB', 512, 'Pantone Rio Red', 1299)]),

    # --- Honor ---
    ('Honor', '400', 'Android', '5-2025', 6.55, 5300, 100, [('12/256GB', 256, 'Midnight Black', 499)]),
    ('Honor', '400 Pro', 'Android', '5-2025', 6.7, 5300, 60, [('12/512GB', 512, 'Lunar Grey', 799)]),
    ('Honor', '400 Lite', 'Android', '4-2025', 6.7, 5230, 90, [('8/256GB', 256, 'Velvet Black', 299)]),
    ('Honor', 'Magic7 Pro', 'Android', '1-2025', 6.8, 5270, 40, [('12/512GB', 512, 'Black', 1299)]),
    ('Honor', 'Magic V5', 'Android', '8-2025', 7.95, 5820, 20, [('16/512GB', 512, 'Black', 1999)]),

    # --- OPPO, realme, vivo ---
    ('OPPO', 'Find X9 Pro', 'Android', '10-2025', 6.78, 7500, 40, [('16/512GB', 512, 'Titanium Charcoal', 1299)]),
    ('OPPO', 'Find X8 Pro', 'Android', '11-2024', 6.78, 5910, 30, [('16/512GB', 512, 'Space Black', 1299)]),
    ('OPPO', 'Reno14 5G', 'Android', '7-2025', 6.59, 6000, 70, [('12/256GB', 256, 'Forest Green', 549)]),
    ('OPPO', 'Reno14 F 5G', 'Android', '7-2025', 6.57, 6000, 60, [('8/256GB', 256, 'Luminous Green', 449)]),
    ('OPPO', 'A5 Pro 5G', 'Android', '4-2025', 6.67, 5800, 70, [('8/256GB', 256, 'Black', 279)]),
    ('realme', '14 Pro+ 5G', 'Android', '2-2025', 6.83, 6000, 50, [('12/512GB', 512, 'Pearl White', 599)]),
    ('realme', 'GT 7', 'Android', '5-2025', 6.78, 7000, 50, [('12/256GB', 256, 'IceSense Black', 749)]),
    ('realme', 'C75', 'Android', '1-2025', 6.72, 6000, 70, [('8/256GB', 256, 'Black', 199)]),
    ('vivo', 'X300 Pro', 'Android', '10-2025', 6.78, 6510, 25, [('16/512GB', 512, 'Phantom Black', 1399)]),
    ('vivo', 'X200 Pro', 'Android', '11-2024', 6.78, 6000, 20, [('16/512GB', 512, 'Titanium Grey', 1299)]),
    ('vivo', 'V50', 'Android', '3-2025', 6.77, 6000, 30, [('12/512GB', 512, 'Titanium Grey', 549)]),

    # --- Others ---
    ('Sony', 'Xperia 1 VII', 'Android', '6-2025', 6.5, 5000, 20, [('12/256GB', 256, 'Slate Black', 1499)]),
    ('Sony', 'Xperia 10 VII', 'Android', '9-2025', 6.1, 5000, 25, [('8/128GB', 128, 'White', 449)]),
    ('Fairphone', 'Gen 6', 'Android', '6-2025', 6.31, 4415, 25, [('8/256GB', 256, 'Forest Green', 599)]),
    ('ASUS', 'Zenfone 12 Ultra', 'Android', '2-2025', 6.78, 5500, 15, [('12/256GB', 256, 'Ebony Black', 1099)]),
    ('ASUS', 'ROG Phone 9', 'Android', '11-2024', 6.78, 5800, 15, [('12/256GB', 256, 'Phantom Black', 1099)]),
    ('HMD', 'Skyline', 'Android', '7-2024', 6.55, 4600, 25, [('8/256GB', 256, 'Neon Pink', 499)]),
    ('HMD', 'Pulse', 'Android', '4-2024', 6.65, 5000, 50, [('4/64GB', 64, 'Black', 139)]),

    # --- Feature phones (no apps OS) ---
    ('Nokia', '105 4G', 'Unknown', '5-2023', 1.8, 1450, 120, [('', '', 'Black', 35), ('', '', 'Blue', 35)]),
    ('Nokia', '110 4G', 'Unknown', '5-2023', 1.8, 1450, 70, [('', '', 'Black', 49)]),
    ('Nokia', '3210 4G', 'Unknown', '5-2024', 2.4, 1450, 60, [('', '', 'Black', 89)]),
    ('Nokia', '2660 Flip', 'Unknown', '8-2022', 2.8, 1450, 50, [('', '', 'Black', 79)]),
]


def street_price(launch: float, release: str) -> float:
    month, year = map(int, release.split('-'))
    age_years = max(0.0, REFERENCE_YEAR - (year + (month - 1) / 12))
    return round(launch * max(0.55, 1 - 0.15 * age_years), 2)


def _variant_share(variants, i):
    """A model's interest split over its variants: the base variant gets 60%, the others share the rest."""
    if len(variants) == 1:
        return 1.0
    return 0.6 if i == 0 else 0.4 / (len(variants) - 1)


def build():
    products = []
    for brand, model, os_name, release, screen, battery, popularity, variants in PHONES:
        for i, (memory, storage, colour, launch) in enumerate(variants):
            name = ' '.join(part for part in (model, memory, colour) if part)
            best = street_price(launch, release)
            products.append({
                "id": len(products) + 1,
                "brand_name": brand,
                "model_name": name,
                "os": os_name,
                # split a model's interest across its variants, favouring the first (base) variant
                "popularity": max(1, round(popularity * _variant_share(variants, i))),
                "best_price": best,
                "lowest_price": round(best * 0.94, 2),
                "highest_price": round(best * 1.15, 2),
                "sellers_amount": min(60, 5 + popularity // 20),
                "screen_size": screen,
                "memory_size": storage,
                "battery_size": battery,
                "release_date": release,
            })
    return products


if __name__ == '__main__':
    products = build()
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUTPUT
    with open(output, 'w') as out:
        json.dump(products, out, indent=2, ensure_ascii=False)
        out.write('\n')
    print(len(products), 'products from', len(PHONES), 'models')
