"""Stub providers for arbitrage strategies – return demo/placeholder data until real APIs are integrated."""

from datetime import datetime
from typing import List

from ..models.opportunity import Opportunity, OpportunityCategory
from .base import BaseProvider
from src.utils.settings_store import get_arbitrage_settings


def _demo_opp(asset: str, buy_venue: str, sell_venue: str, buy_p: float, sell_p: float,
              profit_pct: float, status: str = "demo – add API keys in Settings") -> dict:
    ts = datetime.now().isoformat()
    return {
        "asset": asset,
        "buy_venue": buy_venue,
        "sell_venue": sell_venue,
        "buy_price": buy_p,
        "sell_price": sell_p,
        "net_profit_percent": profit_pct,
        "spread_percent": profit_pct,
        "timestamp": ts,
        "status": status,
    }


# ─── Crypto providers ───────────────────────────────────────────────────────

class StablecoinPegProvider(BaseProvider):
    """Stablecoin peg arbitrage (USDC/USDT/Dai depeg)."""

    def fetch_opportunities(self) -> List[Opportunity]:
        # Best-effort real prices via CoinGecko; falls back to demo if unavailable.
        try:
            from src.integrations.clients import coingecko_simple_price

            data = coingecko_simple_price(["usd-coin", "tether", "dai"], vs="usd")
            usdc = float((data.get("usd-coin") or {}).get("usd") or 0)
            usdt = float((data.get("tether") or {}).get("usd") or 0)
            dai = float((data.get("dai") or {}).get("usd") or 0)

            opps: List[Opportunity] = []
            if usdc and usdt:
                spread = abs(usdc - usdt) / max(usdc, usdt) * 100
                opps.append(
                    Opportunity.from_generic_dict(
                        _demo_opp(
                            "USDC/USDT",
                            "CoinGecko(USDC)",
                            "CoinGecko(USDT)",
                            usdc,
                            usdt,
                            spread,
                            "live-ish – peg monitor (pricing only; execution venue not included)",
                        ),
                        OpportunityCategory.CRYPTO,
                    )
                )
            if dai and usdc:
                spread = abs(dai - usdc) / max(dai, usdc) * 100
                opps.append(
                    Opportunity.from_generic_dict(
                        _demo_opp(
                            "DAI/USDC",
                            "CoinGecko(DAI)",
                            "CoinGecko(USDC)",
                            dai,
                            usdc,
                            spread,
                            "live-ish – peg monitor (pricing only; execution venue not included)",
                        ),
                        OpportunityCategory.CRYPTO,
                    )
                )
            return opps
        except Exception:
            return [
                Opportunity.from_generic_dict(
                    _demo_opp(
                        "USDC/USDT",
                        "Binance",
                        "Uniswap",
                        0.9985,
                        1.0025,
                        0.40,
                        "demo – monitor DeFi oracles",
                    ),
                    OpportunityCategory.CRYPTO,
                ),
                Opportunity.from_generic_dict(
                    _demo_opp(
                        "DAI/USDC",
                        "Curve",
                        "Uniswap",
                        0.9990,
                        1.0015,
                        0.25,
                        "demo – add Curve/Uniswap API",
                    ),
                    OpportunityCategory.CRYPTO,
                ),
            ]


class RwaAtomicSwapsProvider(BaseProvider):
    """RWA (Real World Assets) atomic swaps."""

    def fetch_opportunities(self) -> List[Opportunity]:
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "Ondo USDY", "Ondo Finance", "Secondary", 1.001, 1.008, 0.70,
                "demo – RWA tokenization platforms"
            ), OpportunityCategory.CRYPTO),
            Opportunity.from_generic_dict(_demo_opp(
                "Centrifuge", "Centrifuge", "DEX", 0.995, 1.003, 0.80,
                "demo – tokenized credit"
            ), OpportunityCategory.CRYPTO),
        ]


class LstLrtLoopingProvider(BaseProvider):
    """LST–LRT looping (stETH, ezETH, etc.)."""

    def fetch_opportunities(self) -> List[Opportunity]:
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "stETH/ETH loop", "Lido", "EigenLayer", 1.0, 1.012, 1.2,
                "demo – LST restaking yields"
            ), OpportunityCategory.CRYPTO),
            Opportunity.from_generic_dict(_demo_opp(
                "ezETH loop", "Renzo", "EigenLayer", 1.0, 1.015, 1.5,
                "demo – LRT looping"
            ), OpportunityCategory.CRYPTO),
        ]


