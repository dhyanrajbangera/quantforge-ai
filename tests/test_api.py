"""Direct research route-function checks; HTTP contract is declared by FastAPI."""
import pytest
from fastapi import HTTPException
from quantforge.api import main


def test_read_only_research_endpoints_return_computed_data():
    assert main.health()["brokerage_connected"] is False
    assert len(main.market(25)["bars"])==25
    book=main.orderbook(); assert book["best_bid"] < book["best_ask"]
    assert len(main.strategies()["strategies"])==3
    assert main.backtest("momentum",30)["metrics"]["final_equity"]>0
    assert main.analytics()["observations"]==300
    assert main.ai_research()["chronological_test_rows"]==60
    assert "limits" in main.risk()
    assert main.experiments()["runs"]
    assert main.system()["brokerage_connectors"] is False


def test_api_rejects_invalid_query_parameters():
    with pytest.raises(HTTPException): main.market(1)
    with pytest.raises(HTTPException): main.backtest("unknown")


def test_openapi_exposes_only_read_only_research_routes():
    schema=main.app.openapi()
    paths={path: list(operations) for path,operations in schema["paths"].items()}
    assert len(paths)==10
    assert all(methods==["get"] for methods in paths.values())
