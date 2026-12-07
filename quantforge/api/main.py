"""FastAPI service exposing reproducible synthetic and user-supplied research workflows."""
from datetime import datetime
from pathlib import Path
import os
import secrets
from typing import Literal
from fastapi import Depends, FastAPI, HTTPException, Request as WebRequest
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from pydantic import BaseModel, Field

from quantforge import __version__
from quantforge.ai.feature_engineering import features, next_return_labels
from quantforge.ai.anomaly_detection import detect
from quantforge.ai.regime_classification import classify_regimes
from quantforge.ai.model_training import compare_baselines
from quantforge.ai.model_evaluation import read_experiments, record
from quantforge.backtesting.backtest_engine import run_backtest
from quantforge.core.data_models import Order, Side
from quantforge.market.order_book import OrderBook
from quantforge.market.trade_generator import synthetic_bars
from quantforge.quant.statistics import returns
from quantforge.risk.risk_manager import RiskManager
from quantforge.strategies.mean_reversion import MeanReversionStrategy
from quantforge.strategies.momentum import MomentumStrategy
from quantforge.strategies.statistical_arbitrage import PairSpread

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

GOOGLE_CLIENT_ID=os.getenv("GOOGLE_CLIENT_ID","").strip()
_PUBLIC_PATHS={"/api/health","/api/auth/status","/api/auth/google","/api/auth/logout"}


def require_authenticated_user(request: WebRequest) -> None:
    if request.url.path not in _PUBLIC_PATHS and not request.session.get("user"):
        raise HTTPException(status_code=401,detail="Sign in to access the research workspace.")

app=FastAPI(title="QUANTFORGE AI",description="Research and paper simulation API; no brokerage connectivity.",
            version=__version__,dependencies=[Depends(require_authenticated_user)])
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:5173","http://127.0.0.1:5173"],
                   allow_credentials=True,allow_methods=["GET","POST"],allow_headers=["Content-Type"])
app.add_middleware(SessionMiddleware,secret_key=os.getenv("SESSION_SECRET") or secrets.token_urlsafe(32),
                   session_cookie="qf_session",max_age=12*60*60,same_site="lax",
                   https_only=os.getenv("COOKIE_HTTPS_ONLY","false").lower()=="true")


def _bars(count: int=300): return synthetic_bars(count=count,seed=7)


class BarInput(BaseModel):
    timestamp: datetime
    open: float = Field(gt=0)
    high: float = Field(gt=0)
    low: float = Field(gt=0)
    close: float = Field(gt=0)
    volume: float = Field(ge=0)
    symbol: str = "QF-UPLOAD"


class OrderInput(BaseModel):
    side: Literal["buy","sell"]
    order_type: Literal["market","limit"]
    quantity: float = Field(gt=0,le=1_000_000)
    limit_price: float | None = Field(default=None,gt=0)


class GoogleCredential(BaseModel):
    credential: str = Field(min_length=100,max_length=10000)
    nonce: str = Field(min_length=20,max_length=100)


@app.get("/api/auth/status")
def auth_status(request: WebRequest):
    return {"authenticated":bool(request.session.get("user")),"user":request.session.get("user")}


@app.post("/api/auth/google")
def google_sign_in(payload: GoogleCredential,request: WebRequest):
    if not GOOGLE_CLIENT_ID:
        raise HTTPException(503,"Google sign-in is not configured on this server.")
    try:
        from google.auth.transport.requests import Request as GoogleRequest
        from google.oauth2 import id_token
        claims=id_token.verify_oauth2_token(payload.credential,GoogleRequest(),audience=GOOGLE_CLIENT_ID)
    except (ImportError,ValueError) as exc:
        raise HTTPException(401,"Google could not verify this sign-in. Please try again.") from exc
    except Exception as exc:
        raise HTTPException(503,"Google identity verification is temporarily unavailable.") from exc
    if not claims.get("email_verified") or not claims.get("sub"):
        raise HTTPException(401,"A verified Google account is required.")
    if claims.get("nonce")!=payload.nonce:
        raise HTTPException(401,"Google sign-in nonce did not match. Please try again.")
    user={"id":claims["sub"],"email":claims.get("email",""),
          "name":claims.get("name") or claims.get("email","QUANTFORGE researcher"),
          "picture":claims.get("picture")}
    request.session.clear()
    request.session["user"]=user
    return {"authenticated":True,"user":user}


@app.post("/api/auth/logout")
def google_sign_out(request: WebRequest):
    request.session.clear()
    return {"authenticated":False}


class ResearchInput(BaseModel):
    source: Literal["synthetic","csv"] = "synthetic"
    count: int = Field(default=300,ge=60,le=5000)
    bars: list[BarInput] | None = None
    train_fraction: float = Field(default=.8,gt=.5,lt=.95)
    seed: int = 7


class BacktestInput(BaseModel):
    strategy: Literal["momentum","mean_reversion"] = "momentum"
    starting_cash: float = Field(default=100_000,gt=0,le=100_000_000)
    source: Literal["synthetic","csv"] = "synthetic"
    count: int = Field(default=300,ge=20,le=5000)
    bars: list[BarInput] | None = None


