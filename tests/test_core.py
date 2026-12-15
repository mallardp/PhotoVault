import os
import time
from datetime import datetime
from pathlib import Path

from conftest import make_photo

from photovault.config import PlanSettings, Profile
from photovault.jobs import JobManager
from photovault.metadata import date_from_filename, extract
from photovault.models import Location, MediaRecord
from photovault.planner import VaultSnapshot, build_plan, original_stem


def wait(job, states=("ready", "done", "error", "cancelled"), timeout=60):
    t = time.time()
    while job.state not in states:
        assert time.time() - t < timeout, f"timeout in phase {job.phase}"
        time.sleep(0.05)
    assert job.state != "error", job.error
    return job


# ------------------------------------------------------------------ metadata


def test_exif_date_and_gps(tmp_path):
    p = make_photo(tmp_path / "IMG_1.jpg", datetime(2024, 8, 15, 14, 30, 12), "paris")
    r = extract(MediaRecord(0, "k", p.name, p.stat().st_size, p.stat().st_mtime, local_path=str(p)))
    assert r.taken == datetime(2024, 8, 15, 14, 30, 12) and r.date_source == "exif"
    assert abs(r.lat - 48.8566) < 1e-3 and abs(r.lon - 2.3522) < 1e-3
    assert len(r.md5) == 32


def test_filename_dates():
    assert date_from_filename("PXL_20240815_123456789.jpg") == datetime(2024, 8, 15, 12, 34, 56)
    assert date_from_filename("IMG-20230102-WA0001.jpg").date() == datetime(2023, 1, 2).date()
    assert date_from_filename("Screenshot_2022-05-06-10-11-12.png") == datetime(2022, 5, 6, 10, 11, 12)
    assert date_from_filename("holiday.jpg") is None


def test_idempotent_rename():
    d = datetime(2024, 8, 15)
    assert original_stem("15_08_2024_IMG_1234", d, ["{DD}_{MM}_{YYYY}_{name}"]) == "IMG_1234"
    # a different date in the prefix is part of the real name: keep it
    assert original_stem("01_01_2020_IMG_1234", d, ["{DD}_{MM}_{YYYY}_{name}"]) == "01_01_2020_IMG_1234"


# ------------------------------------------------------------------ planner


def _rec(i, name, when, ll=None, md5=None):
    r = MediaRecord(i, f"k{i}", name, 100, when.timestamp() if when else 0)
    r.taken, r.date_source = when, "exif" if when else "none"
    if ll:
        r.lat, r.lon, r.gps_source = ll[0], ll[1], "exif"
    r.md5 = md5 or f"{i:032x}"
    return r


OLD = "{DD}_{MM}_{YYYY}_{name}"  # the previous default naming
LOCS = {(1, 1): Location("France", "Ile-de-France", "Paris"), (2, 2): Location("France", "Ile-de-France", "Versailles")}


def test_small_cities_grouped_and_borrow():
    d = datetime(2024, 8, 15, 12)
    recs = [_rec(i, f"P{i}.jpg", d, (1, 1)) for i in range(3)]
    recs.append(_rec(3, "V.jpg", datetime(2024, 8, 15, 9), (2, 2)))
    recs.append(_rec(4, "nogps.jpg", datetime(2024, 8, 15, 12, 10)))   # borrows Paris (10 min away)
    recs.append(_rec(5, "far.jpg", datetime(2024, 3, 1)))               # nothing near -> unknown
    plan = build_plan(recs, PlanSettings(gps_borrow_minutes=30, rename_pattern=OLD), LOCS, VaultSnapshot())
    dests = {op.record_id: op.dest_rel for op in plan.ops}
    assert dests[0] == "2024/France/Ile-de-France/Paris/15_08_2024_P0.jpg"
    assert dests[3] == "2024/France/Ile-de-France/15_08_2024_V.jpg"
    assert dests[4].startswith("2024/France/Ile-de-France/Paris/")
    assert dests[5] == "2024/Unknown_Location/01_03_2024_far.jpg"
    region = plan.tree["children"][0]["children"][0]["children"][0]
    assert region["grouped_cities"][0]["city"] == "Versailles"