class MevBoostedStakingProvider(BaseProvider):
    """MEV-boosted staking."""

    def fetch_opportunities(self) -> List[Opportunity]:
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "ETH staking + MEV", "Flashbots", "Validator", 1.0, 1.008, 0.8,
                "demo – MEV-boost blocks"
            ), OpportunityCategory.CRYPTO),
        ]


class CashCarryBasisProvider(BaseProvider):
    """Cash & carry (basis) arbitrage."""

    def fetch_opportunities(self) -> List[Opportunity]:
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "BTC spot/futures", "Binance Spot", "Binance Futures", 97500, 97800, 0.31,
                "demo – basis trade"
            ), OpportunityCategory.CRYPTO),
            Opportunity.from_generic_dict(_demo_opp(
                "ETH basis", "CEX Spot", "Perp DEX", 3450, 3465, 0.43,
                "demo – cash & carry"
            ), OpportunityCategory.CRYPTO),
        ]


class PrivateCreditProvider(BaseProvider):
    """Private credit / DeFi lending."""

    def fetch_opportunities(self) -> List[Opportunity]:
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "Maple USDC", "Maple", "Secondary", 1.0, 1.025, 2.5,
                "demo – institutional DeFi credit"
            ), OpportunityCategory.CRYPTO),
            Opportunity.from_generic_dict(_demo_opp(
                "Goldfinch", "Goldfinch", "DEX", 0.98, 1.02, 4.0,
                "demo – real-world credit"
            ), OpportunityCategory.CRYPTO),
        ]


class CollateralizedLendingProvider(BaseProvider):
    """Collateralized lending arbitrage."""

    def fetch_opportunities(self) -> List[Opportunity]:
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "Aave borrow / Compound supply", "Aave", "Compound", 5.2, 5.8, 0.6,
                "demo – rate spread (APY)"
            ), OpportunityCategory.CRYPTO),
            Opportunity.from_generic_dict(_demo_opp(
                "Morpho optimal", "Morpho", "Aave", 4.5, 5.2, 0.7,
                "demo – meta-lending"
            ), OpportunityCategory.CRYPTO),
        ]


# ─── Stocks providers ────────────────────────────────────────────────────────

class IpoArbitrageProvider(BaseProvider):
    """IPO arbitrage (gray market vs listing)."""

    def fetch_opportunities(self) -> List[Opportunity]:
        arb = get_arbitrage_settings()
        fee = float(arb.get("stocks_reg_fee_percent", 0.05))
        spread = float(arb.get("stocks_bid_ask_spread_percent", 0.20))
        haircut = fee + spread
        gross = 7.14
        net = max(0.0, gross - haircut)
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "IPO gray vs listing", "Gray market", "NYSE", 42.0, 45.0, net,
                f"demo – fee realism applied (-{haircut:.2f}%)"
            ), OpportunityCategory.STOCKS),
        ]


class MergerArbitrageProvider(BaseProvider):
    """Merger arbitrage."""

    def fetch_opportunities(self) -> List[Opportunity]:
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "Acquirer/Target spread", "Target", "Acquirer", 98.5, 100.0, 1.52,
                "demo – add M&A data"
            ), OpportunityCategory.STOCKS),
        ]


class EtfSpotArbProvider(BaseProvider):
    """ETF–spot arbitrage."""

    def fetch_opportunities(self) -> List[Opportunity]:
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "SPY vs S&P 500", "ETF", "Futures/Spot", 585.20, 585.80, 0.10,
                "demo – creation/redemption"
            ), OpportunityCategory.STOCKS),
        ]


class IndexReconstitutionProvider(BaseProvider):
    """Index reconstitution arbitrage."""

    def fetch_opportunities(self) -> List[Opportunity]:
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "S&P add/remove", "Pre-announce", "Post-recon", 1.0, 1.005, 0.50,
                "demo – index rebalancing"
            ), OpportunityCategory.STOCKS),
        ]


