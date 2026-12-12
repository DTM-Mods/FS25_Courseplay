"""Package (docs/specs/package.md, PKG) and the settings DTM added to Courseplay's config XML (STYLE, GHOST, GEN,
KEEP): modDesc, shipped files, texts in every language, Courseplay's hooks for the panel."""
import re
import subprocess
import xml.etree.ElementTree as ET

from harness import ROOT, TEXTS_EN, check, l10n, read, runtime, test, xml


def moddesc():
    return xml("modDesc.xml")


def source_files():
    return [s.get("filename") for s in moddesc().iter("sourceFile")]


@test
def version_author_title():
    version = moddesc().findtext("version").strip()
    check(re.fullmatch(r"\d+\.\d+\.\d+\.\d+-cc\.\d+", version), f"PKG-001 the version is <upstream>-cc.<n>: {version}")
    readme = read("README.md")
    examples = re.findall(r"`(\d+\.\d+\.\d+\.\d+-cc\.\d+)`", readme)
    check(examples, "PKG-001 the README gives an example version")
    for e in examples:
        check(re.fullmatch(r"\d+\.\d+\.\d+\.\d+-cc\.\d+", e), f"PKG-001 the README's example {e} has the same form")
    author = moddesc().findtext("author").strip()
    check(author == "DTM Mods, Fennell (based on Courseplay by the Courseplay.devTeam)", f"PKG-002 the author: {author}")
    check(moddesc().find("title").findtext("en") == "CourseCorrect", "PKG-002 the English title is CourseCorrect")


@test
def source_file_order():
    files = source_files()
    for f in files:
        check((ROOT / f).is_file(), f"PKG-003 every source file exists: {f}")
    ghost, proximity = files.index("scripts/ai/CollisionGhost.lua"), files.index("scripts/ai/ProximityController.lua")
    check(ghost + 1 == proximity, "PKG-003 CollisionGhost.lua is loaded right before ProximityController.lua")
    draw, panel = files.index("scripts/gui/hud/CpHudDraw.lua"), files.index("scripts/gui/hud/CpModernHud.lua")
    check(draw + 1 == panel, "PKG-003 CpHudDraw.lua is loaded right before CpModernHud.lua")
    for classic in ["HudElements.lua", "CpBaseHud.lua", "CpFieldworkHudPage.lua", "CpCombineUnloaderHudPage.lua",
                    "CpSiloLoaderWorkerHudPage.lua"]:
        check(files.index("scripts/gui/hud/" + classic) < draw, f"PKG-003 {classic} is loaded before the panel")