def test_skip_existing_duplicates_and_collisions():
    d = datetime(2024, 8, 15)
    recs = [_rec(0, "a.jpg", d, md5="x" * 32), _rec(1, "b.jpg", d, md5="y" * 32),
            _rec(2, "b_copy.jpg", d, md5="y" * 32), _rec(3, "c.jpg", d)]
    snap = VaultSnapshot(md5s={"x" * 32}, path_sizes={"2024/unknown_location/15_08_2024_c.jpg": 5})
    plan = build_plan(recs, PlanSettings(rename_pattern=OLD), {}, snap)
    acts = {op.record_id: op for op in plan.ops}
    assert acts[0].action == "skip_existing"
    assert acts[2].action == "skip_duplicate" and acts[2].duplicate_of == 1
    assert acts[3].dest_rel.endswith("15_08_2024_c_1.jpg")  # never overwrite
    off = build_plan(recs, PlanSettings(skip_existing="off"), {}, snap)
    assert off.ops[0].action == "copy"


def test_city_merge():
    d = datetime(2024, 8, 15)
    recs = [_rec(i, f"V{i}.jpg", d, (2, 2)) for i in range(3)] + [_rec(9, "P.jpg", d, (1, 1))]
    s = PlanSettings(city_merges={"France/Ile-de-France/Versailles": "Paris"})
    plan = build_plan(recs, s, LOCS, VaultSnapshot())
    assert all("/Paris/" in op.dest_rel for op in plan.ops)


def test_country_rule_nearest_chosen_city():
    from photovault.config import CityAnchor, CountryRule

    d = datetime(2019, 10, 1)
    china = {(30.66, 104.06): Location("China", "Sichuan", "Chengdu"),
             (30.0, 103.0): Location("China", "Sichuan", "Ya'an"),            # small town near Chengdu
             (29.56, 106.55): Location("China", "Chongqing", "Chongqing"),
             (31.23, 121.47): Location("China", "Shanghai", "Shanghai"),
             (45.75, 126.65): Location("China", "Heilongjiang", "Harbin")}  # far from every chosen city
    recs = [_rec(i, f"c{i}.jpg", d, ll) for i, ll in enumerate(china)]
    rule = CountryRule(cities=[CityAnchor(name="Chengdu", lat=30.66, lon=104.06),
                               CityAnchor(name="Chongqing", lat=29.56, lon=106.55),
                               CityAnchor(name="Shanghai", lat=31.23, lon=121.47)], max_km=800)
    plan = build_plan(recs, PlanSettings(country_rules={"China": rule}, min_photos_per_city=3), china, VaultSnapshot())
    dests = [op.dest_rel.rsplit("/", 1)[0] for op in plan.ops]
    assert dests == ["2019/China/Chengdu", "2019/China/Chengdu", "2019/China/Chongqing", "2019/China/Shanghai", "2019/China/Other"]
    country = plan.tree["children"][0]["children"][0]
    assert country["country"] == "China" and country["country_rule"] is True
    # without the rule: region level + small-city grouping as usual
    plain = build_plan(recs, PlanSettings(min_photos_per_city=3), china, VaultSnapshot())
    assert plain.ops[0].dest_rel.startswith("2019/China/Sichuan/")


