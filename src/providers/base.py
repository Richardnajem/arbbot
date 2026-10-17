"""Base provider interface for arbitrage opportunities."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List

from ..models.opportunity import Opportunity


class BaseProvider(ABC):
    """Abstract base for arbitrage opportunity providers."""

    @abstractmethod
    def fetch_opportunities(self) -> List[Opportunity]:
        """Fetch opportunities. Implementations should handle timeouts and errors gracefully."""
        pass

    def get_name(self) -> str:
        return self.__class__.__name__
