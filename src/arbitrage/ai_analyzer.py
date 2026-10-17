"""AI-powered arbitrage opportunity analyzer"""

import logging
from typing import Dict, List, Optional, Any
from ..ai.qwen_client import QwenClient


class AIArbitrageAnalyzer:
    """Analyzes arbitrage opportunities using AI to make intelligent trading decisions"""
    
    def __init__(
        self,
        qwen_client: QwenClient,
        min_confidence: float = 0.6,
        max_risk_level: str = "MEDIUM"
    ):
        """
        Initialize AI analyzer
        
        Args:
            qwen_client: Qwen AI client instance
            min_confidence: Minimum confidence threshold for execution
            max_risk_level: Maximum acceptable risk level (LOW, MEDIUM, HIGH)
        """
        self.qwen_client = qwen_client
        self.min_confidence = min_confidence
        self.max_risk_level = max_risk_level
        
        self.risk_levels = {"LOW": 1, "MEDIUM": 2, "HIGH": 3}
        self.logger = logging.getLogger(__name__)
    
    def analyze_opportunity(
        self,
        opportunity: Dict[str, Any],
        market_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Analyze an arbitrage opportunity using AI
        
        Args:
            opportunity: Arbitrage opportunity details
            market_context: Optional market context data
            
        Returns:
            Analysis result with recommendation
        """
        self.logger.info(
            f"Analyzing opportunity: {opportunity['pair']} "
            f"{opportunity['buy_exchange']} -> {opportunity['sell_exchange']} "
            f"({opportunity['net_profit_percent']:.2f}%)"
        )
        
        # Get AI analysis
        ai_analysis = self.qwen_client.analyze_arbitrage_opportunity(
            opportunity, market_context
        )
        
        # Validate against our criteria
        decision = self._make_decision(opportunity, ai_analysis)
        
        # Combine results
        result = {
            **opportunity,
            'ai_analysis': ai_analysis,
            'final_decision': decision['action'],
            'decision_reasoning': decision['reasoning'],
            'should_execute': decision['should_execute']
        }
        
        self.logger.info(
            f"Analysis complete: {decision['action']} "
            f"(confidence: {ai_analysis.get('confidence', 0):.2f})"
        )
        
        return result
    
    def _make_decision(
        self,
        opportunity: Dict[str, Any],
        ai_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Make final trading decision based on AI analysis and risk parameters
        
        Args:
            opportunity: Opportunity details
            ai_analysis: AI analysis result
            
        Returns:
            Decision dictionary
        """
        recommendation = ai_analysis.get('recommendation', 'SKIP')
        confidence = ai_analysis.get('confidence', 0.0)
        risk_level = ai_analysis.get('risk_level', 'HIGH')
        
        # Check confidence threshold
        if confidence < self.min_confidence:
            return {
                'action': 'SKIP',
                'should_execute': False,
                'reasoning': f"Confidence {confidence:.2f} below threshold {self.min_confidence}"
            }
        
        # Check risk level
        if self.risk_levels.get(risk_level, 3) > self.risk_levels.get(self.max_risk_level, 2):
            return {
                'action': 'SKIP',
                'should_execute': False,
                'reasoning': f"Risk level {risk_level} exceeds maximum {self.max_risk_level}"
            }
        
        # Check AI recommendation
        if recommendation == 'SKIP':
            return {
                'action': 'SKIP',
                'should_execute': False,
                'reasoning': ai_analysis.get('reasoning', 'AI recommended to skip')
            }
        
        if recommendation == 'MONITOR':
            return {
                'action': 'MONITOR',
                'should_execute': False,
                'reasoning': 'AI recommended to monitor - opportunity needs more observation'
            }
        
        # EXECUTE recommendation
        return {
            'action': 'EXECUTE',
            'should_execute': True,
            'reasoning': ai_analysis.get('reasoning', 'AI approved for execution')
        }
    
    def batch_analyze(
        self,
        opportunities: List[Dict[str, Any]],
        market_context: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Analyze multiple opportunities and return sorted by priority
        
        Args:
            opportunities: List of arbitrage opportunities
            market_context: Optional market context
            
        Returns:
            List of analyzed opportunities sorted by execution priority
        """
        analyzed = []
        
        for opp in opportunities:
            try:
                result = self.analyze_opportunity(opp, market_context)
                analyzed.append(result)
            except Exception as e:
                self.logger.error(f"Error analyzing opportunity: {e}")
        
        # Sort by: should_execute (True first), then confidence, then profit
        analyzed.sort(
            key=lambda x: (
                x.get('should_execute', False),
                x.get('ai_analysis', {}).get('confidence', 0),
                x.get('net_profit_percent', 0)
            ),
            reverse=True
        )
        
        return analyzed
    
    def get_position_size_recommendation(
        self,
        opportunity: Dict[str, Any],
        ai_analysis: Dict[str, Any],
        max_position_usd: float
    ) -> float:
        """
        Get recommended position size based on AI analysis
        
        Args:
            opportunity: Opportunity details
            ai_analysis: AI analysis result
            max_position_usd: Maximum position size
            
        Returns:
            Recommended position size in USD
        """
        # Get AI's suggested position size percentage
        suggested_percent = ai_analysis.get('suggested_position_size_percent', 50)
        
        # Apply confidence scaling
        confidence = ai_analysis.get('confidence', 0.5)
        confidence_multiplier = confidence  # Scale by confidence
        
        # Apply risk level scaling
        risk_level = ai_analysis.get('risk_level', 'MEDIUM')
        risk_multipliers = {'LOW': 1.0, 'MEDIUM': 0.7, 'HIGH': 0.4}
        risk_multiplier = risk_multipliers.get(risk_level, 0.5)
        
        # Calculate final position size
        position_size = max_position_usd * (suggested_percent / 100) * confidence_multiplier * risk_multiplier
        
        # Ensure minimum and maximum bounds
        position_size = max(100, min(position_size, max_position_usd))  # Min $100, max as configured
        
        self.logger.debug(
            f"Position size calculation: base={max_position_usd}, "
            f"suggested%={suggested_percent}, confidence={confidence:.2f}, "
            f"risk={risk_level}, final=${position_size:.2f}"
        )
        
        return position_size
    
    def should_continue_trading(
        self,
        daily_pnl: float,
        max_daily_loss: float,
        consecutive_losses: int = 0
    ) -> tuple[bool, str]:
        """
        Determine if trading should continue based on performance
        
        Args:
            daily_pnl: Daily profit/loss in USD
            max_daily_loss: Maximum allowed daily loss
            consecutive_losses: Number of consecutive losing trades
            
        Returns:
            Tuple of (should_continue, reason)
        """
        # Check daily loss limit
        if daily_pnl < -abs(max_daily_loss):
            return False, f"Daily loss limit reached: ${daily_pnl:.2f}"
        
        # Check consecutive losses (circuit breaker)
        if consecutive_losses >= 5:
            return False, f"Too many consecutive losses: {consecutive_losses}"
        
        # Check if approaching loss limit (warning threshold at 80%)
        if daily_pnl < -abs(max_daily_loss) * 0.8:
            self.logger.warning(
                f"Approaching daily loss limit: ${daily_pnl:.2f} / ${-abs(max_daily_loss):.2f}"
            )
        
        return True, "Trading conditions normal"