def test_media_folder_and_easy_names():
    d = datetime(2024, 8, 15, 12)
    recs = [_rec(0, "PXL_1.jpg", d, (1, 1)), _rec(1, "PXL_2.jpg", d, (1, 1)), _rec(2, "PXL_3.jpg", d, (1, 1)),
            _rec(3, "Screenshot_20241205-125420.png", datetime(2024, 12, 5, 12, 54, 20)),  # by name, would borrow Paris
            _rec(4, "IMG-20240815-WA0001.jpg", None, (1, 1)),                               # WhatsApp by name, GPS ignored
            _rec(5, "dl.jpg", datetime(2023, 11, 2, 8, 0, 1)),
            _rec(6, "rec.mp4", None)]
    recs[4].taken, recs[4].date_source = datetime(2024, 8, 15), "filename"           # no time in the name…
    recs[4].mtime = datetime(2024, 8, 15, 9, 30, 44).timestamp()                     # …so the file's time is used
    recs[6].is_video, recs[6].mtime = True, 0
    recs[5].src_dir, recs[6].src_dir = "Download", "Movies/Screen recordings"
    plan = build_plan(recs, PlanSettings(), LOCS, VaultSnapshot())
    dests = [op.dest_rel for op in plan.ops]
    assert dests[0] == "2024/France/Ile-de-France/Paris/2024_08_15_Photo_120000.jpg"
    assert dests[1] == "2024/France/Ile-de-France/Paris/2024_08_15_Photo_120000_1.jpg"   # same second: never overwrite
    assert dests[3] == "2024/Screenshots/2024_12_05_Screenshot_125420.png"      # own folder, inside the year
    assert dests[4] == "2024/Media/Pictures/2024_08_15_WhatsApp_093044.jpg"
    assert dests[5] == "2023/Media/Pictures/2023_11_02_Download_080001.jpg"
    assert dests[6] == "Unknown_Date/Screenshots/ScreenRecording_rec.mp4"
    assert plan.stats["special"] == {"Download": 1, "ScreenRecording": 1, "Screenshot": 1, "WhatsApp": 1}
    assert [c["name"] for c in plan.tree["children"]] == ["2023", "2024", "Unknown_Date"]
    y2024 = plan.tree["children"][1]
    assert [c["name"] for c in y2024["children"]] == ["France", "Media", "Screenshots"]
    assert y2024["children"][1]["special"] is True and y2024["children"][2]["special"] is True
    # re-organizing the vault: its own names are recognised and stay in place
    recs[3].src_dir, recs[3].rel_dir, recs[3].name = "Vault/2024/Screenshots", "2024/Screenshots", "2024_12_05_Screenshot_125420.png"
    recs[1].rel_dir, recs[1].name = "2024/France/Ile-de-France/Paris", "2024_08_15_Photo_120000_1.jpg"
    again = build_plan(recs, PlanSettings(), LOCS, VaultSnapshot(), mode="reorganize_inplace")
    assert again.ops[3].action == "unchanged" and again.ops[1].action == "unchanged"
    # real Pixel layouts: WhatsApp under Android/media, other app files under Android/data -> "App"
    recs[5].src_dir = "sdcard/Android/media/com.whatsapp/WhatsApp/Media/WhatsApp Images"
    recs[6].src_dir = "sdcard/Android/data/com.sdu.didi.psnger/files/ImImage"
    p2 = build_plan(recs, PlanSettings(), LOCS, VaultSnapshot())
    assert "_WhatsApp_" in p2.ops[5].dest_rel and p2.ops[6].dest_rel == "Unknown_Date/Media/Videos/App_rec.mp4"
    recs[6].src_dir = "sdcard/Pictures/com.baidu.baidutranslate"   # wildcard "com.*" -> App
    assert build_plan(recs, PlanSettings(), LOCS, VaultSnapshot()).ops[6].dest_rel.startswith("Unknown_Date/Media/Videos/")
    # switched off: everything is sorted as photos again
    off = build_plan(recs, PlanSettings(separate_special=False), LOCS, VaultSnapshot())
    assert off.ops[4].dest_rel.startswith("2024/France/")


def test_old_profile_is_migrated():
    from photovault.config import PROFILE_VERSION, Profile, _migrate

    old = {"name": "default", "plan": {"rename_pattern": "{DD}_{MM}_{YYYY}_{name}",
                                       "special_folders": [{"name": "Screenshots", "folders": ["Screenshots"]}]}}
    p = Profile.model_validate(_migrate(old))
    assert p.plan.rename_pattern == "{YYYY}_{MM}_{DD}_{source}_{hh}{mm}{ss}"
    assert p.plan.special_folders[0].name == "Screenshot" and p.version == PROFILE_VERSION
    # v2 -> v3: screenshots get their own folder, new known app folders are added, own entries kept
    v2 = {"version": 2, "plan": {"special_folders": [
        {"name": "Screenshot", "folders": ["Screenshots", "MyShots"]}, {"name": "App", "folders": ["Android"]}]},
        "scan": {"ignored_folders": ["Mine"]}}
    p = Profile.model_validate(_migrate(v2))
    sf = {f.name: f for f in p.plan.special_folders}
    assert sf["Screenshot"].target == "Screenshots" and "MyShots" in sf["Screenshot"].folders
    assert "com.*" in sf["App"].folders and p.plan.special_folders[-1].name == "App"
    assert "Edited" in sf and "Mine" in p.scan.ignored_folders and "tmp" in p.scan.ignored_folders


