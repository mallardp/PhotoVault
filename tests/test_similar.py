"""Similar-photo detection (not exact duplicates) and the review -> plan round trip."""
from datetime import datetime

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

from photovault.similar import features, find_groups, quality


def scene(seed: int, size=(1200, 900)) -> Image.Image:
    """A photo-like picture: smooth colour field + a few shapes, different for every seed."""
    rng = np.random.default_rng(seed)
    small = rng.integers(0, 255, (6, 8, 3), dtype=np.uint8)
    img = Image.fromarray(small).resize(size, Image.BICUBIC)
    d = ImageDraw.Draw(img)
    for _ in range(6):
        x, y = rng.integers(0, size[0] - 200), rng.integers(0, size[1] - 200)
        d.ellipse([x, y, x + rng.integers(60, 300), y + rng.integers(60, 300)], fill=tuple(int(v) for v in rng.integers(0, 255, 3)))
    return img


def test_similar_groups_variants_not_strangers(tmp_path):
    a = scene(1)
    paths = {}

    def save(name, img, **kw):
        p = tmp_path / name
        img.save(p, "JPEG", **kw)
        paths[name] = str(p)

    save("a.jpg", a, quality=95)
    save("a_small.jpg", a.resize((600, 450)), quality=60)                       # resized + recompressed
    save("a_bright.jpg", ImageEnhance.Brightness(a).enhance(1.12), quality=90)  # lightly edited
    save("a_crop.jpg", a.crop((25, 20, 1175, 880)), quality=90)                 # slightly cropped
    burst = Image.new("RGB", a.size)
    burst.paste(a.crop((40, 0, 1200, 900)), (0, 0))                              # camera moved a bit
    save("a_burst.jpg", burst, quality=90)
    for s in (2, 3, 4, 5):
        save(f"other{s}.jpg", scene(s), quality=90)

    ids = list(paths)
    f = {n: features(p) for n, p in paths.items()}
    t0 = datetime(2024, 8, 15, 12).timestamp()
    when = {n: t0 + 3600 * i for i, n in enumerate(ids)}
    when["a_burst.jpg"] = when["a.jpg"] + 2   # 2 s apart: compared as a burst
    groups = find_groups([(i, f[n], when[n]) for i, n in enumerate(ids)], "normal")
    named = [sorted(ids[i] for i in g) for g in groups]
    assert named == [sorted(["a.jpg", "a_small.jpg", "a_bright.jpg", "a_crop.jpg", "a_burst.jpg"])]
    # the full-resolution sharp original is suggested
    q = {n: quality(f[n], 1000, n) for n in named[0]}
    assert max(q, key=q.get) in ("a.jpg", "a_bright.jpg", "a_burst.jpg") and q["a_small.jpg"] < q["a.jpg"]
    assert f["a.jpg"]["w"] == 1200 and f["a_small.jpg"]["w"] == 600


def test_review_round_trip(tmp_path, isolated_cache):
    import time

    from photovault.config import Profile
    from photovault.jobs import JobManager

    src, vault = tmp_path / "src", tmp_path / "vault"
    src.mkdir()
    a = scene(7)
    a.save(src / "IMG_1.jpg", quality=95)
    a.resize((600, 450)).save(src / "IMG_1_small.jpg", quality=60)
    scene(8).save(src / "IMG_2.jpg", quality=95)

    def wait(j):
        while j.state == "running":
            time.sleep(0.05)
        assert j.state == "ready", j.error
        return j

    jm = JobManager()
    job = wait(jm.scan("import", {"source_kind": "local", "source": str(src), "dest": str(vault), "inplace": False},
                       Profile()))
    assert job.plan.stats["to_write"] == 3
    jm.find_similar(job, "normal")
    wait(job)
    assert len(job.similar) == 1 and len(job.similar[0]["ids"]) == 2
    best = job.similar[0]["best"]
    other = next(i for i in job.similar[0]["ids"] if i != best)
    assert job.records[best].name == "IMG_1.jpg"
    jm.choose_similar(job, {other})
    wait(job)
    st = job.plan.stats
    assert st["to_write"] == 2 and st["set_aside"] == 1 and st["similar_groups"] == 1
    assert job.plan.ops[other].action == "skip_similar"
    # a whole group can be set aside: none of its photos is kept
    jm.choose_similar(job, set(job.similar[0]["ids"]))
    wait(job)
    assert job.set_aside == set(job.similar[0]["ids"])
    st = job.plan.stats
    assert st["to_write"] == 1 and st["set_aside"] == 2
    assert job.plan.ops[best].action == "skip_similar"
    # switched off: every photo is kept, but the choices are remembered
    jm.choose_similar(job, enabled=False)
    wait(job)
    assert job.plan.stats["to_write"] == 3 and job.plan.stats["set_aside"] == 0
    assert job.set_aside == set(job.similar[0]["ids"])
    jm.choose_similar(job, reviewed={0, 99}, enabled=True)
    wait(job)
    assert job.plan.stats["set_aside"] == 2 and job.reviewed == {0}
