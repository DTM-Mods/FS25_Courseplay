"""The settings DTM added to Courseplay's config XML and their texts: HUD style (STYLE), drive through (GHOST),
automatic headlands, headland width, row overlap, settings out of expert mode (GEN), When lifted (KEEP)."""
from harness import TEXTS_EN, check, test, xml


def setting(rel, name):
    for s in xml(rel).iter("Setting"):
        if s.get("name") == name:
            return s
    raise AssertionError(f"{name} not in {rel}")


def values(s):
    return {v.get("name"): int(v.text) for v in s.iter("Value")}


@test
def hud_style_setting():
    s = setting("config/GlobalSettingsSetup.xml", "hudStyle")
    check(s.get("isUserSetting") == "true", "STYLE-001 HUD style is a user setting (each player's own)")
    check(values(s) == {"HUD_STYLE_CLASSIC": 0, "HUD_STYLE_MODERN": 1}, f"STYLE-001 its values: {values(s)}")
    check(s.get("default") == "1", "STYLE-001 the default is CourseCorrect (1)")
    check([t.text for t in s.iter("Text")] == ["classic", "modern"], "STYLE-001 classic first, then modern")
    check(TEXTS_EN["CP_global_setting_hudStyle_title"] == "HUD style", "STYLE-002 the title")
    check(TEXTS_EN["CP_global_setting_hudStyle_tooltip"] ==
          "CourseCorrect: the new panel with the course map. Classic: the old HUD.", "STYLE-002 the tooltip")
    check(TEXTS_EN["CP_global_setting_hudStyle_classic"] == "Classic", "STYLE-002 Classic")
    check(TEXTS_EN["CP_global_setting_hudStyle_modern"] == "CourseCorrect", "STYLE-002 CourseCorrect")


@test
def drive_through_setting():
    s = setting("config/GlobalSettingsSetup.xml", "driveThroughWhenBlocked")
    check(s.get("classType") == "AIParameterBooleanSetting" and s.get("defaultBool") == "true",
          "GHOST-001 drive through is a switch, on by default")
    check(s.get("isUserSetting") is None, "GHOST-001 it is a game setting (the server's), not a player's own")
    check(TEXTS_EN["CP_global_setting_driveThroughWhenBlocked_title"] == "Drive through what blocks the helper",
          "GHOST-001 its title")
    check("10 seconds" in TEXTS_EN["CP_global_setting_driveThroughWhenBlocked_tooltip"], "GHOST-001 its tooltip")


@test
def automatic_headlands_settings():
    rel = "config/CourseGeneratorSettingsSetup.xml"
    auto = setting(rel, "automaticHeadlands")
    check(auto.get("defaultBool") == "true", "GEN-001 automatic headlands is on by default")
    check([t.text for t in auto.iter("Text")] == ["manual", "automatic"], "GEN-001 manual / automatic")
    width = setting(rel, "headlandWidth")
    check((width.get("min"), width.get("max"), width.get("incremental"), width.get("default")) == ("10", "100", "5", "40"),
          "GEN-001 headland width 10 to 100 m in steps of 5, default 40 m")
    check(width.get("isVisible") == "isHeadlandWidthVisible", "GEN-001 the width shows only with automatic headlands")
    number = setting(rel, "numberOfHeadlands")
    check((number.get("min"), number.get("max")) == ("0", "40"), "GEN-001 0 to 40 headlands")
    check(number.get("isDisabled") == "isNumberOfHeadlandsDisabled", "GEN-001 the number is off with automatic")
    check(TEXTS_EN["CP_vehicle_courseGeneratorSetting_automaticHeadlands_title"] == "Automatic headlands", "GEN-004 title")
    check(TEXTS_EN["CP_vehicle_courseGeneratorSetting_automaticHeadlands_tooltip"] ==
          "Automatic: as many headlands as make up the headland width with the work width.", "GEN-004 tooltip")
    check(TEXTS_EN["CP_vehicle_courseGeneratorSetting_headlandWidth_title"] == "Headland width", "GEN-004 width title")
    check(TEXTS_EN["CP_vehicle_courseGeneratorSetting_headlandWidth_tooltip"] ==
          "With automatic headlands: how wide all headlands together are at least.", "GEN-004 width tooltip")


@test
def row_overlap_setting():
    s = setting("config/CourseGeneratorSettingsSetup.xml", "rowOverlapPercent")
    check((s.get("min"), s.get("max"), s.get("default"), s.get("unit")) == ("0", "20", "0", "4"),
          "GEN-010 row overlap 0 to 20 %, default 0 (unit 4: percent)")
    check(TEXTS_EN["CP_vehicle_courseGeneratorSetting_rowOverlapPercent_title"] == "Row overlap", "GEN-010 its title")


@test
def out_of_expert_mode():
    gen = "config/CourseGeneratorSettingsSetup.xml"
    for name in ["multiTools", "useSameTurnWidth", "fieldMargin"]:
        check(setting(gen, name).get("isExpertModeOnly") is None, f"GEN-030 {name} is not expert mode only")
    check(setting(gen, "useSameTurnWidth").get("isVisible") == "hasMoreThenOneVehicle",
          "GEN-030 same turn width shows with more than one vehicle")
    check(setting("config/VehicleSettingsSetup.xml", "convoyDistance").get("isExpertModeOnly") is None,
          "GEN-030 convoy distance is not expert mode only")


@test
def keep_running_setting():
    s = setting("config/VehicleSettingsSetup.xml", "keepImplementsRunning")
    check(s.get("defaultBool") == "false", "KEEP-001 When lifted is off (switch off) by default")
    check(s.get("isVisible") == "areCourseSettingsVisible", "KEEP-001 shown with the course settings")
    check([t.text for t in s.iter("Text")] == ["switchOff", "keepRunning"], "KEEP-001 switch off / keep running")
    check(TEXTS_EN["CP_vehicle_setting_keepImplementsRunning_title"] == "When lifted", "KEEP-001 the title")
    check(TEXTS_EN["CP_vehicle_setting_keepImplementsRunning_switchOff"] == "switch off", "KEEP-001 switch off")
    check(TEXTS_EN["CP_vehicle_setting_keepImplementsRunning_keepRunning"] == "keep running", "KEEP-001 keep running")
