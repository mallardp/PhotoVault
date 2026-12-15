# PyInstaller spec — build with:  python -m PyInstaller photovault.spec --noconfirm
# Output: dist/PhotoVault/PhotoVault.exe  (one-folder build: starts fast, no temp extraction)
from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules

datas = [("web", "web"), ("photovault/data", "photovault/data")]
binaries = []
hiddenimports = collect_submodules("uvicorn") + ["photovault.api"]

for pkg in ("reverse_geocoder", "pycountry"):
    datas += collect_data_files(pkg)
for pkg in ("pillow_heif", "webview"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    ["run.py"],
    pathex=["."],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["tkinter", "matplotlib", "pandas", "IPython", "pytest", "playwright", "PyInstaller"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="PhotoVault",
    icon="assets/photovault.ico",
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="PhotoVault", upx=False)