def test_favorites_albums_and_starred():
    d = datetime(2025, 12, 18, 10)
    recs = [_rec(i, f"PXL_{i}.jpg", d.replace(minute=i), (1, 1)) for i in range(5)]
    recs[0].src_dir = "sdcard/DCIM/Chongqing Best"
    recs[1].src_dir = "sdcard/DCIM/China December 2025"
    recs[1].starred = True                      # in an album AND starred: one copy (the album) is enough
    recs[2].src_dir, recs[2].starred = "sdcard/DCIM/Camera", True
    recs[3].src_dir = "sdcard/DCIM/DJI Album"   # a camera folder, not an album
    recs[4].src_dir = "sdcard/DCIM/Chongqing Best"
    recs[4].md5 = recs[0].md5 = "c" * 32        # same picture twice in the album: one copy
    plan = build_plan(recs, PlanSettings(min_photos_per_city=1), LOCS, VaultSnapshot())
    ops = plan.ops
    assert ops[0].action == "copy" and ops[0].favorites == ["2025/Favorites/Chongqing Best/2025_12_18_Photo_100000.jpg"]
    assert ops[1].favorites == ["2025/Favorites/China December 2025/2025_12_18_Photo_100100.jpg"]
    assert ops[2].favorites == ["2025/Favorites/Starred/2025_12_18_Photo_100200.jpg"]
    assert ops[3].favorites == [] and ops[4].action == "skip_duplicate" and ops[4].favorites == []
    assert ops[0].dest_rel.startswith("2025/France/"), "the original still goes to its normal folder"
    st = plan.stats
    assert st["favorites"] == 3 and st["to_write"] == 4 + 3 and st["albums"] == {"Chongqing Best": 2, "China December 2025": 1}
    assert [c["name"] for c in plan.tree["children"]] == ["2025"]
    assert [c["name"] for c in plan.tree["children"][0]["children"]] == ["France", "Favorites"]
    assert plan.tree["children"][0]["children"][1]["favorites"] is True
    # already in the vault: main copy skipped, favorite copy still made if missing, skipped if present
    snap = VaultSnapshot.from_rows([("2025/x/a.jpg", recs[2].md5, 5)])
    p2 = build_plan(recs, PlanSettings(), LOCS, snap)
    assert p2.ops[2].action == "skip_existing" and p2.ops[2].favorites == ["2025/Favorites/Starred/2025_12_18_Photo_100200.jpg"]
    for fav_path in ("2025/Favorites/Starred/a.jpg", "Favorites/Starred/a.jpg"):  # new layout, and older vaults
        snap = VaultSnapshot.from_rows([("2025/x/a.jpg", recs[2].md5, 5), (fav_path, recs[2].md5, 5)])
        p3 = build_plan(recs, PlanSettings(), LOCS, snap)
        assert p3.ops[2].favorites == [] and p3.stats["favorites_existing"] == 1
    # switched off / album unticked
    s = PlanSettings()
    s.favorites.not_albums.append("Chongqing Best")
    s.favorites.starred = False
    p4 = build_plan(recs, s, LOCS, VaultSnapshot())
    assert [o.favorites for o in p4.ops][:3] == [[], ["2025/Favorites/China December 2025/2025_12_18_Photo_100100.jpg"], []]
    assert p4.stats["albums"]["Chongqing Best"] == 2, "still listed so it can be ticked again"


