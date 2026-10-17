"""Configuration management for the Arbitrage Engine"""

import os
import yaml
from pathlib import Path
from typing import Any, Dict
from dotenv import load_dotenv


class Config:
    """Configuration manager that loads settings from YAML and environment variables"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """
        Initialize configuration
        
        Args:
            config_path: Path to the main configuration YAML file
        """
        # Load environment variables
        load_dotenv()
        
        # Load YAML configuration
        self.config_path = Path(config_path)
        self.config = self._load_yaml(self.config_path)
        
        # Load exchange configuration
        exchange_config_path = self.config_path.parent / "exchanges.yaml"
        self.exchanges = self._load_yaml(exchange_config_path)
        
        # Override with environment variables where applicable
        self._apply_env_overrides()
    
    def _load_yaml(self, path: Path) -> Dict[str, Any]:
        """Load YAML configuration file"""
        if not path.exists():
            raise FileNotFoundError(f"Configuration file not found: {path}")
        
        with open(path, 'r') as f:
            return yaml.safe_load(f)
    
    def _apply_env_overrides(self):
        """Override configuration with environment variables"""
        # AI settings
        if os.getenv('LM_STUDIO_BASE_URL'):
            self.config['ai']['base_url'] = os.getenv('LM_STUDIO_BASE_URL')
        if os.getenv('LM_STUDIO_MODEL'):
            self.config['ai']['model'] = os.getenv('LM_STUDIO_MODEL')
        
        # Hummingbot settings
        if os.getenv('HUMMINGBOT_API_URL'):
            self.config['hummingbot']['api_url'] = os.getenv('HUMMINGBOT_API_URL')
        
        # Trading settings
        if os.getenv('DRY_RUN_MODE'):
            self.config['trading']['dry_run'] = os.getenv('DRY_RUN_MODE').lower() == 'true'
        if os.getenv('MIN_PROFIT_THRESHOLD'):
            self.config['trading']['min_profit_percent'] = float(os.getenv('MIN_PROFIT_THRESHOLD'))
        if os.getenv('MAX_POSITION_SIZE_USD'):
            self.config['trading']['max_position_size_usd'] = float(os.getenv('MAX_POSITION_SIZE_USD'))
        if os.getenv('MAX_DAILY_LOSS_USD'):
            self.config['trading']['max_daily_loss_usd'] = float(os.getenv('MAX_DAILY_LOSS_USD'))
        
        # Logging
        if os.getenv('LOG_LEVEL'):
            self.config['logging']['level'] = os.getenv('LOG_LEVEL')
        if os.getenv('LOG_FILE'):
            self.config['logging']['file'] = os.getenv('LOG_FILE')
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation
        
        Args:
            key: Configuration key (e.g., 'ai.model')
            default: Default value if key not found
            
        Returns:
            Configuration value
        """
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def get_exchange_config(self, exchange_name: str) -> Dict[str, Any]:
        """Get configuration for a specific exchange"""
        exchanges = self.exchanges.get('exchanges', {})
        return exchanges.get(exchange_name, {})
    
    def get_enabled_exchanges(self) -> list:
        """Get list of enabled exchanges"""
        exchanges = self.exchanges.get('exchanges', {})
        return [name for name, config in exchanges.items() if config.get('enabled', False)]
    
    def is_dry_run(self) -> bool:
        """Check if running in dry-run mode"""
        return self.config.get('trading', {}).get('dry_run', True)
    
    def get_api_key(self, exchange: str) -> tuple:
        """
        Get API credentials for an exchange from environment variables
        
        Args:
            exchange: Exchange name (e.g., 'binance')
            
        Returns:
            Tuple of (api_key, api_secret)
        """
        exchange_upper = exchange.upper()
        api_key = os.getenv(f'{exchange_upper}_API_KEY')
        api_secret = os.getenv(f'{exchange_upper}_API_SECRET')
        return api_key, api_secret
