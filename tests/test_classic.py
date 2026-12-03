"""The classic HUD's look (docs/specs/classic.md, CLASSIC). Runs CpGuiUtil.lua, HudElements.lua and CpBaseHud.lua as
shipped on the game's HUD element and overlay classes (tests/lua/hud_env.lua)."""
from harness import HERE, check, load, load_file, near, runtime, test

FILES = ["scripts/gui/CpGuiUtil.lua", "scripts/gui/hud/HudElements.lua", "scripts/gui/hud/CpBaseHud.lua"]


def classic():
    lua = runtime(files=[], fakes=True)
    load_file(lua, HERE / "lua" / "hud_env.lua")
    for rel in FILES:
        load(lua, rel)
    return lua


def srgb(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def same_color(lua_color, rgb, alpha=1):
    values = [lua_color[i] for i in range(1, 5)]
    return all(near(values[i], srgb(rgb[i]), 1e-9) for i in range(3)) and near(values[3], alpha)


@test
def linear_colors():
    lua = classic()
    c = lua.eval("CpGuiUtil.getLinearColor(10, 128, 255)")
    check(near(c[1], 10 / 255 / 12.92, 1e-12), "CLASSIC-001 dark channels: c/255/12.92")
    check(near(c[2], ((128 / 255 + 0.055) / 1.055) ** 2.4, 1e-12), "CLASSIC-001 the others: ((c/255+0.055)/1.055)^2.4")
    check(near(c[3], 1, 1e-12) and c[4] == 1, "CLASSIC-001 255 is 1, the alpha 1 when not given")
    check(near(lua.eval("CpGuiUtil.getLinearColor(10, 10, 10)")[1], 10 / 255 / 12.92), "CLASSIC-001 10 is still linear")
    check(near(lua.eval("CpGuiUtil.getLinearColor(11, 11, 11)")[1], ((11 / 255 + 0.055) / 1.055) ** 2.4),
          "CLASSIC-001 11 (above 0.04045) is curved")
    check(lua.eval("CpGuiUtil.getLinearColor(0, 0, 0, 0.4)")[4] == 0.4, "CLASSIC-001 the alpha is kept")


@test
def palette():
    lua = classic()
    expected = {"OFF_COLOR": (150, 157, 166), "RECORDER_ON_COLOR": (229, 72, 77), "ON_COLOR": (51, 184, 115),
                "SEMI_ON_COLOR": (240, 180, 41), "WHITE_COLOR": (236, 238, 240), "SECONDARY_TEXT_COLOR": (156, 163, 172),
                "BLUE_COLOR": (77, 163, 255)}
    for name, rgb in expected.items():
        check(same_color(lua.eval(f"CpBaseHud.{name}"), rgb), f"CLASSIC-002 {name} is {rgb}")
    check(same_color(lua.eval("CpBaseHud.BACKGROUND_COLOR"), (18, 21, 25), 0.9), "CLASSIC-002 the background at 0.9")
    check(same_color(lua.eval("CpBaseHud.DIVIDER_COLOR"), (255, 255, 255), 0.08), "CLASSIC-002 the divider")
    check(lua.eval("CpBaseHud.HEADER_COLOR == CpBaseHud.ON_COLOR"), "CLASSIC-002 the header's accent is the on color")
    check(same_color(lua.eval("CpTextHudElement.defaultColor"), (236, 238, 240)), "CLASSIC-002 text default")
    check(same_color(lua.eval("CpTextHudElement.highlightedColor"), (110, 220, 160)), "CLASSIC-002 text hovered")
    check(same_color(lua.eval("CpTextHudElement.disabledColor"), (110, 116, 124)), "CLASSIC-002 text disabled")


@test
def disabled_text_color():
    lua = classic()
    lua.execute("""
        root = HUDElement.new(Overlay.new(nil, 0, 0, 1, 1), nil, {__index = HUDElement})
        text = CpTextHudElement.new(root, 0.1, 0.1, 16)
        text:setTextDetails("Field work")
        text:setDisabled(true)
        clearDrawn(); text:draw()
        disabled = findDrawnText("Field work").color
        text:setDisabled(false)
        clearDrawn(); text:draw()
        enabled = findDrawnText("Field work").color
    """)
    check(near(lua.eval("disabled[1]"), lua.eval("CpTextHudElement.disabledColor[1]")),
          "CLASSIC-003 a disabled text is drawn in the disabled color")
    check(near(lua.eval("enabled[1]"), lua.eval("CpTextHudElement.defaultColor[1]")),
          "CLASSIC-003 enabled again: the default color")


TOOLBAR = """
fake = setmetatable({lines = {}, toolbarButtonSize = 22, toolbarButtonGap = 4, hMargin = 0.02}, {__index = CpBaseHud})
fake.lines[8] = {right = {0.5, 0.3}}
"""


@test
def toolbar_slots():
    lua = classic()
    lua.execute(TOOLBAR)
    check(lua.eval("CpBaseHud.toolbarButtonSize") == 22 and lua.eval("CpBaseHud.toolbarButtonGap") == 4,
          "CLASSIC-010 22 px buttons, 4 px apart")
    x1, y1 = lua.eval("fake:getToolbarButtonPosition(1)")
    x4, _ = lua.eval("fake:getToolbarButtonPosition(4)")
    check(near(x1, 0.5) and near(y1, 0.3 - 0.02 / 8), "CLASSIC-010 slot 1 at the row's right end")
    check(near(x1 - x4, 3 * 26 / 1920), "CLASSIC-010 slot 4 is 3 * 26 px left of slot 1")
    source = (HERE.parent / "scripts/gui/hud/CpBaseHud.lua").read_text(encoding="utf-8")
    pages = (HERE.parent / "scripts/gui/hud/CpFieldworkHudPage.lua").read_text(encoding="utf-8")
    unloader = (HERE.parent / "scripts/gui/hud/CpCombineUnloaderHudPage.lua").read_text(encoding="utf-8")
    check('addToolbarButton(self.baseHud, 1, "cpIconSprite.play"' in source and
          'addToolbarButton(self.baseHud, 1, "cpIconSprite.pause"' in source, "CLASSIC-010 slot 1: start/stop, pause")
    check('addToolbarButton(self.baseHud, 2, "cpIconSprite.circle"' in source and
          'addToolbarButton(self, 2, "cpIconSprite.eye"' in pages, "CLASSIC-010 slot 2: record, show course")
    check('addToolbarButton(self.baseHud, 3, "cpIconSprite.clear"' in source and
          'addToolbarButton(self, 3, "cpUi.skip"' in unloader, "CLASSIC-010 slot 3: clear course, drive now")
    check('addToolbarButton(self, 4, "cpIconSprite.refresh"' in pages, "CLASSIC-010 slot 4: reverse course")
    lua.execute("btn = fake:addToolbarButton(HUDElement.new(Overlay.new(nil,0,0,1,1), nil, {__index = HUDElement}),"
                " 2, 'cpIconSprite.eye', 14)")
    check(near(lua.eval("btn.overlay.width"), 22 / 1920), "CLASSIC-010 a toolbar button is 22 px round")
    check(near(lua.eval("btn.overlay.x"), lua.eval("(fake:getToolbarButtonPosition(2))")), "CLASSIC-010 at its slot")


CONTENT = """
function recorder(name)
    local b = {name = name, visible = true}
    function b:setBackgroundColor(c) self.background = c end
    function b:setColor(r, g, b2, a) self.color = {r, g, b2, a} end
    function b:setVisible(v) self.visible = v end
    function b:setDisabled() end
    function b:setTextDetails() end
    function b:updateContent() end
    return b
end
hud = setmetatable({}, {__index = CpBaseHud})
for _, n in ipairs({"vehicleNameBtn", "onOffButton", "startStopRecordingBtn", "pauseRecordingBtn", "fieldworkLayout",
                    "baleFinderLayout", "combineUnloaderLayout", "bunkerSiloWorkerLayout", "siloLoaderWorkerLayout",
                    "selectedJobBtn", "clearCourseBtn"}) do
    hud[n] = recorder(n)
end
hud.getActiveHudPage = function() return nil end
car = FakeVehicle.new({})
hud.vehicle = car
car.canRecord = true
function update(active) hud:updateContent(car, FakeStatus.new({active = active})) end
function is(c, d) return c ~= nil and math.abs(c[1] - d[1]) < 1e-9 and math.abs(c[2] - d[2]) < 1e-9 end
"""


@test
def start_stop_button():
    lua = classic()
    lua.execute(CONTENT)
    lua.execute("update(true)")
    check(lua.eval("is(hud.onOffButton.background, CpBaseHud.ON_COLOR)"), "CLASSIC-011 running: the on color behind")
    check(lua.eval("is(hud.onOffButton.color, CpBaseHud.WHITE_COLOR)"), "CLASSIC-011 the icon white")
    lua.execute("update(false)")
    check(lua.eval("hud.onOffButton.background") is None, "CLASSIC-011 not running: the default background")
    check(lua.eval("is(hud.onOffButton.color, CpBaseHud.WHITE_COLOR)"), "CLASSIC-011 the icon always white")


@test
def recording_buttons():
    lua = classic()
    lua.execute(CONTENT)
    lua.execute("car.recording = true; update(false)")
    check(lua.eval("is(hud.startStopRecordingBtn.background, CpBaseHud.RECORDER_ON_COLOR)") and
          lua.eval("is(hud.startStopRecordingBtn.color, CpBaseHud.WHITE_COLOR)"),
          "CLASSIC-012 recording: the recorder color behind a white icon")
    check(lua.eval("hud.pauseRecordingBtn.visible") is True and
          lua.eval("is(hud.pauseRecordingBtn.color, CpBaseHud.OFF_COLOR)"), "CLASSIC-012 the pause button, off color")
    lua.execute("car.recordingPaused = true; update(false)")
    check(lua.eval("is(hud.pauseRecordingBtn.color, CpBaseHud.SEMI_ON_COLOR)"), "CLASSIC-012 paused: half on color")
    lua.execute("car.recording = false; car.recordingPaused = false; update(false)")
    check(lua.eval("hud.startStopRecordingBtn.background") is None and
          lua.eval("is(hud.startStopRecordingBtn.color, CpBaseHud.RECORDER_ON_COLOR)"),
          "CLASSIC-012 not recording: default background, the icon in the recorder color")
    check(lua.eval("hud.pauseRecordingBtn.visible") is False, "CLASSIC-012 no pause button")


@test
def icon_button_hover():
    lua = classic()
    lua.execute("""
        root = HUDElement.new(Overlay.new(nil, 0, 0, 1, 1), nil, {__index = HUDElement})
        icon = Overlay.new("cpIconSprite.play", 0, 0, 12 / 1920, 12 / 1080)
        btn = CpHudIconButtonElement.new(icon, root, 22, {0.2, 0.4, 0.6, 0.05})
        clearDrawn(); btn:draw(); normal = DRAWN[1].color
        btn.hovered = true
        clearDrawn(); btn:draw(); hovered = DRAWN[1].color
    """)
    check(lua.eval("normal[1]") == 0.2 and lua.eval("normal[4]") == 0.05, "CLASSIC-013 not hovered: its own color")
    check(near(lua.eval("hovered[1]"), 0.2 + 0.8 * 0.3) and near(lua.eval("hovered[3]"), 0.6 + 0.4 * 0.3),
          "CLASSIC-013 hovered: 30 % of the way to white")
    check(near(lua.eval("hovered[4]"), 0.2), "CLASSIC-013 alpha: the larger of 0.05 and 0.1, plus 0.1")
    lua.execute("btn2 = CpHudIconButtonElement.new(icon, root, 22, {1, 1, 1, 0.5}); btn2.hovered = true; "
                "clearDrawn(); btn2:draw(); a = DRAWN[1].color[4]")
    check(near(lua.eval("a"), 0.6), "CLASSIC-013 alpha 0.5 hovered: 0.6")
    check(lua.eval("DRAWN[1].filename").endswith("img/hudCircle.dds"), "CLASSIC-013 the background is the disc texture")


@test
def text_cut_short():
    lua = classic()
    lua.execute("""
        root = HUDElement.new(Overlay.new(nil, 0, 0, 1, 1), nil, {__index = HUDElement})
        t = CpTextHudElement.new(root, 0, 0, 16)
        long = "Fendt 1050 Vario with a long name"
        t:setTextDetails(long)
        whole = t.text
        t:setTextLimitWidth(getTextWidth(16 / 1080, "Fendt 1050 V"))
        t:setTextDetails(long)
        cut = t.text
        t:setTextDetails("Fendt")
        short = t.text
    """)
    check(lua.eval("whole") == lua.eval("long"), "CLASSIC-020 without a limit the text stays whole")
    cut = lua.eval("cut")
    check(cut.endswith("...") and len(cut) < len(lua.eval("long")), f"CLASSIC-020 cut short with '...': {cut}")
    check(lua.eval("getTextWidth(16 / 1080, cut)") <= lua.eval("t.textLimitWidth") + 1e-9, "CLASSIC-020 it fits")
    check(lua.eval("short") == "Fendt", "CLASSIC-020 a text that fits stays whole")
    lua.execute("""
        layout = HUDElement.new(Overlay.new(nil, 0, 0, 1, 1), nil, {__index = HUDElement})
        CpGuiUtil.addCopyAndPasteButtons(layout, {}, {}, {[1] = {left = {0.1, 0.2}, right = {0.4, 0.2}}}, 0.01, 0.02, 1)
    """)
    check(near(lua.eval("layout.copyCacheText.textLimitWidth"), 0.3 - 2 * 26 / 1920),
          "CLASSIC-020 the copied course's name leaves room for two toolbar buttons")


@test
def setting_pill():
    lua = classic()
    lua.execute("""
        root = HUDElement.new(Overlay.new(nil, 0, 0, 1, 1), nil, {__index = HUDElement})
        inc = Overlay.new("cpUi.rightArrow", 0, 0, 10 / 1920, 10 / 1080)
        dec = Overlay.new("cpUi.leftArrow", 0, 0, 10 / 1920, 10 / 1080)
        s = CpHudSettingElement.new(root, 0.1, 0.2, 0.4, 0.19, inc, dec, 16, 14)
        pillW = 2 * 20 / 1920 + getTextWidth(14 / 1080, "-100.0 m")
    """)
    check(lua.eval("s.pillElement ~= nil") and near(lua.eval("s.pillElement.overlay.x"), lua.eval("0.4 - pillW") + 10 / 1920),
          "CLASSIC-021 the pill, sized for -100.0 m between two 20 px buttons, ends at the row's end")
    check(near(lua.eval("s.decrementalElement.overlay.x"), lua.eval("0.4 - pillW")) and
          near(lua.eval("s.incrementalElement.overlay.x"), 0.4), "CLASSIC-021 the arrows at the pill's ends")
    check(near(lua.eval("s.textElement.overlay.x"), lua.eval("0.4 - pillW / 2")), "CLASSIC-021 the value centered on it")
    check(near(lua.eval("s.labelElement.textLimitWidth"), lua.eval("0.4 - pillW - 0.1 - 6 / 1920")),
          "CLASSIC-021 the label is cut short before the pill")
    lua.execute("s:setDisabled(true)")
    check(lua.eval("s.incrementalElement:getVisible()") is False and lua.eval("s.pillElement:getVisible()") is False
          and lua.eval("s.decrementalElement:getVisible()") is False, "CLASSIC-021 disabled: no arrows, no pill")
    lua.execute("s:setDisabled(false)")
    check(lua.eval("s.incrementalElement:getVisible()") is True and lua.eval("s.pillElement:getVisible()") is True,
          "CLASSIC-021 enabled again: arrows and pill")
    lua.execute("s:setVisible(false)")
    check(lua.eval("s.decrementalElement:getVisible()") is False and lua.eval("s.pillElement:getVisible()") is False,
          "CLASSIC-021 hidden: no arrows, no pill")
    lua.execute("s:setDisabled(true); s:setVisible(true)")
    check(lua.eval("s.pillElement:getVisible()") is False and lua.eval("s.textElement:getVisible()") is True,
          "CLASSIC-021 shown while disabled: the value, but no arrows or pill")


@test
def button_backgrounds_and_text_colors():
    lua = classic()
    check(same_color(lua.eval("CpHudIconButtonElement.BACKGROUND_COLOR"), (255, 255, 255), 0.07),
          "CLASSIC-004 a round icon button: white at 0.07 behind the icon")
    check(lua.eval("CpHudIconButtonElement.GHOST_COLOR[4]") == 0, "CLASSIC-004 see-through: white at 0")
    lua.execute(TOOLBAR + """
        root = HUDElement.new(Overlay.new(nil, 0, 0, 1, 1), nil, {__index = HUDElement})
        btn = fake:addToolbarButton(root, 1, 'cpIconSprite.play', 12)
        inc = Overlay.new("cpUi.rightArrow", 0, 0, 10 / 1920, 10 / 1080)
        dec = Overlay.new("cpUi.leftArrow", 0, 0, 10 / 1920, 10 / 1080)
        s = CpHudSettingElement.new(root, 0.1, 0.2, 0.4, 0.19, inc, dec, 16, 14)
        fake.wMargin = 0.01; fake.lines[3] = {left = {0.1, 0.25}}
        line = fake:addLeftLineTextButtonWithIcon(root, 3, 14, function() end, nil, 16, 16, 'cpIconSprite.eye')
        local o = line.children[1].overlay
        square = {o.r, o.g, o.b, o.a}
    """)
    check(lua.eval("btn.defaultBackgroundColor == CpHudIconButtonElement.BACKGROUND_COLOR"),
          "CLASSIC-004 the toolbar's buttons: white at 0.07")
    check(lua.eval("s.incrementalElement.defaultBackgroundColor == CpHudIconButtonElement.GHOST_COLOR") and
          lua.eval("s.decrementalElement.defaultBackgroundColor == CpHudIconButtonElement.GHOST_COLOR"),
          "CLASSIC-004 a setting row's arrows are see-through until hovered")
    source = (HERE.parent / "scripts/gui/hud/CpBaseHud.lua").read_text(encoding="utf-8")
    check("CpHudIconButtonElement.new(exitBtnOverlay, self.baseHud, headerBtnSize, CpHudIconButtonElement.GHOST_COLOR)"
          in source and "CpHudIconButtonElement.new(helpMenuOverlay, self.baseHud, headerBtnSize, "
          "CpHudIconButtonElement.GHOST_COLOR)" in source, "CLASSIC-004 the header's close and help buttons too")
    check(same_color(lua.eval("square"), (32, 36, 42)), "CLASSIC-004 the square behind a line button's icon")
    pages = (HERE.parent / "scripts/gui/hud/CpFieldworkHudPage.lua").read_text(encoding="utf-8")
    check("self.headerFontSize - 2, RenderText.ALIGN_RIGHT, self.SECONDARY_TEXT_COLOR)" in source,
          "CLASSIC-005 the header's right text in the secondary text color")
    check("CpBaseHud.defaultFontSize, RenderText.ALIGN_RIGHT, CpBaseHud.SECONDARY_TEXT_COLOR)" in pages and
          "self.waypointProgressBtn:setTextColorChannels(unpack(CpBaseHud.SECONDARY_TEXT_COLOR))" in pages,
          "CLASSIC-005 the time left and the waypoint progress in the secondary text color")
    check("self.selectedJobBtn:setTextColorChannels(unpack(self.ON_COLOR))" in source,
          "CLASSIC-005 the selected job in the on color")