def test_old_root_favorites_and_media_move_into_years():
    d = datetime(2025, 12, 18, 10)
    main, fav, shot = (_rec(0, "a.jpg", d, (1, 1)), _rec(1, "a.jpg", d, (1, 1)),
                       _rec(2, "2024_12_05_Screenshot_125420.png", datetime(2024, 12, 5, 12, 54, 20)))
    fav.md5 = main.md5
    main.rel_dir, main.name = "2025/France/Ile-de-France/Paris", "2025_12_18_Photo_100000.jpg"
    fav.rel_dir, fav.name = "Favorites/Chongqing Best", "2025_12_18_Photo_100000.jpg"    # made by an older version
    shot.rel_dir = "Screenshots/2024"
    for r in (main, fav, shot):
        r.src_dir = "Vault/" + r.rel_dir
    snap = VaultSnapshot.from_rows([(f"{r.rel_dir}/{r.name}", r.md5, 5) for r in (main, fav, shot)])
    plan = build_plan([main, fav, shot], PlanSettings(min_photos_per_city=1), LOCS, snap, mode="reorganize_inplace")
    assert plan.ops[0].action == "unchanged" and plan.ops[0].favorites == [], "no second favorite copy"
    assert plan.ops[1].action == "move" and plan.ops[1].dest_rel == "2025/Favorites/Chongqing Best/2025_12_18_Photo_100000.jpg"
    assert plan.ops[2].action == "move" and plan.ops[2].dest_rel == "2024/Screenshots/2024_12_05_Screenshot_125420.png"
    # with photos / videos split, Favorites and Screenshots stay at the top of the year, beside Photos / Videos
    split = build_plan([main, fav, shot], PlanSettings(min_photos_per_city=1, video_split="year"), LOCS, snap,
                       mode="reorganize_inplace")
    assert split.ops[0].dest_rel == "2025/Photos/France/Ile-de-France/Paris/2025_12_18_Photo_100000.jpg"
    assert split.ops[1].dest_rel.startswith("2025/Favorites/Chongqing Best/")
    assert split.ops[2].dest_rel == "2024/Screenshots/2024_12_05_Screenshot_125420.png"
    assert [c["name"] for c in split.tree["children"][1]["children"]] == ["Photos", "Favorites"]


def test_city_search():
    from photovault.geocode import search_cities

    res = search_cities("China", "chengd")
    assert res and res[0]["name"] == "Chengdu" and abs(res[0]["lat"] - 30.66) < 0.2
    assert search_cities("France", "Chengdu") == []


# ------------------------------------------------------------------ end to end


def test_import_preview_apply_skip_and_undo(tmp_path, isolated_cache):
    src, vault = tmp_path / "phone", tmp_path / "vault"
    for i in range(3):
        make_photo(src / "Camera" / f"IMG_{i}.jpg", datetime(2024, 8, 15, 10, i), "paris", seed=i)
    make_photo(src / "Camera" / "IMG_V.jpg", datetime(2024, 8, 16), "versailles", seed=7)
    make_photo(src / "Camera" / "IMG_T.jpg", datetime(2023, 11, 10), "tokyo", seed=8)
    make_photo(src / "Other" / "nodate.jpg", None, None, seed=9)
    (src / "Other" / "copy.jpg").write_bytes((src / "Camera" / "IMG_0.jpg").read_bytes())

    jm = JobManager()
    params = {"source_kind": "local", "source": str(src), "dest": str(vault), "inplace": False}
    prof = Profile()
    prof.plan.min_photos_per_city = 2
    job = wait(jm.scan("import", params, prof))
    st = job.plan.stats
    assert st["total"] == 7 and st["skip_duplicate"] == 1 and st["to_write"] == 6
    assert not any(vault.rglob("*.jpg")), "preview must not write anything"

    jm.apply(job, prof.apply)
    wait(job)
    files = sorted(p.relative_to(vault).as_posix() for p in vault.rglob("*.jpg") if ".photovault" not in p.parts)
    assert "2024/France/Île-de-France/Paris/2024_08_15_Photo_100000.jpg" in files
    assert "2024/France/Île-de-France/2024_08_16_Photo_000000.jpg" in files
    assert "2023/Japan/2023_11_10_Photo_000000.jpg" in files  # region == city: no "Tokyo/Tokyo"; 1 photo stays at country level
    assert len(files) == 6
    assert (src / "Camera" / "IMG_0.jpg").exists(), "copy mode keeps originals"

    # second import of the same source: everything already in the vault
    job2 = wait(jm.scan("import", params, prof))
    assert job2.plan.stats["to_write"] == 0 and job2.plan.stats["skip_existing"] == 7

    # undo the first session
    u = wait(jm.undo(str(vault), job.report["session"]))
    assert u.report["deleted"] == 6
    assert not any(p for p in vault.rglob("*.jpg") if ".photovault" not in p.parts)