@test
def textures_ship():
    tracked = subprocess.run(["git", "ls-files", "img"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    for name in ["hudArrow.dds", "hudArrowTint.dds", "hudCircle.dds"]:
        check("img/" + name in tracked, f"PKG-010 img/{name} is tracked by git (ships)")
        check((ROOT / "img" / name).read_bytes()[:4] == b"DDS ", f"PKG-010 img/{name} is a DDS file")


def dtm_keys():
    """The keys DTM added to the English file: the panel's CP_cc_ keys, the settings' texts and the orchard scan's
    error texts (upstream lost them, CourseCorrect keeps them: ORCH-013)"""
    settings = ["CP_global_setting_hudStyle_", "CP_global_setting_driveThroughWhenBlocked_",
                "CP_vehicle_courseGeneratorSetting_automaticHeadlands_",
                "CP_vehicle_courseGeneratorSetting_headlandWidth_",
                "CP_vehicle_courseGeneratorSetting_rowOverlapPercent_", "CP_vehicle_setting_keepImplementsRunning_",
                "CP_error_plantation_", "CP_vehicle_vineCourseGeneratorSetting_vineCenterOffset_between", "CP_vehicle_vineCourseGeneratorSetting_vineStartRow_"]
    return [k for k in TEXTS_EN if k.startswith("CP_cc_") or any(k.startswith(s) for s in settings)]


@test
def panel_texts_exist():
    source = read("scripts/gui/hud/CpModernHud.lua")
    keys = set(re.findall(r'"(CP_[A-Za-z0-9_]+)"', source)) - {"CP_COURSECORRECT_PANEL", "CP_cc_info_"}
    check(len(keys) > 150, f"PKG-011 the panel names its text keys ({len(keys)})")
    missing = sorted(k for k in keys if k not in TEXTS_EN)
    check(not missing, f"PKG-011 every text key of the panel is in the English file: missing {missing}")
    kinds = re.findall(r'self:drawHelperJob\("(\w+)"\)', source)
    check(sorted(kinds) == ["bales", "bunkerSilo", "siloLoader", "unloader"], f"PKG-011 the helper jobs: {kinds}")
    for kind in kinds:
        check(TEXTS_EN.get("CP_cc_info_" + kind), f"PKG-011 CP_cc_info_{kind} is in the English file")


@test
def no_pcall_in_dtm_scripts():
    for name in ["scripts/gui/hud/CpHudDraw.lua", "scripts/gui/hud/CpModernHud.lua", "scripts/ai/CollisionGhost.lua"]:
        code = re.sub(r"--[^\n]*", "", read(name))
        calls = re.findall(r"\b(x?pcall)\s*\(", code)
        check(not calls, f"PKG-015 {name} calls no pcall or xpcall: {calls}")


@test
def no_dead_panel_texts():
    source = read("scripts/gui/hud/CpModernHud.lua")
    named = set(re.findall(r'"(CP_cc_[A-Za-z0-9_]+)"', source))
    jobs = {"CP_cc_info_" + kind for kind in re.findall(r'self:drawHelperJob\("(\w+)"\)', source)}
    keys = [k for k in TEXTS_EN if k.startswith("CP_cc_")]
    dead = sorted(k for k in keys if k not in named and k not in jobs)
    check(len(keys) > 150 and not dead, f"PKG-016 every CP_cc_ text in the English file is used: unused {dead}")


@test
def dtm_texts_in_every_language():
    keys = dtm_keys()
    check(len(keys) >= 200, f"PKG-012 DTM's keys are found ({len(keys)})")
    files = sorted((ROOT / "translations").glob("translation_*.xml"))
    check(len(files) >= 25, "PKG-012 all the language files are checked")
    for path in files:
        names = {t.get("name") for t in ET.parse(path).getroot().iter("text")}
        missing = [k for k in keys if k not in names]
        check(not missing, f"PKG-012 {path.name} has every key DTM added: missing {missing[:5]}")


@test
def dtm_texts_in_master_translations():
    master = {}
    for t in xml("config/MasterTranslations.xml").iter("Translation"):
        master[t.get("name")] = {x.get("language"): x.text or "" for x in t.findall("Text")}
    keys = dtm_keys()
    missing = [k for k in keys if k not in master]
    check(len(keys) >= 200 and not missing,
          f"PKG-014 every key DTM added is in MasterTranslations.xml ({len(keys)} keys): missing {missing[:5]}")

    def same(a, b):
        return re.sub(r"\s+", " ", a or "").strip() == re.sub(r"\s+", " ", b or "").strip()

    for lang in ("en", "de"):
        texts = l10n(lang)
        differ = [k for k in keys if k in master and not same(master[k].get(lang), texts.get(k))]
        check(not differ, f"PKG-014 MasterTranslations.xml has translation_{lang}.xml's texts of DTM's keys: differ {differ[:5]}")


@test
def upstream_tests_left_out():
    rules = [l.strip() for l in read(".modignore").splitlines() if l.strip() and not l.startswith("#")]
    for folder in ["scripts/test/*", "scripts/courseGenerator/test/*", "scripts/pathfinder/test/*"]:
        check(folder in rules, f"PKG-013 .modignore leaves out {folder}")


COURSEPLAY_ENV = """
-- Courseplay.lua with everything around it a stand-in that answers anything (Magic), recording what the panel
-- gets: the user settings file, the update and the map unload
setmetatable(_G, {__index = function(t, k) return Magic(k) end})
function getUserProfileAppPath() return "/profile/" end
function g_gui:loadProfiles() end
g_modManager = {}
function g_modManager:getModByName() return {version = "8.1.0.3-cc.8"} end
HOOKS = {}
local function rec(name) return function(...) table.insert(HOOKS, {name, ...}) end end
CpModernHud = {registerXmlSchema = rec("register"), loadFromXmlFile = rec("load"), saveToXmlFile = rec("save"),
               updatePendingAutoDrive = rec("pending"), updateKeys = rec("keys")}
CpBaseHud = {registerXmlSchema = rec("baseRegister"), loadFromXmlFile = rec("baseLoad"),
             saveToXmlFile = rec("baseSave")}
CpHudDraw = {delete = rec("drawDelete")}
XMLFile = {}
function XMLFile.loadIfExists() return Magic("xmlFile") end
function XMLFile.create() return Magic("xmlFile") end
function hookNames()
    local names = {}
    for _, h in ipairs(HOOKS) do table.insert(names, h[1]) end
    return table.concat(names, ",")
end
"""


@test
def courseplay_hooks():
    lua = runtime(files=["scripts/CpObject.lua", "Courseplay.lua"], fakes=False, before=COURSEPLAY_ENV)
    g = lua.globals()
    lua.execute("g_Courseplay.globalSettings = Magic('globalSettings'); g_Courseplay.infoTextsHud = Magic('infoTexts')")
    lua.execute("HOOKS = {}; g_Courseplay:registerXmlSchema()")
    hooks = g.hookNames()
    check("baseRegister,register" in hooks, f"PKG-020 the panel's values are registered after the classic HUD's: {hooks}")
    lua.execute("HOOKS = {}; g_Courseplay:loadUserSettings()")
    hooks = g.hookNames()
    check("baseLoad,load" in hooks, f"PKG-020 the panel's values are loaded with the user settings: {hooks}")
    lua.execute("HOOKS = {}; g_Courseplay:saveUserSettings()")
    hooks = g.hookNames()
    check("baseSave,save" in hooks, f"PKG-020 the panel's values are saved with the user settings: {hooks}")
    check(lua.eval("HOOKS[#HOOKS][3]") == "Courseplay.",
          "PKG-020 under Courseplay's user settings key")
    lua.execute("HOOKS = {}; g_Courseplay:update(16); g_Courseplay:update(16)")
    check(g.hookNames() == "pending,keys,pending,keys",
          f"PKG-021 every update runs the pending AutoDrive starts and the keys check: {g.hookNames()}")
    lua.execute("HOOKS = {}; g_Courseplay:deleteMap()")
    check("drawDelete" in g.hookNames(), "PKG-022 unloading the map deletes the panel's textures")
