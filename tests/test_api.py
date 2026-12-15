import time
from datetime import datetime

from conftest import make_photo
from fastapi.testclient import TestClient

from photovault.api import app


def _wait(c, jid, states=("ready", "done")):
    t = time.time()
    while True:
        s = c.get(f"/api/jobs/{jid}").json()
        if s["state"] in states:
            return s
        assert s["state"] not in ("error", "cancelled"), s["error"]
        assert time.time() - t < 60
        time.sleep(0.05)


def test_ui_and_full_flow(tmp_path, isolated_cache):
    src, vault = tmp_path / "src", tmp_path / "vault"
    for i in range(3):
        make_photo(src / f"IMG_{i}.jpg", datetime(2024, 8, 15, 9, i), "nice", seed=i)
    make_photo(src / "IMG_tokyo.jpg", datetime(2023, 11, 10), "tokyo", seed=5)

    with TestClient(app) as c:
        assert "PhotoVault" in c.get("/").text
        assert c.get("/app.js").status_code == 200
        assert c.get("/api/status").status_code == 200
        assert c.get("/", headers={"host": "evil.example"}).status_code == 403

        prof = c.get("/api/profiles/default").json()
        snap = c.post("/api/jobs/scan", json={"kind": "import", "source_kind": "local", "source": str(src),
                                              "dest": str(vault), "profile": prof}).json()
        _wait(c, snap["id"])
        plan = c.get(f"/api/jobs/{snap['id']}/plan").json()
        assert plan["stats"]["to_write"] == 4
        years = [n["name"] for n in plan["tree"]["children"]]
        assert years == ["2023", "2024"]

        files = c.get(f"/api/jobs/{snap['id']}/files", params={"path": "2024"}).json()
        assert files["total"] == 3
        assert c.get(f"/api/jobs/{snap['id']}/thumb/{files['files'][0]['id']}").status_code == 200

        # live re-plan: raise the city threshold -> Nice photos fall back to region level
        prof["plan"]["min_photos_per_city"] = 5
        c.post(f"/api/jobs/{snap['id']}/plan", json={"profile": prof})
        _wait(c, snap["id"])
        plan = c.get(f"/api/jobs/{snap['id']}/plan").json()
        region = plan["tree"]["children"][1]["children"][0]["children"][0]
        assert region["grouped_cities"][0]["city"] == "Nice"

        assert "2024/" in c.get(f"/api/jobs/{snap['id']}/export?fmt=txt").text

        c.post(f"/api/jobs/{snap['id']}/apply", json={"apply": {"operation": "copy"}})
        done = _wait(c, snap["id"], ("done",))
        assert done["report"]["stats"]["written"] == 4

        v = c.get("/api/vault", params={"path": str(vault)}).json()
        assert v["stats"]["files"] == 4 and len(v["sessions"]) == 1