def _resolve_bars(source: str, count: int, input_bars: list[BarInput] | None, *, minimum: int=20):
    if source=="synthetic":
        if input_bars: raise HTTPException(400,"bars must be omitted for synthetic data")
        return _bars(count)
    if not input_bars or len(input_bars)<minimum:
        raise HTTPException(400,f"CSV data must contain at least {minimum} valid bars")
    try:
        resolved=[Bar(item.symbol,item.timestamp,item.open,item.high,item.low,item.close,item.volume) for item in input_bars]
    except ValueError as exc: raise HTTPException(422,str(exc)) from exc
    if any(b.timestamp<=a.timestamp for a,b in zip(resolved,resolved[1:])):
        raise HTTPException(422,"bar timestamps must be strictly chronological")
    if len({bar.symbol for bar in resolved})!=1:
        raise HTTPException(422,"one-symbol datasets are supported per run")
    if len(resolved)>5000: raise HTTPException(413,"maximum dataset size is 5000 bars")
    return resolved


def _fresh_book() -> OrderBook:
    book=OrderBook("QF-DEMO"); now=_bars(1)[0].timestamp
    for i in range(1,6):
        book.submit(Order(f"seed-bid-{i}","QF-DEMO",Side.BUY,10*i,now,100-i*.1))
        book.submit(Order(f"seed-ask-{i}","QF-DEMO",Side.SELL,8*i,now,100+i*.1))
    return book


_book=_fresh_book()


def _book_state() -> dict:
    return {"source":"interactive in-memory simulated exchange","symbol":_book.symbol,
            "best_bid":_book.best_bid,"best_ask":_book.best_ask,"spread":_book.spread,"depth":_book.depth(10)}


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
    return _book_state()


@app.post("/api/orderbook/orders")
def place_simulated_order(request: OrderInput):
    """Submit an order to the process-local simulated book; never routes outside this process."""
    global _book
    if request.order_type=="limit" and request.limit_price is None:
        raise HTTPException(422,"limit orders require limit_price")
    if request.order_type=="market" and request.limit_price is not None:
        raise HTTPException(422,"market orders cannot have limit_price")
    now=datetime.now().astimezone()
    order=Order(f"sim-{int(now.timestamp()*1_000_000)}",_book.symbol,Side(request.side),request.quantity,now,
                request.limit_price if request.order_type=="limit" else None)
    fills=_book.submit(order); filled=sum(item.quantity for item in fills)
    remaining=max(0.0,request.quantity-filled)
    state=_book_state()
    return {**state,"order":{"order_id":order.order_id,"side":request.side,"type":request.order_type,
            "quantity":request.quantity,"limit_price":request.limit_price,"filled_quantity":filled,
            "remaining_quantity":remaining,"status":"filled" if remaining<1e-9 else "resting" if request.order_type=="limit" else "unfilled remainder canceled"},
            "fills":[{"price":fill.price,"quantity":fill.quantity,"side":fill.side.value} for fill in fills]}


@app.post("/api/orderbook/reset")
def reset_simulated_book():
    """Reset process-local book state to the deterministic demo depth."""
    global _book
    _book=_fresh_book()
    return _book_state()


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
    if not 20<=count<=5000: raise HTTPException(400,"count must be between 20 and 5000")
    bars=_bars(count)
    selected=MomentumStrategy(8,24) if strategy=="momentum" else MeanReversionStrategy(24,1.7) if strategy=="mean_reversion" else None
    if selected is None: raise HTTPException(400,"strategy must be momentum or mean_reversion")
    result=run_backtest(bars,selected)
    return {"source":"deterministic synthetic data","strategy":strategy,"metrics":result["metrics"],"equity":result["equity"],"trades":result["trades"]}


@app.post("/api/backtest/run")
def run_configured_backtest(request: BacktestInput):
    bars=_resolve_bars(request.source,request.count,request.bars)
    strategy=MomentumStrategy(8,24) if request.strategy=="momentum" else MeanReversionStrategy(24,1.7)
    result=run_backtest(bars,strategy,starting_cash=request.starting_cash)
    peak=request.starting_cash; drawdown=[]
    for value in result["equity"]:
        peak=max(peak,value); drawdown.append((peak-value)/peak)
    return {"source":"deterministic synthetic data" if request.source=="synthetic" else "uploaded OHLCV CSV",
            "strategy":request.strategy,"metrics":result["metrics"],"equity":result["equity"],
            "drawdown":drawdown,"trades":result["trades"],"bars_processed":len(bars)}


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


@app.post("/api/ai/compare")
def compare_ai_models(request: ResearchInput):
    bars=_resolve_bars(request.source,request.count,request.bars,minimum=60)
    try: result=compare_baselines(bars,train_fraction=request.train_fraction,seed=request.seed)
    except RuntimeError as exc: raise HTTPException(503,str(exc)) from exc
    except ValueError as exc: raise HTTPException(422,str(exc)) from exc
    metrics={model["name"]:model["metrics"] for model in result["models"]}
    run=record(f"tree-model-comparison-{request.source}",request.seed,
               {f"{model}_{metric}":value for model,scores in metrics.items() for metric,value in scores.items()},
               directory="datasets/experiments")
    return {"source":"seeded synthetic data" if request.source=="synthetic" else "uploaded historical CSV",
            "seed":request.seed,"run_id":run.created_at,**result}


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
    return {"runs":read_experiments("datasets/experiments"),
            "note":"Completed model comparison runs from this application instance. No run is a forecast."}


@app.get("/api/system")
def system():
    import platform
    return {"status":"operational","python":platform.python_version(),"framework_version":__version__,
            "execution_mode":"simulation only","external_market_feeds":False,"brokerage_connectors":False}
