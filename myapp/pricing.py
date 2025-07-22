from decimal import Decimal

# Bath & Blowdry prices (same for all breeds)
BATH_BLOWDRY_PRICES = {
    "Under 15 lbs": Decimal('50.00'),
    "16-30 lbs": Decimal('60.00'),
    "30-50 lbs": Decimal('85.00'),
    "50-60 lbs": Decimal('95.00'),
    "70-90 lbs": Decimal('110.00'),
    "100+ lbs": Decimal('150.00'),
}

# Haircut prices (non-doodle)
HAIRCUT_PRICES = {
    "Under 15 lbs": Decimal('65.00'),
    "16-30 lbs": Decimal('85.00'),
    "30-50 lbs": Decimal('95.00'),
    "50-60 lbs": Decimal('110.00'),
    "70-90 lbs": Decimal('120.00'),
    "100+ lbs": Decimal('150.00'),
}

# Haircut prices (doodle)
HAIRCUT_DOODLE_PRICES = {
    "Under 15 lbs": Decimal('100.00'),
    "16-30 lbs": Decimal('110.00'),
    "30-50 lbs": Decimal('110.00'),
    "50-60 lbs": Decimal('130.00'),
    "70-90 lbs": Decimal('150.00'),
    "100+ lbs": Decimal('190.00'),
}
