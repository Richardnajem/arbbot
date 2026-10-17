"""Arbitrage opportunity detection across multiple exchanges"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
import ccxt


class ArbitrageDetector:
    """Detects arbitrage opportunities across multiple cryptocurrency exchanges"""
    
    def __init__(
        self,
        exchanges_config: Dict[str, Any],
        trading_pairs: List[str],
        min_spread_percent: float = 0.3,
        include_fees: bool = True
    ):
        """
        Initialize arbitrage detector
        
        Args:
            exchanges_config: Dictionary of exchange configurations
            trading_pairs: List of trading pairs to monitor
            min_spread_percent: Minimum spread percentage to consider
            include_fees: Whether to include fees in calculations
        """
        self.exchanges_config = exchanges_config
        self.trading_pairs = trading_pairs
        self.min_spread_percent = min_spread_percent
        self.include_fees = include_fees
        
        self.logger = logging.getLogger(__name__)
        self.exchanges = {}
        
        # Initialize CCXT exchange instances
        self._initialize_exchanges()
    
    def _initialize_exchanges(self):
        """Initialize CCXT exchange instances. Tries fallback ids if CCXT renamed (e.g. coinbasepro -> coinbase)."""
        fallbacks = {"coinbasepro": "coinbase", "coinbase": "coinbasepro"}
        for exchange_name, config in self.exchanges_config.items():
            if not config.get('enabled', False):
                continue
            ccxt_id = config.get('ccxt_id', exchange_name)
            exchange_class = None
            for candidate in [ccxt_id, fallbacks.get(ccxt_id)]:
                if candidate is None:
                    continue
                try:
                    exchange_class = getattr(ccxt, candidate)
                    break
                except AttributeError:
                    continue
            if exchange_class is None:
                self.logger.error(f"Failed to initialize exchange {exchange_name}: ccxt has no '{ccxt_id}'")
                continue
            try:
                self.exchanges[exchange_name] = exchange_class({
                    'enableRateLimit': True,
                    'timeout': 10000,
                })
                self.logger.info(f"Initialized exchange: {exchange_name}")
            except Exception as e:
                self.logger.error(f"Failed to initialize exchange {exchange_name}: {e}")
    
    def scan_opportunities(self) -> List[Dict[str, Any]]:
        """
        Scan all exchanges for arbitrage opportunities
        
        Returns:
            List of arbitrage opportunities
        """
        opportunities = []
        
        for pair in self.trading_pairs:
            try:
                # Get prices from all exchanges
                prices = self._fetch_prices_for_pair(pair)
                
                if len(prices) < 2:
                    continue
                
                # Find arbitrage opportunities
                pair_opportunities = self._find_opportunities(pair, prices)
                opportunities.extend(pair_opportunities)
                
            except Exception as e:
                self.logger.error(f"Error scanning pair {pair}: {e}")
        
        # Sort by net profit percentage
        opportunities.sort(key=lambda x: x.get('net_profit_percent', 0), reverse=True)
        
        return opportunities

    def scan_opportunities_with_prices(
        self,
        prices_by_pair: Dict[str, Dict[str, Dict[str, Any]]],
        *,
        depth_check: bool = False,
        max_position_usd: float = 250.0,
        min_depth_usd: float = 100.0,
        orderbook_limit: int = 20,
    ) -> List[Dict[str, Any]]:
        """Scan using a caller-supplied price map.

        `prices_by_pair[pair][exchange]` must provide at least `bid` and `ask`.
        When `depth_check` is enabled, order books are used to estimate executable size/profit.
        """
        opportunities: List[Dict[str, Any]] = []
        for pair, prices in (prices_by_pair or {}).items():
            try:
                if len(prices) < 2:
                    continue
                for opp in self._find_opportunities(pair, prices):
                    if depth_check:
                        opp = self._apply_depth_and_profit(
                            opp,
                            max_position_usd=max_position_usd,
                            min_depth_usd=min_depth_usd,
                            orderbook_limit=orderbook_limit,
                        )
                        if not opp:
                            continue
                    opportunities.append(opp)
            except Exception as e:
                self.logger.debug("scan_opportunities_with_prices error for %s: %s", pair, e)

        opportunities.sort(key=lambda x: x.get("net_profit_percent", 0), reverse=True)
        return opportunities
    
    def _fetch_prices_for_pair(self, pair: str) -> Dict[str, Dict[str, Any]]:
        """
        Fetch current prices for a trading pair from all exchanges
        
        Args:
            pair: Trading pair (e.g., 'BTC/USDT')
            
        Returns:
            Dictionary mapping exchange name to price data
        """
        prices = {}
        
        # Convert pair format if needed (BTC/USDT -> BTC-USDT for some exchanges)
        for exchange_name, exchange in self.exchanges.items():
            try:
                # Fetch ticker
                ticker = exchange.fetch_ticker(pair)
                
                if ticker and ticker.get('bid') and ticker.get('ask'):
                    prices[exchange_name] = {
                        'bid': ticker['bid'],
                        'ask': ticker['ask'],
                        'last': ticker.get('last', ticker['bid']),
                        'volume': ticker.get('baseVolume', 0),
                        'timestamp': ticker.get('timestamp', datetime.now().timestamp() * 1000)
                    }
                    
            except Exception as e:
                self.logger.debug(f"Could not fetch {pair} from {exchange_name}: {e}")
        
        return prices
    
    def _find_opportunities(
        self,
        pair: str,
        prices: Dict[str, Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Find arbitrage opportunities for a trading pair
        
        Args:
            pair: Trading pair
            prices: Price data from multiple exchanges
            
        Returns:
            List of opportunities
        """
        # Fast but robust: consider top-N best asks and top-N best bids,
        # then evaluate only those combinations (avoids full NxN scan).
        opportunities: List[Dict[str, Any]] = []

        asks: List[tuple[str, float]] = []
        bids: List[tuple[str, float]] = []
        for ex, d in prices.items():
            try:
                ask = float(d.get("ask") or 0)
                bid = float(d.get("bid") or 0)
            except Exception:
                continue
            if ask > 0:
                asks.append((ex, ask))
            if bid > 0:
                bids.append((ex, bid))

        if len(asks) < 2 or len(bids) < 2:
            return opportunities

        asks.sort(key=lambda x: x[1])          # cheapest first
        bids.sort(key=lambda x: x[1], reverse=True)  # highest first

        top_n = 3
        for buy_ex, _ in asks[:top_n]:
            for sell_ex, _ in bids[:top_n]:
                if buy_ex == sell_ex:
                    continue
                opp = self._calculate_opportunity(pair, buy_ex, sell_ex, prices)
                if opp:
                    opportunities.append(opp)

        return opportunities
    
    def _calculate_opportunity(
        self,
        pair: str,
        buy_exchange: str,
        sell_exchange: str,
        prices: Dict[str, Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """
        Calculate arbitrage opportunity between two exchanges
        
        Args:
            pair: Trading pair
            buy_exchange: Exchange to buy from
            sell_exchange: Exchange to sell on
            prices: Price data
            
        Returns:
            Opportunity details or None
        """
        buy_price = prices[buy_exchange]['ask']  # We buy at ask price
        sell_price = prices[sell_exchange]['bid']  # We sell at bid price
        
        # Calculate gross spread
        gross_spread_percent = ((sell_price - buy_price) / buy_price) * 100
        
        # Get fees
        buy_fee = self._get_fee(buy_exchange, 'taker')
        sell_fee = self._get_fee(sell_exchange, 'taker')
        
        # Calculate net profit after fees
        if self.include_fees:
            # Buy cost including fee
            buy_cost = buy_price * (1 + buy_fee)
            # Sell proceeds after fee
            sell_proceeds = sell_price * (1 - sell_fee)
            # Net profit
            net_profit_percent = ((sell_proceeds - buy_cost) / buy_cost) * 100
        else:
            net_profit_percent = gross_spread_percent
        
        # Check if opportunity meets minimum threshold
        if net_profit_percent < self.min_spread_percent:
            return None
        
        # Estimate liquidity (simplified)
        buy_liquidity = prices[buy_exchange].get('volume', 0) * buy_price
        sell_liquidity = prices[sell_exchange].get('volume', 0) * sell_price
        
        opportunity = {
            'pair': pair,
            'buy_exchange': buy_exchange,
            'sell_exchange': sell_exchange,
            'buy_price': buy_price,
            'sell_price': sell_price,
            'spread_percent': gross_spread_percent,
            'net_profit_percent': net_profit_percent,
            'buy_fee_percent': buy_fee * 100,
            'sell_fee_percent': sell_fee * 100,
            'buy_liquidity': buy_liquidity,
            'sell_liquidity': sell_liquidity,
            'timestamp': datetime.now().isoformat(),
            'estimated_profit_usd': 0  # Will be calculated based on position size
        }
        
        return opportunity
    
    def _get_fee(self, exchange_name: str, fee_type: str = 'taker') -> float:
        """
        Get trading fee for an exchange
        
        Args:
            exchange_name: Exchange name
            fee_type: 'maker' or 'taker'
            
        Returns:
            Fee as decimal (e.g., 0.001 for 0.1%)
        """
        config = self.exchanges_config.get(exchange_name, {})
        fees = config.get('fees', {})
        return fees.get(fee_type, 0.001)  # Default 0.1%
    
    def get_order_book_depth(
        self,
        exchange_name: str,
        pair: str,
        limit: int = 20
    ) -> Dict[str, List[List[float]]]:
        """
        Get order book depth for detailed liquidity analysis
        
        Args:
            exchange_name: Exchange name
            pair: Trading pair
            limit: Number of orders to fetch
            
        Returns:
            Order book with bids and asks
        """
        try:
            exchange = self.exchanges.get(exchange_name)
            if not exchange:
                return {'bids': [], 'asks': []}
            
            order_book = exchange.fetch_order_book(pair, limit)
            return {
                'bids': order_book.get('bids', []),
                'asks': order_book.get('asks', [])
            }
            
        except Exception as e:
            self.logger.error(f"Error fetching order book from {exchange_name}: {e}")
            return {'bids': [], 'asks': []}
    
    def calculate_executable_amount(
        self,
        opportunity: Dict[str, Any],
        max_position_usd: float
    ) -> Tuple[float, float]:
        """
        Calculate the maximum executable amount for an opportunity
        
        Args:
            opportunity: Arbitrage opportunity
            max_position_usd: Maximum position size in USD
            
        Returns:
            Tuple of (amount_in_base_currency, estimated_profit_usd)
        """
        buy_price = opportunity['buy_price']
        sell_price = opportunity['sell_price']
        net_profit_percent = opportunity['net_profit_percent']
        
        # Calculate amount based on max position size
        amount = max_position_usd / buy_price
        
        # Check liquidity constraints
        buy_liquidity = opportunity.get('buy_liquidity', float('inf'))
        sell_liquidity = opportunity.get('sell_liquidity', float('inf'))
        
        max_liquidity = min(buy_liquidity, sell_liquidity) * 0.1  # Use 10% of available liquidity
        max_amount_by_liquidity = max_liquidity / buy_price
        
        # Use the smaller amount
        executable_amount = min(amount, max_amount_by_liquidity)
        
        # Calculate estimated profit
        estimated_profit = executable_amount * buy_price * (net_profit_percent / 100)
        
        return executable_amount, estimated_profit

    def _avg_fill_price_from_book(
        self,
        side: str,
        book: Dict[str, List[List[float]]],
        notional_usd: float,
        ref_price: float,
    ) -> tuple[float | None, float]:
        """Compute average fill price for `notional_usd` using order book levels.

        Returns (avg_price or None, filled_notional_usd).
        """
        levels = book.get("asks" if side == "buy" else "bids", []) or []
        if not levels or ref_price <= 0:
            return None, 0.0

        remaining_quote = float(notional_usd)
        filled_quote = 0.0
        total_base = 0.0
        total_quote = 0.0

        for level in levels:
            try:
                price = float(level[0])
                qty_base = float(level[1])
            except Exception:
                continue
            if price <= 0 or qty_base <= 0:
                continue

            level_quote = qty_base * price
            take_quote = min(remaining_quote, level_quote)
            take_base = take_quote / price

            total_base += take_base
            total_quote += take_quote
            filled_quote += take_quote
            remaining_quote -= take_quote

            if remaining_quote <= 1e-9:
                break

        if total_base <= 0:
            return None, filled_quote

        avg_price = total_quote / total_base
        return avg_price, filled_quote

    def _apply_depth_and_profit(
        self,
        opp: Dict[str, Any],
        *,
        max_position_usd: float,
        min_depth_usd: float,
        orderbook_limit: int,
    ) -> Optional[Dict[str, Any]]:
        """Filter/update an opportunity using orderbook depth for a realistic executable estimate."""
        pair = opp.get("pair")
        buy_exchange = opp.get("buy_exchange")
        sell_exchange = opp.get("sell_exchange")
        if not pair or not buy_exchange or not sell_exchange:
            return None

        buy_price = float(opp.get("buy_price") or 0)
        sell_price = float(opp.get("sell_price") or 0)
        if buy_price <= 0 or sell_price <= 0:
            return None

        # Fetch order books (can be slow; caller controls via settings)
        buy_book = self.get_order_book_depth(buy_exchange, pair, limit=orderbook_limit)
        sell_book = self.get_order_book_depth(sell_exchange, pair, limit=orderbook_limit)

        buy_avg, buy_filled = self._avg_fill_price_from_book("buy", buy_book, max_position_usd, buy_price)
        sell_avg, sell_filled = self._avg_fill_price_from_book("sell", sell_book, max_position_usd, sell_price)
        filled = min(buy_filled, sell_filled)

        if filled < float(min_depth_usd):
            return None

        buy_fee = float(opp.get("buy_fee_percent", 0)) / 100.0
        sell_fee = float(opp.get("sell_fee_percent", 0)) / 100.0

        # Realistic net profit for the filled notional
        buy_cost = (buy_avg or buy_price) * (1 + buy_fee)
        sell_proceeds = (sell_avg or sell_price) * (1 - sell_fee)
        net_profit_percent = ((sell_proceeds - buy_cost) / buy_cost) * 100 if buy_cost > 0 else 0.0

        if net_profit_percent < self.min_spread_percent:
            return None

        opp = dict(opp)
        opp["net_profit_percent"] = net_profit_percent
        opp["estimated_profit_usd"] = filled * (net_profit_percent / 100.0)
        opp["buy_liquidity"] = filled
        opp["sell_liquidity"] = filled
        opp["timestamp"] = datetime.now().isoformat()
        opp["status"] = "live (depth-checked)"
        return opp
