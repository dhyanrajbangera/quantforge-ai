"""Direct research route-function checks; HTTP contract is declared by FastAPI."""
import pytest
from unittest.mock import patch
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
    assert isinstance(main.experiments()["runs"],list)
    assert main.system()["brokerage_connectors"] is False


def test_api_rejects_invalid_query_parameters():
    with pytest.raises(HTTPException): main.market(1)
    with pytest.raises(HTTPException): main.backtest("unknown")


def test_openapi_exposes_only_read_only_research_routes():
    schema=main.app.openapi()
    assert len(schema["paths"])==17
    assert "post" in schema["paths"]["/api/orderbook/orders"]
    assert "post" in schema["paths"]["/api/ai/compare"]
    assert "post" in schema["paths"]["/api/backtest/run"]
    assert "post" in schema["paths"]["/api/auth/google"]


def test_research_api_requires_a_google_session():
    class FakeRequest:
        class URL: path="/api/orderbook"
        url=URL()
        session={}
    with pytest.raises(HTTPException) as denied:
        main.require_authenticated_user(FakeRequest())
    assert denied.value.status_code==401
    FakeRequest.session={"user":{"email":"verified@example.test"}}
    assert main.require_authenticated_user(FakeRequest()) is None


def test_google_signin_verifies_audience_nonce_and_email(monkeypatch):
    class FakeRequest:
        session={"old":"session"}
    monkeypatch.setattr(main,"GOOGLE_CLIENT_ID","demo-client.apps.googleusercontent.com")
    claims={"sub":"google-subject","email":"researcher@example.test","name":"Researcher",
            "picture":"https://example.test/avatar.png","email_verified":True,"nonce":"n"*36}
    with patch("google.oauth2.id_token.verify_oauth2_token",return_value=claims) as verify:
        result=main.google_sign_in(main.GoogleCredential(credential="g"*200,nonce="n"*36),FakeRequest())
    assert result["authenticated"] is True
    assert FakeRequest.session["user"]["email"]=="researcher@example.test"
    verify.assert_called_once()
    with patch("google.oauth2.id_token.verify_oauth2_token",return_value={**claims,"nonce":"other"}):
        with pytest.raises(HTTPException) as denied:
            main.google_sign_in(main.GoogleCredential(credential="g"*200,nonce="n"*36),FakeRequest())
    assert denied.value.status_code==401


def test_exchange_orders_match_and_reset():
    main.reset_simulated_book()
    request=main.OrderInput(side="buy",order_type="market",quantity=2)
    result=main.place_simulated_order(request)
    assert result["order"]["status"]=="filled"
    assert result["fills"][0]["price"]==100.1
    limit=main.OrderInput(side="buy",order_type="limit",quantity=3,limit_price=98)
    resting=main.place_simulated_order(limit)
    assert resting["order"]["status"]=="resting"
    assert any(price==98 for price,_ in resting["depth"]["bids"])
    assert main.reset_simulated_book()["best_bid"]==99.9
