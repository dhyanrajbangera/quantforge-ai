"""FastAPI service exposing reproducible synthetic research demonstrations."""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from quantforge import __version__
from quantforge.ai.feature_engineering import features, next_return_labels
from quantforge.ai.anomaly_detection import detect
from quantforge.ai.regime_classification import classify_regimes
from quantforge.backtesting.backtest_engine import run_backtest
from quantforge.core.data_models import Order, Side
from quantforge.market.order_book import OrderBook
from quantforge.market.trade_generator import synthetic_bars
from quantforge.quant.statistics import returns
from quantforge.risk.risk_manager import RiskManager
from quantforge.strategies.mean_reversion import MeanReversionStrategy
from quantforge.strategies.momentum import MomentumStrategy
from quantforge.strategies.statistical_arbitrage import PairSpread

app=FastAPI(title="QUANTFORGE AI",description="Research and paper simulation API; no brokerage connectivity.",version=__version__)
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:5173","http://127.0.0.1:5173"],
                   allow_credentials=False,allow_methods=["GET","POST"],allow_headers=["Content-Type"])


def _bars(count: int=300): return synthetic_bars(count=count,seed=7)


@app.get("/api/health")
def health(): return {"status":"ok","version":__version__,"mode":"synthetic research / paper simulation","brokerage_connected":False}


@app.get("/api/market")
def market(count: int=300):
    if not 20<=count<=5000: raise HTTPException(400,"count must be between 20 and 5000")
    bars=_bars(count)
    return {"source":"deterministic synthetic data","symbol":bars[0].symbol,
            "bars":[{"timestamp":b.timestamp.isoformat(),"open":b.open,"high":b.high,"low":b.low,"close":b.close,"volume":b.volume} for b in bars]}


@app.get("/api/orderbook")
def orderbook():
    book=OrderBook("QF-DEMO"); now=_bars(1)[0].timestamp
    for i in range(1,6):
        book.submit(Order(f"bid-{i}","QF-DEMO",Side.BUY,10*i,now,100-i*.1))
        book.submit(Order(f"ask-{i}","QF-DEMO",Side.SELL,8*i,now,100+i*.1))
    return {"source":"simulated resting orders","best_bid":book.best_bid,"best_ask":book.best_ask,
            "spread":book.spread,"depth":book.depth(5)}


@app.get("/api/strategies")
def strategies():
    bars=_bars(300)
    output=[]
    for strategy in (MomentumStrategy(8,24),MeanReversionStrategy(24,1.7)):
        result=run_backtest(bars,strategy)
        output.append({"name":strategy.name,"metrics":result["metrics"],"trades":len(result["trades"]),"equity":result["equity"]})
    pair=PairSpread(20)
    output.append({"name":"statistical_arbitrage_demo","description":"Pair spread utility; no historical pair dataset is bundled","sample":pair.on_prices(102,100)})
    return {"source":"deterministic synthetic data","strategies":output}


@app.get("/api/backtest")
def backtest(strategy: str="momentum",count: int=300):
    bars=_bars(count)
    selected=MomentumStrategy(8,24) if strategy=="momentum" else MeanReversionStrategy(24,1.7) if strategy=="mean_reversion" else None
    if selected is None: raise HTTPException(400,"strategy must be momentum or mean_reversion")
    result=run_backtest(bars,selected)
    return {"source":"deterministic synthetic data","strategy":strategy,"metrics":result["metrics"],"equity":result["equity"],"trades":result["trades"]}


@app.get("/api/analytics")
def analytics():
    bars=_bars(); closes=[b.close for b in bars]; rets=returns(closes)
    return {"source":"deterministic synthetic data","observations":len(bars),
            "return_mean":sum(rets)/len(rets),"return_volatility_annualized":(__import__('statistics').pstdev(rets)*(252**.5)),
            "anomalies":sum(detect(rets)),"features":features(bars)[-1]}


@app.get("/api/ai")
def ai_research():
    bars=_bars(); rows=features(bars); labels=next_return_labels(bars)
    regimes=classify_regimes([b.close for b in bars])
    boundary=int(len(bars)*.8)
    return {"mode":"research only","prediction_claim":"No reliable future price prediction is claimed.",
            "feature_rows":len(rows),"chronological_train_rows":boundary,"chronological_test_rows":len(bars)-boundary,
            "split":"first 80% train, final 20% test; no shuffling","model_baselines":["Random Forest","Histogram Gradient Boosting"],
            "regime_counts":{label:regimes.count(label) for label in sorted(set(x for x in regimes if x is not None))},
            "target":"next-bar return labels, for offline experiments only","sample_next_return_label":labels[-2]}


@app.get("/api/risk")
def risk():
    bars=_bars(); result=run_backtest(bars,MomentumStrategy(8,24)); metrics=result["metrics"]
    manager=RiskManager()
    allowed,reason=manager.validate_target("QF-DEMO",1.0,{}, {"QF-DEMO":bars[-1].close})
    equity_ok,equity_reason=manager.validate_equity(result["equity"])
    rets=[b/a-1 for a,b in zip(result["equity"],result["equity"][1:])]
    vol_ok,vol_reason=manager.validate_returns(rets)
    return {"source":"synthetic backtest","metrics":metrics,"position_check":{"allowed":allowed,"reason":reason},
            "drawdown_check":{"allowed":equity_ok,"reason":equity_reason},"limits":{"max_position_units":manager.limits.max_position_units,
            "max_gross_exposure":manager.limits.max_gross_exposure,"max_drawdown":manager.limits.max_drawdown,
            "max_annualized_volatility":manager.limits.max_annualized_volatility},
            "volatility_check":{"allowed":vol_ok,"reason":vol_reason}}


@app.get("/api/experiments")
def experiments():
    return {"runs":[{"name":"synthetic-momentum-demo","seed":7,"method":"chronological candle replay; next-bar fills",
                    "metrics":run_backtest(_bars(),MomentumStrategy(8,24))["metrics"],"reproducible":True}],
            "note":"Example run is recomputed from the checked-in deterministic generator; it is not a persisted or live trading result."}


@app.get("/api/system")
def system():
    import platform
    return {"status":"operational","python":platform.python_version(),"framework_version":__version__,
            "execution_mode":"simulation only","external_market_feeds":False,"brokerage_connectors":False}
