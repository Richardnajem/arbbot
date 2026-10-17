"""Aggregate provider that runs all strategies and returns merged opportunities."""

from __future__ import annotations

import logging
from typing import List, Sequence, Type

from src.models.opportunity import Opportunity
from src.providers.base import BaseProvider

from src.providers.crypto import CryptoArbProvider
from src.providers.triangular import TriangularArbProvider
from src.providers.funding_rate import FundingRateProvider
from src.providers.cex_dex import CexDexProvider
from src.providers.flash_loan import FlashLoanProvider
from src.providers.stub_providers import (
    StablecoinPegProvider,
    RwaAtomicSwapsProvider,
    LstLrtLoopingProvider,
    MevBoostedStakingProvider,
    CashCarryBasisProvider,
    PrivateCreditProvider,
    CollateralizedLendingProvider,
    IpoArbitrageProvider,
    MergerArbitrageProvider,
    EtfSpotArbProvider,
    IndexReconstitutionProvider,
    EtfNavArbitrageProvider,
    DualListingAdrProvider,
    RentalArbitrageProvider,
    InventoryArbProvider,
    AdSpendArbProvider,
    LaborArbitrageProvider,
    MatchedBettingProvider,
    VipLoyaltyArbProvider,
    EarlyPayoutHedgeProvider,
    AccountFarmingProvider,
)
from src.providers.stocks import StocksArbProvider
from src.providers.sports_arb import SportsArbProvider
from src.providers.volatility import CryptoVolatilityArbProvider, StocksVolatilityArbProvider
from src.providers.pairs_research import PairsResearchProvider

_logger = logging.getLogger(__name__)


class AllOpportunitiesProvider(BaseProvider):
    """Runs all providers (best-effort) and merges results."""

    def __init__(self):
        self._providers: Sequence[Type[BaseProvider]] = [
            # Crypto (real)
            CryptoArbProvider,
            TriangularArbProvider,
            FundingRateProvider,
            CexDexProvider,
            CryptoVolatilityArbProvider,
            FlashLoanProvider,
            # Crypto (demo/live-ish)
            StablecoinPegProvider,
            CashCarryBasisProvider,
            CollateralizedLendingProvider,
            PrivateCreditProvider,
            RwaAtomicSwapsProvider,
            LstLrtLoopingProvider,
            MevBoostedStakingProvider,
            # Stocks
            StocksArbProvider,
            StocksVolatilityArbProvider,
            PairsResearchProvider,
            IpoArbitrageProvider,
            MergerArbitrageProvider,
            EtfSpotArbProvider,
            IndexReconstitutionProvider,
            EtfNavArbitrageProvider,
            DualListingAdrProvider,
            RentalArbitrageProvider,
            InventoryArbProvider,
            AdSpendArbProvider,
            LaborArbitrageProvider,
            # Sports
            SportsArbProvider,
            MatchedBettingProvider,
            VipLoyaltyArbProvider,
            EarlyPayoutHedgeProvider,
            AccountFarmingProvider,
        ]

    def fetch_opportunities(self) -> List[Opportunity]:
        all_opps: List[Opportunity] = []
        for cls in self._providers:
            try:
                p = cls()  # type: ignore[call-arg]
                opps = p.fetch_opportunities()
                all_opps.extend(opps or [])
            except Exception as e:
                _logger.error("Provider failed (%s): %s", getattr(cls, "__name__", str(cls)), e)
        return sorted(all_opps, key=lambda o: o.net_profit_percent, reverse=True)[:500]

