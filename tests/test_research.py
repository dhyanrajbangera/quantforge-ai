"""End-to-end deterministic research utilities tests."""
import unittest
import importlib.util
from quantforge.ai.feature_engineering import features, next_return_labels
from quantforge.ai.model_training import chronological_split
from quantforge.ai.model_training import compare_baselines
from quantforge.ai.regime_classification import classify_regimes
from quantforge.backtesting.backtest_engine import run_backtest
from quantforge.backtesting.walk_forward import walk_forward
from quantforge.core.data_models import Order, Side
from quantforge.execution.fill_engine import fill_on_next_bar
from quantforge.market.order_book import OrderBook
from quantforge.market.trade_generator import synthetic_bars
from quantforge.quant.statistics import bollinger, max_drawdown, moving_average, returns, sharpe
from quantforge.quant.statistics import describe_returns
from quantforge.risk.risk_manager import RiskLimits, RiskManager
from quantforge.strategies.momentum import MomentumStrategy


class ResearchTests(unittest.TestCase):
    def test_synthetic_generation_is_reproducible(self):
        self.assertEqual(synthetic_bars(count=10), synthetic_bars(count=10))

    def test_order_book_price_priority(self):
        now=synthetic_bars(count=1)[0].timestamp; book=OrderBook("QF-DEMO")
        book.submit(Order("ask1","QF-DEMO",Side.SELL,2,now,101))
        book.submit(Order("ask2","QF-DEMO",Side.SELL,3,now,100))
        fills=book.submit(Order("buy","QF-DEMO",Side.BUY,4,now,102))
        self.assertEqual([f.price for f in fills],[100,101]); self.assertEqual(sum(f.quantity for f in fills),4)

    def test_next_bar_fill_and_cost(self):
        bars=synthetic_bars(count=2); order=Order("x",bars[0].symbol,Side.BUY,2,bars[0].timestamp)
        fill=fill_on_next_bar(order,bars[1]); self.assertIsNotNone(fill); self.assertGreater(fill.price,bars[1].open)

    def test_quant_metrics_and_features(self):
        prices=[100,101,99,103,105]
        self.assertEqual(len(returns(prices)),4); self.assertEqual(moving_average(prices,2)[-1],104)
        self.assertEqual(len(bollinger(prices,3)["upper"]),5); self.assertGreater(max_drawdown([100,120,90]),0)
        self.assertGreater(sharpe([.01,-.01,.02]),0)
        self.assertEqual(describe_returns([.01,.02,.03])["count"],3)
        bars=synthetic_bars(count=8); self.assertEqual(len(features(bars)),8); self.assertIsNone(next_return_labels(bars)[-1])
        self.assertEqual(len(classify_regimes([100,101,102,101,103],window=3)),5)

    def test_chronological_splits_and_windows(self):
        split=chronological_split(10); self.assertEqual(split.train,tuple(range(8))); self.assertEqual(split.test,(8,9))
        windows=list(walk_forward(list(range(12)),5,2))
        self.assertEqual(windows[0],(list(range(5)),list(range(5,7))))

    def test_backtest_and_risk_gate(self):
        result=run_backtest(synthetic_bars(count=100),MomentumStrategy(3,8))
        self.assertEqual(len(result["equity"]),100); self.assertIn("max_drawdown",result["metrics"])
        risk=RiskManager(RiskLimits(max_position_units=1,max_gross_exposure=50,max_drawdown=.2))
        self.assertFalse(risk.validate_target("X",2,{}, {"X":10})[0])
        volatile=RiskManager(RiskLimits(max_annualized_volatility=.01))
        self.assertFalse(volatile.validate_returns([-.1,.1,-.1,.1])[0])

    def test_chronological_model_comparison_reports_real_test_scores(self):
        if importlib.util.find_spec("sklearn") is None:
            self.skipTest("install quantforge-ai[ml] to run model training")
        result=compare_baselines(synthetic_bars(count=120),seed=7)
        self.assertEqual(len(result["models"]),2)
        self.assertGreater(result["test_rows"],0)
        self.assertEqual(result["test_start"]>result["train_end"],True)
        self.assertTrue(all(0<=model["metrics"]["accuracy"]<=1 for model in result["models"]))
