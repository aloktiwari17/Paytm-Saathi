import io
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
from app.main import app
from app import team_main, store
from app.ai.loan.kfs import extract_kfs_k1_rules


def test_parenthesized_apr_is_not_nominal_interest():
    fields, _, _ = extract_kfs_k1_rules("Interest Rate (APR): 24%\nRate of interest: 18%")
    assert fields.apr_pct.value == 24
    assert fields.annual_interest_rate_pct.value == 18


def test_all_domains_share_app(monkeypatch, tmp_path):
    assert app is team_main.app
    monkeypatch.setenv("JWT_SECRET", "test" * 12)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'unified.db'}")
    monkeypatch.setattr(store, "_engine", None)
    with TestClient(app) as client:
        paths = client.get("/openapi.json").json()["paths"]
        for path in ["claims/extract","sessions","ai/loan/kfs/extract","ai/fraud/analyze","ai/insurance/intake"]:
            assert "/api/v1/" + path in paths
        assert client.post("/api/v1/claims/extract", json={"text":"I fell near Pune."}).status_code == 401
        token = client.post("/api/v1/auth/demo").json()["access_token"]
        headers = {"Authorization":"Bearer " + token}
        extraction = client.post("/api/v1/claims/extract", headers=headers, json={"text":"I fell near Pune."}).json()
        assert extraction["fields"]["location"] == "Pune"
        assert extraction["mode"] == "resolver"
        assert client.post("/api/v1/demo/reset").status_code == 401
        assert client.post("/api/v1/demo/persona/reset").status_code == 200
        assert client.get("/api/v1/sessions/" + extraction["id"], headers=headers).status_code == 200
        for route, key in [("loan/kfs/extract","file"), ("fraud/screenshot","image")]:
            response = client.post("/api/v1/ai/" + route, files={key:("bad.png",b"x"*80000,"image/png")})
            assert response.status_code == 422
            assert response.json()["fallback"] == "manual"
        img = Image.new("RGB",(1200,500),"white")
        ImageDraw.Draw(img).text((30,30),"Loan Amount: Rs 25000\nTenure: 12 months\nMonthly EMI: Rs 2364",
                                 font_size=36,fill="black",spacing=22)
        buf = io.BytesIO()
        img.save(buf, format="PDF", resolution=144)
        response = client.post("/api/v1/ai/loan/kfs/extract", files={"file":("kfs.pdf",buf.getvalue(),"application/pdf")})
        assert response.status_code == 200
        assert response.json()["fields"]["principal_paise"]["value"] == 2500000