def test_reorganize_in_place_is_idempotent(tmp_path, isolated_cache):
    root = tmp_path / "messy"
    for i in range(3):
        make_photo(root / "random" / f"IMG_{i}.jpg", datetime(2024, 8, 15, 10, i), "nice", seed=i)
    make_photo(root / "IMG_old.jpg", datetime(2020, 1, 2, 18, 30), None, seed=5)
    make_photo(root / "Screenshots" / "Screenshot_20240901-101010.jpg", datetime(2024, 9, 1, 10, 10, 10), "nice", seed=6)
    jm = JobManager()
    params = {"source_kind": "local", "source": str(root), "dest": "", "inplace": True}
    prof = Profile()
    job = wait(jm.scan("reorganize", params, prof))
    assert job.plan.stats["to_write"] == 5
    jm.apply(job, prof.apply)
    wait(job)
    files = sorted(p.relative_to(root).as_posix() for p in root.rglob("*.jpg") if ".photovault" not in p.parts)
    assert files == [
        "2020/Unknown_Location/2020_01_02_Photo_183000.jpg",
        "2024/France/Provence-Alpes-Côte d'Azur/Nice/2024_08_15_Photo_100000.jpg",
        "2024/France/Provence-Alpes-Côte d'Azur/Nice/2024_08_15_Photo_100100.jpg",
        "2024/France/Provence-Alpes-Côte d'Azur/Nice/2024_08_15_Photo_100200.jpg",
        "2024/Screenshots/2024_09_01_Screenshot_101010.jpg",
    ]
    assert not (root / "random").exists() and not (root / "Screenshots" / "Screenshot_20240901-101010.jpg").exists()
    # running again changes nothing (own names recognised, Media stays Media)
    again = wait(jm.scan("reorganize", params, prof))
    assert again.plan.stats["to_write"] == 0 and again.plan.stats["unchanged"] == 5

    # undo restores the original layout
    u = wait(jm.undo(str(root), job.report["session"]))
    assert u.report["restored"] == 5
    assert (root / "random" / "IMG_0.jpg").exists()


def test_favorites_copied_and_kept_on_reorganize(tmp_path, isolated_cache):
    src, vault = tmp_path / "phone", tmp_path / "vault"
    make_photo(src / "DCIM" / "Camera" / "PXL_a.jpg", datetime(2025, 12, 18, 9), "paris", seed=1)
    make_photo(src / "DCIM" / "Chongqing Best" / "PXL_b.jpg", datetime(2025, 12, 18, 10), "paris", seed=2)
    jm = JobManager()
    params = {"source_kind": "local", "source": str(src), "dest": str(vault), "inplace": False}
    prof = Profile()
    job = wait(jm.scan("import", params, prof))
    assert job.plan.stats["favorites"] == 1 and job.plan.stats["to_write"] == 3
    jm.apply(job, prof.apply)
    wait(job)
    files = sorted(p.relative_to(vault).as_posix() for p in vault.rglob("*.jpg") if ".photovault" not in p.parts)
    assert files == ["2025/Favorites/Chongqing Best/2025_12_18_Photo_100000.jpg",
                     "2025/France/Île-de-France/2025_12_18_Photo_090000.jpg",
                     "2025/France/Île-de-France/2025_12_18_Photo_100000.jpg"]
    assert (src / "DCIM" / "Chongqing Best" / "PXL_b.jpg").exists()
    # importing again: nothing to do (favorite already copied)
    again = wait(jm.scan("import", params, prof))
    assert again.plan.stats["to_write"] == 0 and again.plan.stats["favorites_existing"] == 1
    # reorganizing the vault leaves Favorites alone
    re_job = wait(jm.scan("reorganize", {"source_kind": "local", "source": str(vault), "dest": "", "inplace": True}, prof))
    assert re_job.plan.stats["to_write"] == 0 and re_job.plan.stats["unchanged"] == 3
    # undo removes the favorite copy too
    u = wait(jm.undo(str(vault), job.report["session"]))
    assert u.report["deleted"] == 3


