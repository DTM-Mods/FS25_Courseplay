"""A small stand-in for Farming Simulator 25, enough to run the DTM parts of Courseplay (CourseCorrect) offline.

Only what DTM added on top of upstream Courseplay is tested here (docs/specs). The mod's real scripts are loaded
unchanged into Lua 5.1 (the lupa package) on top of stubs for the engine (tests/lua/stubs.lua) and stand-ins for the
vehicles, settings and courses the scripts talk to (tests/lua/fakes.lua). Texts come from the real English l10n file.

Tests register themselves with `test`, assert with `check` (also callable from Lua) and get a fresh Lua state from
`runtime(...)` for every test.
"""
import pathlib
import re
import xml.etree.ElementTree as ET

try:
    import lupa.lua51 as lupa_lua  # lupa 2.x ships several Lua versions; the game runs 5.1
except ImportError:  # pragma: no cover - older lupa with one embedded Lua
    import lupa as lupa_lua

ROOT = pathlib.Path(__file__).resolve().parent.parent
HERE = pathlib.Path(__file__).resolve().parent
MOD_DIR = ROOT.as_posix() + "/"

# GIANTS Lua has `continue`, Lua 5.1 doesn't: the copy the tests load turns it into an empty `do end`, the way
# DTM-Mods/.github ci/fs25_mod.py does in its Lua check. The shipped files are never changed.
CONTINUE_RE = re.compile(r"(?<![\w.:'\"])continue(?![\w])")

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    return True


def near(a, b, tol=1e-6):
    return a is not None and b is not None and abs(a - b) <= tol


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def xml(rel):
    return ET.parse(ROOT / rel).getroot()


def l10n(lang="en"):
    """The texts of a language file: {name: text}"""
    root = xml(f"translations/translation_{lang}.xml")
    return {t.get("name"): t.get("text") for t in root.iter("text")}


TEXTS_EN = l10n("en")

# What the panel tests load, in the modDesc order
PANEL = ["scripts/CpObject.lua", "scripts/gui/CpGuiUtil.lua", "scripts/specializations/CpCourseGeneratorSettings.lua",
         "scripts/specializations/CpCourseManager.lua", "scripts/gui/hud/CpHudDraw.lua",
         "scripts/gui/hud/CpModernHud.lua"]


def xml_constants():
    """The named values of Courseplay's settings (<Value name="START_AT_FIRST_POINT">2</Value>) from the mod's config
    XML files, as the game's setting classes make them: {name: number}"""
    consts = {}
    for path in sorted((ROOT / "config").rglob("*.xml")):
        for value in ET.parse(path).getroot().iter("Value"):
            name = value.get("name")
            if name and value.text and re.fullmatch(r"\s*-?\d+(\.\d+)?\s*", value.text):
                consts[name] = float(value.text) if "." in value.text else int(value.text)
    return consts


CONSTS = xml_constants()


def function_source(rel, name):
    """The source of one function of a shipped file (from `function <name>(` to the first `end` at the line start), to
    run a Courseplay function the DTM code calls without loading the whole file."""
    text = read(rel)
    m = re.search(r"^function " + re.escape(name) + r"\(.*?^end", text, re.S | re.M)
    if m is None:
        raise AssertionError(f"{name} not found in {rel}")
    return m.group(0)


def load(lua, rel):
    """Runs one of the mod's scripts (unchanged, apart from `continue`) in the Lua state."""
    code = CONTINUE_RE.sub("do end", read(rel))
    lua.globals().__load_chunk(code, "@" + rel)


def runtime(files=(), fakes=True, before=None, panel=False):
    """A fresh Lua 5.1 state: the engine stubs, the fakes, `before` (Lua run before the scripts), then the scripts."""
    lua = lupa_lua.LuaRuntime(unpack_returned_tuples=True)
    g = lua.globals()
    g.MOD_DIR = MOD_DIR
    g.check = check
    lua.execute("""
        function __load_chunk(code, name)
            local f, err = loadstring(code, name)
            if f == nil then error(err) end
            return f()
        end
    """)
    texts = lua.table()
    for k, v in TEXTS_EN.items():
        texts[k] = v
    g.TEXTS = texts
    consts = lua.table()
    for k, v in CONSTS.items():
        consts[k] = v
    g.CONST = consts
    load_file(lua, HERE / "lua" / "stubs.lua")
    # Courseplay's class helper, which every script (and some stand-ins) build on
    load(lua, "scripts/CpObject.lua")
    if fakes:
        load_file(lua, HERE / "lua" / "fakes.lua")
    if panel:
        load_file(lua, HERE / "lua" / "panel_env.lua")
    if before:
        lua.execute(before)
    for rel in (PANEL if panel else []) + list(files):
        load(lua, rel)
    if panel:
        lua.globals().__load_chunk(function_source("scripts/Course.lua", "Course.MultiVehicleData.getAllowedPositions"),
                                   "@scripts/Course.lua")
        lua.execute("panelLoaded()")
    return lua


def load_file(lua, path):
    lua.globals().__load_chunk(pathlib.Path(path).read_text(encoding="utf-8"), "@" + path.name)


def run(lua, code):
    """Runs Lua test code; Lua errors (and failed checks inside it) come back as Python exceptions."""
    return lua.execute(code)
