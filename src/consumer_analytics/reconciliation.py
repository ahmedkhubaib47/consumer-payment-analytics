"""Payment reconciliation: internal ledger versus channel settlement file.

Matching rule: a ledger entry reconciles when a settlement record exists for
the same transaction with an amount within ``tolerance_pkr``.  Everything
else is classified so operations staff can act on it:

- ``missing_in_settlement``  ledger entries with no settlement record
- ``amount_mismatch``        settled, but amount differs beyond tolerance
- ``duplicate_settlement``   extra settlement rows for an already-matched
                             transaction
- ``unmatched_settlement``   settlement rows with no ledger entry
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class ReconciliationResult:
    matched: pd.DataFrame
    missing_in_settlement: pd.DataFrame
    amount_mismatch: pd.DataFrame
    duplicate_settlement: pd.DataFrame
    unmatched_settlement: pd.DataFrame

    def summary(self) -> dict:
        total_ledger = (
            len(self.matched) + len(self.missing_in_settlement)
            + len(self.amount_mismatch)
        )
        return {
            "ledger_entries": int(total_ledger),
            "matched": int(len(self.matched)),
            "match_rate": float(len(self.matched) / total_ledger) if total_ledger else 0.0,
            "missing_in_settlement": int(len(self.missing_in_settlement)),
            "amount_mismatch": int(len(self.amount_mismatch)),
            "duplicate_settlement": int(len(self.duplicate_settlement)),
            "unmatched_settlement": int(len(self.unmatched_settlement)),
            "matched_value_pkr": float(self.matched["amount_pkr"].sum()),
            "mismatch_abs_difference_pkr": float(
                self.amount_mismatch["difference_pkr"].abs().sum()
            ) if len(self.amount_mismatch) else 0.0,
        }


def reconcile(
    ledger: pd.DataFrame,
    settlement: pd.DataFrame,
    tolerance_pkr: float = 0.01,
) -> ReconciliationResult:
    """Reconcile ledger entries against settlement records."""
    settlement = settlement.copy()
    settlement["_rank"] = settlement.groupby("transaction_id").cumcount()
    primary = settlement.loc[settlement["_rank"] == 0].drop(columns=["_rank"])
    duplicates = settlement.loc[settlement["_rank"] > 0].drop(columns=["_rank"])

    merged = ledger.merge(
        primary[["transaction_id", "settlement_ref", "amount_pkr"]],
        on="transaction_id", how="left", suffixes=("", "_settled"),
    )
    has_settlement = merged["settlement_ref"].notna()
    merged["difference_pkr"] = (
        merged["amount_pkr_settled"] - merged["amount_pkr"]
    ).round(2)

    matched = merged.loc[
        has_settlement & (merged["difference_pkr"].abs() <= tolerance_pkr)
    ].copy()
    mismatch = merged.loc[
        has_settlement & (merged["difference_pkr"].abs() > tolerance_pkr)
    ].copy()
    missing = merged.loc[~has_settlement].copy()

    ledger_ids = set(ledger["transaction_id"])
    unmatched = primary.loc[~primary["transaction_id"].isin(ledger_ids)].copy()

    return ReconciliationResult(
        matched=matched.reset_index(drop=True),
        missing_in_settlement=missing.reset_index(drop=True),
        amount_mismatch=mismatch.reset_index(drop=True),
        duplicate_settlement=duplicates.reset_index(drop=True),
        unmatched_settlement=unmatched.reset_index(drop=True),
    )
