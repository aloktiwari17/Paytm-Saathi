"""Exercise the same review and save sequence used by the Flutter planner."""
from test_api import client, login


def test_dashboard_rejects_stale_plans_and_isolates_riders(client):
    path = "/api/v1/me/dashboard"
    assert client.get(path).status_code == 401
    owner, other = login(client), login(client)
    initial = client.get(path, headers=owner).json()
    assert initial["plan"] is None
    body = dict(**initial["snapshot"], balance=2900, workdays=1, income=850,
                cost=90, bills=470, confirmed=True)
    update = path + "/plan"
    assert client.put(update, headers=owner, json=dict(body, confirmed=False)).status_code == 422
    result = client.put(update, headers=owner, json=body)
    assert result.status_code == 200
    saved = result.json()
    assert saved == dict(body, revision=body["revision"] + 1)
    assert client.put(update, headers=owner, json=body).status_code == 409
    assert client.get(path, headers=owner).json()["plan"] == saved
    assert client.get(path, headers=other).json()["plan"] is None
