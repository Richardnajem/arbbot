"""Hummingbot MCP (Model Context Protocol) client for trading execution"""

import requests
import logging
from typing import Dict, List, Optional, Any


class HummingbotMCPClient:
    """Client for interacting with Hummingbot via MCP server"""
    
    def __init__(
        self,
        api_url: str = "http://localhost:8000",
        timeout: int = 10
    ):
        """
        Initialize Hummingbot MCP client
        
        Args:
            api_url: Hummingbot API URL
            timeout: Request timeout in seconds
        """
        self.api_url = api_url.rstrip('/')
        self.timeout = timeout
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized Hummingbot MCP client with api_url={api_url}")
    
    def get_balances(self, exchange: Optional[str] = None) -> Dict[str, Any]:
        """
        Get account balances
        
        Args:
            exchange: Optional exchange name to filter balances
            
        Returns:
            Dictionary of balances by asset
        """
        try:
            endpoint = f"{self.api_url}/balances"
            params = {"exchange": exchange} if exchange else {}
            
            response = requests.get(endpoint, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            balances = response.json()
            self.logger.debug(f"Retrieved balances: {balances}")
            return balances
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Error fetching balances: {e}")
            return {}
    
    def get_ticker(self, exchange: str, pair: str) -> Dict[str, Any]:
        """
        Get current ticker data for a trading pair
        
        Args:
            exchange: Exchange name
            pair: Trading pair (e.g., 'BTC-USDT')
            
        Returns:
            Ticker data including bid, ask, last price
        """
        try:
            endpoint = f"{self.api_url}/ticker"
            params = {
                "exchange": exchange,
                "trading_pair": pair
            }
            
            response = requests.get(endpoint, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            ticker = response.json()
            return ticker
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Error fetching ticker for {exchange} {pair}: {e}")
            return {}
    
    def get_order_book(
        self,
        exchange: str,
        pair: str,
        depth: int = 20
    ) -> Dict[str, Any]:
        """
        Get order book data
        
        Args:
            exchange: Exchange name
            pair: Trading pair
            depth: Order book depth
            
        Returns:
            Order book with bids and asks
        """
        try:
            endpoint = f"{self.api_url}/order_book"
            params = {
                "exchange": exchange,
                "trading_pair": pair,
                "depth": depth
            }
            
            response = requests.get(endpoint, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            order_book = response.json()
            return order_book
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Error fetching order book for {exchange} {pair}: {e}")
            return {"bids": [], "asks": []}
    
    def place_order(
        self,
        exchange: str,
        pair: str,
        side: str,
        order_type: str,
        amount: float,
        price: Optional[float] = None,
        dry_run: bool = True
    ) -> Dict[str, Any]:
        """
        Place a trading order
        
        Args:
            exchange: Exchange name
            pair: Trading pair
            side: 'buy' or 'sell'
            order_type: 'limit' or 'market'
            amount: Order amount
            price: Order price (required for limit orders)
            dry_run: If True, simulate order without execution
            
        Returns:
            Order result
        """
        try:
            endpoint = f"{self.api_url}/order"
            
            payload = {
                "exchange": exchange,
                "trading_pair": pair,
                "side": side.lower(),
                "type": order_type.lower(),
                "amount": amount,
                "dry_run": dry_run
            }
            
            if price is not None:
                payload["price"] = price
            
            if dry_run:
                self.logger.info(f"[DRY RUN] Would place order: {payload}")
                return {
                    "success": True,
                    "order_id": "dry_run_" + str(hash(str(payload))),
                    "dry_run": True,
                    "message": "Dry run - order not executed"
                }
            
            response = requests.post(endpoint, json=payload, timeout=self.timeout)
            response.raise_for_status()
            
            result = response.json()
            self.logger.info(f"Order placed: {result}")
            return result
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Error placing order: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_open_orders(self, exchange: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get list of open orders
        
        Args:
            exchange: Optional exchange name to filter orders
            
        Returns:
            List of open orders
        """
        try:
            endpoint = f"{self.api_url}/orders"
            params = {"exchange": exchange, "status": "open"} if exchange else {"status": "open"}
            
            response = requests.get(endpoint, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            orders = response.json()
            return orders if isinstance(orders, list) else []
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Error fetching open orders: {e}")
            return []
    
    def cancel_order(self, exchange: str, order_id: str) -> Dict[str, Any]:
        """
        Cancel an open order
        
        Args:
            exchange: Exchange name
            order_id: Order ID to cancel
            
        Returns:
            Cancellation result
        """
        try:
            endpoint = f"{self.api_url}/order/{order_id}"
            params = {"exchange": exchange}
            
            response = requests.delete(endpoint, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            result = response.json()
            self.logger.info(f"Order cancelled: {result}")
            return result
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Error cancelling order {order_id}: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_trading_performance(self) -> Dict[str, Any]:
        """
        Get trading performance metrics
        
        Returns:
            Performance metrics including P&L, win rate, etc.
        """
        try:
            endpoint = f"{self.api_url}/performance"
            
            response = requests.get(endpoint, timeout=self.timeout)
            response.raise_for_status()
            
            performance = response.json()
            return performance
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Error fetching performance: {e}")
            return {}
    
    def test_connection(self) -> bool:
        """
        Test connection to Hummingbot API
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            endpoint = f"{self.api_url}/status"
            response = requests.get(endpoint, timeout=5)
            response.raise_for_status()
            
            self.logger.info("Successfully connected to Hummingbot API")
            return True
            
        except requests.exceptions.RequestException as e:
            self.logger.warning(f"Failed to connect to Hummingbot API: {e}")
            self.logger.info("Note: Hummingbot API may not be running. This is normal if using direct exchange connections.")
            return False