def test_video_split_year_and_end():
    d = datetime(2024, 8, 15, 12)
    recs = [_rec(i, f"PXL_{i}.jpg", d.replace(minute=i), (1, 1)) for i in range(2)]
    recs.append(_rec(2, "PXL_v.mp4", d.replace(minute=5), (1, 1)))
    recs[2].is_video = True
    # 2 photos + 1 video = 3 files in Paris: the city folder threshold counts them together
    off = build_plan(recs, PlanSettings(), LOCS, VaultSnapshot())
    assert off.ops[2].dest_rel == "2024/France/Ile-de-France/Paris/2024_08_15_Video_120500.mp4"
    root = build_plan(recs, PlanSettings(video_split="year"), LOCS, VaultSnapshot())
    assert root.ops[0].dest_rel == "2024/Photos/France/Ile-de-France/Paris/2024_08_15_Photo_120000.jpg"
    assert root.ops[2].dest_rel == "2024/Videos/France/Ile-de-France/Paris/2024_08_15_Video_120500.mp4"
    assert [c["name"] for c in root.tree["children"]] == ["2024"], "media folders come after the date"
    assert [c["name"] for c in root.tree["children"][0]["children"]] == ["Photos", "Videos"]
    assert root.tree["children"][0]["children"][0]["children"][0]["country"] == "France"
    end = build_plan(recs, PlanSettings(video_split="end"), LOCS, VaultSnapshot())
    assert end.ops[0].dest_rel == "2024/France/Ile-de-France/Paris/2024_08_15_Photo_120000.jpg"
    assert end.ops[2].dest_rel == "2024/France/Ile-de-France/Paris/Videos/2024_08_15_Video_120500.mp4"
    # only photos: no Videos folder at all
    only = build_plan(recs[:2], PlanSettings(video_split="end", min_photos_per_city=1), LOCS, VaultSnapshot())
    assert not any("Videos" in o.dest_rel for o in only.ops)
    # reorganizing a split vault again changes nothing
    for r, o in zip(recs, root.ops):
        r.rel_dir, r.name = o.dest_rel.rsplit("/", 1)
        r.src_dir = "Vault/" + r.rel_dir
    again = build_plan(recs, PlanSettings(video_split="year"), LOCS, VaultSnapshot(), mode="reorganize_inplace")
    assert [o.action for o in again.ops] == ["unchanged"] * 3
    # a vault split at the root by an older version (Photos/2024/…) moves under its year
    for r in recs:
        r.rel_dir = r.rel_dir.replace("2024/Photos", "Photos/2024").replace("2024/Videos", "Videos/2024")
        r.src_dir = "Vault/" + r.rel_dir
    old = build_plan(recs, PlanSettings(video_split="root"), LOCS, VaultSnapshot(), mode="reorganize_inplace")
    assert [o.action for o in old.ops] == ["move"] * 3
    assert old.ops[2].dest_rel.startswith("2024/Videos/France/")


def test_old_root_split_profile_migrates():
    from photovault.config import Profile, _migrate

    prof = Profile.model_validate(_migrate({"version": 3, "plan": {"video_split": "root"}}))
    assert prof.plan.video_split == "year"
    assert PlanSettings(video_split="root").video_split == "year"


def test_gps_without_fix_is_ignored(tmp_path):
    """Some phones write GPS as 0/0 when they had no fix: it reads as NaN and used to crash the place lookup
    ("x must be finite")."""
    from PIL import Image
    from PIL.TiffImagePlugin import IFDRational

    from photovault import geocode
    from photovault.metadata import read_image_meta, valid_gps

    img, exif = Image.new("RGB", (16, 16)), Image.Exif()
    gps = exif.get_ifd(0x8825)
    gps[1], gps[3] = "N", "E"
    gps[2] = gps[4] = (IFDRational(0, 0), IFDRational(0, 0), IFDRational(0, 0))
    p = tmp_path / "nofix.jpg"
    img.save(p, "JPEG", exif=exif)
    assert read_image_meta(str(p))[1:] == (None, None)

    # missing seconds only: the position is still good
    gps[2] = (IFDRational(48, 1), IFDRational(51, 1), IFDRational(0, 0))
    gps[4] = (IFDRational(2, 1), IFDRational(21, 1), IFDRational(0, 0))
    img.save(p, "JPEG", exif=exif)
    lat, lon = read_image_meta(str(p))[1:]
    assert round(lat, 2) == 48.85 and round(lon, 2) == 2.35

    assert not valid_gps(float("nan"), 2.0) and not valid_gps(1.0, float("inf")) and not valid_gps(0, 0)
    out = geocode.resolve([(float("nan"), float("nan")), (48.8566, 2.3522)])
    assert list(out) == [(48.8566, 2.3522)] and out[(48.8566, 2.3522)].country == "France"
