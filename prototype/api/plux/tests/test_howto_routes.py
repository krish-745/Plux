from fastapi import FastAPI
from fastapi.testclient import TestClient

from prototype.api.support import router
from support_data.loader import load_howtos


def test_guide_catalogue_and_missing_guide():
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)
    guides = client.get("/api/howtos").json()
    assert len(guides) == 22
    assert guides == load_howtos()
    assert client.get("/api/howtos/internship-noc").json()["id"] == "internship-noc"
    assert client.get("/api/howtos/missing").status_code == 404