class EtfNavArbitrageProvider(BaseProvider):
    """ETF–NAV arbitrage."""

    def fetch_opportunities(self) -> List[Opportunity]:
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "ETF vs NAV", "ETF market", "NAV", 100.50, 100.80, 0.30,
                "demo – premium/discount"
            ), OpportunityCategory.STOCKS),
        ]


class DualListingAdrProvider(BaseProvider):
    """Dual listing / ADR arbitrage."""

    def fetch_opportunities(self) -> List[Opportunity]:
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "ADR vs local", "NYSE ADR", "Local exchange", 95.0, 96.5, 1.58,
                "demo – cross-listing spread"
            ), OpportunityCategory.STOCKS),
        ]


class RentalArbitrageProvider(BaseProvider):
    """Rental arbitrage (REIT / lease spread)."""

    def fetch_opportunities(self) -> List[Opportunity]:
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "Lease vs sublease", "Landlord", "Subtenant", 2000, 2200, 10.0,
                "demo – rental spread"
            ), OpportunityCategory.STOCKS),
        ]


class InventoryArbProvider(BaseProvider):
    """Inventory arbitrage (retail/wholesale)."""

    def fetch_opportunities(self) -> List[Opportunity]:
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "Wholesale vs retail", "Wholesale", "Retail", 50.0, 55.0, 10.0,
                "demo – inventory spread"
            ), OpportunityCategory.STOCKS),
        ]


class AdSpendArbProvider(BaseProvider):
    """Ad-spend arbitrage."""

    def fetch_opportunities(self) -> List[Opportunity]:
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "CPM spread", "Network A", "Network B", 2.50, 3.20, 28.0,
                "demo – ad inventory"
            ), OpportunityCategory.STOCKS),
        ]


class LaborArbitrageProvider(BaseProvider):
    """Labor arbitrage."""

    def fetch_opportunities(self) -> List[Opportunity]:
        arb = get_arbitrage_settings()
        fee = float(arb.get("stocks_reg_fee_percent", 0.05))
        spread = float(arb.get("stocks_bid_ask_spread_percent", 0.20))
        haircut = fee + spread
        gross = 40.0
        net = max(0.0, gross - haircut)
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "Staffing spread", "Agency", "Client", 25.0, 35.0, net,
                f"demo – fee realism applied (-{haircut:.2f}%)"
            ), OpportunityCategory.STOCKS),
        ]


# ─── Sports providers ────────────────────────────────────────────────────────

class MatchedBettingProvider(BaseProvider):
    """Matched betting (bonus vs exchange)."""

    def fetch_opportunities(self) -> List[Opportunity]:
        arb = get_arbitrage_settings()
        vig = float(arb.get("sports_vig_percent", 2.0))
        gross = 2.4
        net = max(0.0, gross - vig)
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "Bonus bet hedge", "Bookmaker", "Exchange", 2.10, 2.05, net,
                f"demo – vig filter applied (-{vig:.2f}%)"
            ), OpportunityCategory.SPORTS),
        ]


class VipLoyaltyArbProvider(BaseProvider):
    """VIP loyalty arbitrage."""

    def fetch_opportunities(self) -> List[Opportunity]:
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "VIP rebate vs standard", "VIP account", "Standard", 1.95, 2.00, 2.56,
                "demo – loyalty rebates"
            ), OpportunityCategory.SPORTS),
        ]


class EarlyPayoutHedgeProvider(BaseProvider):
    """Early payout hedge."""

    def fetch_opportunities(self) -> List[Opportunity]:
        arb = get_arbitrage_settings()
        vig = float(arb.get("sports_vig_percent", 2.0))
        gross = 8.3
        net = max(0.0, gross - vig)
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "Early cash-out vs hold", "Early payout", "Full odds", 1.80, 1.95, net,
                f"demo – vig filter applied (-{vig:.2f}%)"
            ), OpportunityCategory.SPORTS),
        ]


class AccountFarmingProvider(BaseProvider):
    """Account farming (bonus churn)."""

    def fetch_opportunities(self) -> List[Opportunity]:
        return [
            Opportunity.from_generic_dict(_demo_opp(
                "Sign-up bonus EV", "New account", "Qualifying bet", 1.0, 1.15, 15.0,
                "demo – bonus EV"
            ), OpportunityCategory.SPORTS),
        ]
