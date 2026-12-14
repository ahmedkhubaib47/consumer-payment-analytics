"""Synthetic consumer transaction generator.

The generator produces retail-distribution style records with a realistic
relational structure (customers, products, transactions, ledger entries and
payment-settlement records) so that the SQL, segmentation and reconciliation
methods in this repository can be exercised end to end.

All records are synthetic.  Parameters are documented in
:class:`GeneratorConfig` and chosen for structural realism (seasonality,
payment-method mix, return rates, heavy-tailed basket sizes), not calibrated
to any real business.  No commercial conclusion should be drawn from the
generated figures.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

PAYMENT_METHODS = ("cash", "bank_transfer", "mobile_wallet", "credit")
# Illustrative mix for a cash-heavy retail market; not measured data.
PAYMENT_WEIGHTS = (0.46, 0.22, 0.20, 0.12)

CATEGORIES = {
    "staple_foods": (6.2, 0.55),      # (log-mean amount, log-sd) in PKR
    "household_care": (6.0, 0.60),
    "personal_care": (5.7, 0.65),
    "beverages": (5.4, 0.60),
    "snacks_confectionery": (5.1, 0.70),
    "dairy_frozen": (5.6, 0.58),
}
REGIONS = ("north", "central", "south", "urban_core")
CUSTOMER_TYPES = ("retail_shop", "wholesaler", "institutional", "walk_in")


@dataclass(frozen=True)
class GeneratorConfig:
    """Documented parameters for the synthetic data-generating process."""

    seed: int = 42
    n_customers: int = 800
    n_products: int = 60
    start_date: str = "2024-01-01"
    end_date: str = "2025-12-31"
    mean_transactions_per_customer: float = 26.0
    return_rate: float = 0.03
    # Settlement discrepancies injected for the reconciliation exercise.
    settlement_missing_rate: float = 0.015
    settlement_amount_error_rate: float = 0.010
    settlement_duplicate_rate: float = 0.005
    payment_weights: tuple = field(default=PAYMENT_WEIGHTS)


def _seasonality(dates: pd.DatetimeIndex) -> np.ndarray:
    """Multiplicative monthly seasonality (festive peaks, summer dip)."""
    month = dates.month.to_numpy()
    factors = np.array([0.94, 0.92, 1.10, 1.16, 1.02, 0.96,
                        0.93, 0.95, 1.00, 1.05, 1.08, 1.12])
    return factors[month - 1]


def generate_customers(config: GeneratorConfig, rng: np.random.Generator) -> pd.DataFrame:
    customer_type = rng.choice(
        CUSTOMER_TYPES, size=config.n_customers, p=[0.55, 0.20, 0.10, 0.15]
    )
    # Latent activity rate: wholesalers/institutional buy more often.
    base_rate = np.select(
        [customer_type == "wholesaler", customer_type == "institutional",
         customer_type == "retail_shop"],
        [2.2, 1.5, 1.0], default=0.45,
    )
    activity = base_rate * rng.gamma(shape=2.0, scale=0.5, size=config.n_customers)
    signup = pd.to_datetime(config.start_date) - pd.to_timedelta(
        rng.integers(0, 900, size=config.n_customers), unit="D"
    )
    return pd.DataFrame({
        "customer_id": [f"C{i:05d}" for i in range(1, config.n_customers + 1)],
        "customer_type": customer_type,
        "region": rng.choice(REGIONS, size=config.n_customers,
                              p=[0.28, 0.34, 0.23, 0.15]),
        "signup_date": signup.date,
        "activity_rate": np.round(activity, 4),
    })


def generate_products(config: GeneratorConfig, rng: np.random.Generator) -> pd.DataFrame:
    categories = list(CATEGORIES)
    category = rng.choice(categories, size=config.n_products)
    unit_price = np.array([
        np.exp(rng.normal(CATEGORIES[c][0] - 1.1, 0.35)) for c in category
    ])
    return pd.DataFrame({
        "product_id": [f"P{i:04d}" for i in range(1, config.n_products + 1)],
        "category": category,
        "unit_price_pkr": np.round(unit_price, 2),
    })


def generate_transactions(
    config: GeneratorConfig,
    customers: pd.DataFrame,
    products: pd.DataFrame,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """Generate transaction line records with dates, amounts and returns."""
    days = pd.date_range(config.start_date, config.end_date, freq="D")
    day_weights = _seasonality(days)
    day_weights = day_weights / day_weights.sum()

    counts = rng.poisson(
        config.mean_transactions_per_customer * customers["activity_rate"].to_numpy()
    )
    customer_idx = np.repeat(np.arange(len(customers)), counts)
    n = len(customer_idx)
    dates = rng.choice(days, size=n, p=day_weights)
    product_idx = rng.integers(0, len(products), size=n)
    category = products["category"].to_numpy()[product_idx]

    log_mean = np.array([CATEGORIES[c][0] for c in category])
    log_sd = np.array([CATEGORIES[c][1] for c in category])
    quantity = 1 + rng.poisson(2.2, size=n)
    amount = np.exp(rng.normal(log_mean, log_sd)) * (0.55 + 0.22 * quantity)

    is_return = rng.random(n) < config.return_rate
    amount = np.where(is_return, -np.abs(amount) * rng.uniform(0.4, 1.0, n), amount)

    frame = pd.DataFrame({
        "transaction_id": [f"T{i:07d}" for i in range(1, n + 1)],
        "customer_id": customers["customer_id"].to_numpy()[customer_idx],
        "product_id": products["product_id"].to_numpy()[product_idx],
        "transaction_date": pd.to_datetime(dates).date,
        "quantity": quantity,
        "amount_pkr": np.round(amount, 2),
        "payment_method": rng.choice(PAYMENT_METHODS, size=n,
                                      p=list(config.payment_weights)),
        "is_return": is_return.astype(int),
    })
    return frame.sort_values("transaction_date").reset_index(drop=True)


def generate_ledger_and_settlement(
    config: GeneratorConfig,
    transactions: pd.DataFrame,
    rng: np.random.Generator,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build an internal ledger and an external settlement file.

    The settlement file represents records received from payment channels.
    Controlled discrepancies (missing rows, amount errors, duplicates) are
    injected at documented rates so reconciliation logic can be validated
    against known ground truth.
    """
    sales = transactions.loc[transactions["is_return"] == 0].copy()
    ledger = pd.DataFrame({
        "ledger_id": [f"L{i:07d}" for i in range(1, len(sales) + 1)],
        "transaction_id": sales["transaction_id"].to_numpy(),
        "booking_date": sales["transaction_date"].to_numpy(),
        "payment_method": sales["payment_method"].to_numpy(),
        "amount_pkr": sales["amount_pkr"].to_numpy(),
    })

    settlement = ledger.rename(columns={"ledger_id": "settlement_id"}).copy()
    settlement["settlement_date"] = (
        pd.to_datetime(settlement["booking_date"])
        + pd.to_timedelta(rng.integers(0, 4, size=len(settlement)), unit="D")
    ).dt.date
    settlement = settlement.drop(columns=["booking_date"])

    n = len(settlement)
    drop_mask = rng.random(n) < config.settlement_missing_rate
    settlement = settlement.loc[~drop_mask].copy()

    error_mask = rng.random(len(settlement)) < config.settlement_amount_error_rate
    settlement.loc[error_mask, "amount_pkr"] = np.round(
        settlement.loc[error_mask, "amount_pkr"]
        * rng.uniform(0.90, 1.10, size=int(error_mask.sum())), 2,
    )

    dup_count = int(round(config.settlement_duplicate_rate * n))
    if dup_count:
        duplicates = settlement.sample(n=dup_count, random_state=config.seed).copy()
        duplicates["settlement_id"] = [
            f"S-DUP-{i:05d}" for i in range(1, dup_count + 1)
        ]
        settlement = pd.concat([settlement, duplicates], ignore_index=True)

    settlement = settlement.rename(columns={"settlement_id": "settlement_ref"})
    return ledger, settlement.reset_index(drop=True)


def generate_all(config: GeneratorConfig | None = None) -> dict[str, pd.DataFrame]:
    """Generate the full synthetic dataset as a dict of DataFrames."""
    config = config or GeneratorConfig()
    rng = np.random.default_rng(config.seed)
    customers = generate_customers(config, rng)
    products = generate_products(config, rng)
    transactions = generate_transactions(config, customers, products, rng)
    ledger, settlement = generate_ledger_and_settlement(config, transactions, rng)
    return {
        "customers": customers,
        "products": products,
        "transactions": transactions,
        "ledger": ledger,
        "settlement": settlement,
    }
