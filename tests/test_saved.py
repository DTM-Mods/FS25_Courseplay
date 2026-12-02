"""Saved tab (docs/specs/saved.md, SAVED): Courseplay's saved courses in the panel. CpModernHud.lua as shipped; the
course storage, its files and the game's text dialog are tests/lua/ stand-ins (panel_env.lua)."""
from harness import check, runtime, test

SCENE = """
g_time = 100000
root = makeStorage()
FIELD_AREAS = {{7, -60, -60, 60, 60}, {9, 100, 100, 200, 200}}
me = FakeVehicle.new({name = "Lead", x = 0, z = 0, generatorOptions = {workWidth = 6}})
me.course = fieldCourse({})
hud = openPanel(me)
--- a course file: its header (work width, first waypoint) and the course it loads
function file(folder, name, width, x, z, o)
    o = o or {}
    local f = FakeEntry.new(name, false, folder, width and {workWidth = width, x = x, z = z, multi = o.multi} or nil)
    f.course = fieldCourse({name = name, workWidth = width})
    table.insert(folder.entries, f)
    return f
end
function folder(name)
    local d = FakeEntry.new(name, true, root)
    table.insert(root.entries, d)
    return d
end
function show() hud:showView(CpModernHud.VIEW_SAVED); for _ = 1, 10 do frame(hud) end end
"""


def saved(extra=""):
    lua = runtime(panel=True)
    lua.execute(SCENE)
    lua.execute(extra)
    return lua


@test
def the_list():
    lua = saved("a = folder('Autumn'); file(a, 'Wheat 7', 6, 200, 200); file(root, 'Top course', 6, 150, 150); show()")
    check(lua.eval("hasDrawnText('Autumn') and hasDrawnText('Top course')"), "SAVED-001 the folders and courses at the top")
    check(not lua.eval("hasDrawnText('Wheat 7')"), "SAVED-001 not what is in a folder")
    lua.execute("clickText(hud, 'Open'); frame(hud)")
    check(lua.eval("hasDrawnText('Wheat 7')") and not lua.eval("hasDrawnText('Top course')"), "SAVED-001 Open shows the folder")
    lua.execute("clickText(hud, '< All folders'); frame(hud)")
    check(lua.eval("hasDrawnText('Top course')"), "SAVED-014 < All folders goes back to the top")
    lua.execute("file(root, 'Late', 6, 150, 150); frame(hud)")
    check(not lua.eval("hasDrawnText('Late')"), "SAVED-001 kept for 2 s")
    lua.execute("g_time = g_time + 2001; frame(hud)")
    check(lua.eval("hasDrawnText('Late')"), "SAVED-001 read again after 2 s")
    lua.execute("for i = 1, 8 do file(root, 'Many' .. i, 6, 150, 150) end; g_time = g_time + 2001; frame(hud)")
    rows = [t for t in lua.eval("drawnTexts()").values() if t.startswith("Many") or t in ["Autumn", "Top course", "Late"]]
    check(len(rows) == 6, f"SAVED-001 6 rows at once: {rows}")
    lua.execute("local w = hud.wheelElements[1]; wheelAt(hud, w.x + 0.01, w.y + 0.01, false); frame(hud)")
    check(lua.eval("hud.savedScroll") == 1, "SAVED-001 the wheel scrolls")
    check(lua.eval("g_Courseplay.courseStorage.refreshes") >= 1, "SAVED-001 showing the tab reads the storage again")


@test
def courses_on_this_field_first():
    lua = saved("""
        a = folder('Autumn')
        file(a, 'Zeta', 6, 10, 10)
        file(root, 'Beta wide', 12, 20, 20)
        file(root, 'Alpha', 6, 30, 30)
        file(root, 'Elsewhere', 6, 150, 150)
        show()
    """)
    order = [t for t in lua.eval("drawnTexts()").values() if t in ["Zeta", "Beta wide", "Alpha", "Elsewhere", "Autumn"]]
    check(order[:3] == ["Alpha", "Zeta", "Beta wide"],
          f"SAVED-002 the courses on this field first, the vehicle's width before the others, by name: {order}")
    check(order[3:] == ["Autumn", "Beta wide", "Alpha"], f"SAVED-002 then the folder and courses as usual: {order}")
    check(lua.eval("hasDrawnText('Field 7: 3 courses')"), "SAVED-002 the line above says how many on this field")
    lua.execute("""
        -- (a bar is drawn as a rounded rectangle: two thin side parts at the same height)
        bars, seen = {}, {}
        for _, o in ipairs(DRAWN) do
            local key = string.format('%.5f', o.y)
            if o.kind == 'overlay' and o.w < 4 / 1920 and o.h > 0.02 and o.x < hud.box.x + 0.01 and not seen[key] then
                seen[key] = true; table.insert(bars, o)
            end
        end
    """)
    colors = [lua.eval(f"sameColor(bars[{i}].color, shown(CpModernHud.C.warn))") for i in range(1, lua.eval("#bars") + 1)]
    check(colors == [False, False, True], f"SAVED-002 a mark on the left, in the warning color when the width differs: {colors}")
    lua.execute("me:setPosition(500, 500); g_time = g_time + 2001; frame(hud)")
    check(lua.eval("hasDrawnText('Entries: 4')"), "SAVED-002 off any field: Entries: N")


@test
def reading_headers():
    lua = saved("for i = 1, 5 do file(root, 'C' .. i, 6, 150, 150) end; file(root, 'Here', 6, 0, 0, {multi = true})"
                "; hud:showView(CpModernHud.VIEW_SAVED); FILE_LOADS = 0; frame(hud)")
    check(lua.eval("FILE_LOADS") == 2, "SAVED-003 two files per frame")
    check(lua.eval("hasDrawnText('Reading the courses...')"), "SAVED-002 Reading the courses... meanwhile")
    lua.execute("frame(hud); frame(hud); frame(hud)")
    check(lua.eval("FILE_LOADS") == 6, "SAVED-003 each file once")
    check(lua.eval("hasDrawnText('Field 7: 1 courses')"), "SAVED-003 a team course's first waypoint is its first lane's")
    lua.execute("""
        bad = file(root, 'Broken'); g_time = g_time + 2001; frame(hud); frame(hud)
        h = hud.courseHeaders[bad:getFullPath()]
    """)
    check(lua.eval("h") is False and not lua.eval("hasDrawnText('Reading the courses...')"),
          "SAVED-003 a file that can't be read counts as read")
    lua.execute("frame(hud); n = FILE_LOADS; g_time = g_time + 2001; frame(hud)")
    check(lua.eval("FILE_LOADS") == lua.eval("n"), "SAVED-003 a file read is kept")


@test
def course_rows():
    lua = saved("a = folder('Autumn'); file(a, 'Zeta', 12, 10, 10); file(root, 'Plain', 6, 150, 150); show()")
    check(lua.eval("hasDrawnText('Autumn · Field 7')") and lua.eval("hasDrawnText(' · 12.0 m')"),
          f"SAVED-004 the folder, the field and the width: {lua.eval('allTexts()')}")
    check(lua.eval("textColorIs(' · 12.0 m', 'warn')"), "SAVED-004 the width in the warning color when it differs")
    check(lua.eval("hasDrawnText('Field 9')") and lua.eval("textColorIs(' · 6.0 m', 'muted')"), "SAVED-004 a matching width muted")
    lua.execute("a.name = 'An autumn folder with a long name'; g_time = g_time + 2001; hud.courseHeaders = nil; frame(hud); frame(hud)")
    check(lua.eval("hasDrawnText('12.0 m')") and not lua.eval("drawnContaining('An autumn folder · ') ~= nil"),
          "SAVED-004 no room: only the width")


@test
def folder_rows():
    lua = saved("a = folder('Autumn'); file(a, 'X', 6, 150, 150); file(a, 'Y', 6, 150, 150); e = folder('Empty'); show()")
    check(lua.eval("hasDrawnText('Courses: 2')") and lua.eval("hasDrawnText('Courses: 0')"), "SAVED-005 how many courses")
    deletes = lua.eval("#findTextsNamed('Delete')")
    check(deletes == 1, "SAVED-005 only the empty folder can be deleted")
    lua.execute("clickText(hud, 'Delete'); frame(hud)")
    check(lua.eval("hasDrawnText('Delete Empty?')"), "SAVED-013 it asks first")
    lua.execute("clickText(hud, 'Delete'); frame(hud)")
    check(lua.eval("hasDrawnText('Deleted: Empty')") and lua.eval("root:getEntryByName('Empty')") is None,
          "SAVED-013 Deleted: <name>")
    lua.execute("hud.confirmDelete = 'Autumn'; frame(hud); clickText(hud, 'Delete'); frame(hud)")
    check(lua.eval("hasDrawnText('Autumn is not empty.')"), "SAVED-013 a folder that isn't empty")


@test
def load_and_go():
    lua = saved("file(root, 'Wheat', 6, 150, 150); file(root, 'Wide', 12, 150, 150); me.course = nil; show()")
    lua.execute("clickDrawn(hud, findTextsNamed('Load')[1]); frame(hud)")
    check(lua.eval("me.course ~= nil and me.course.name") == "Wheat", "SAVED-010 Load puts the course on the vehicle")
    check(lua.eval("CpModernHud.view") == "course" and lua.eval("hasDrawnText('Loaded: Wheat')"),
          "SAVED-010 says so and shows the Course tab")
    lua.execute("show(); clickDrawn(hud, findTextsNamed('Load')[2]); frame(hud)")
    check(lua.eval("shownText('Loaded. The course is 12.0 m wide, the implement 6.0 m.')"), "SAVED-010 widths differ: warns")
    lua.execute("root.entries[1].course = nil; me.course = nil; show(); clickDrawn(hud, findTextsNamed('Load')[1]); frame(hud)")
    check(lua.eval("hasDrawnText('Could not load Wheat.')") and lua.eval("CpModernHud.view") == "saved",
          "SAVED-010 no course afterwards: Could not load")
    lua.execute("me.aiActive = true; frame(hud)")
    check(not lua.eval("isClickableDrawn(hud, findTextsNamed('Load')[1])"), "SAVED-010 not while a helper drives")
    lua.execute("me.aiActive = false; root.entries[1].course = fieldCourse({name = 'Wheat'}); frame(hud)"
                "; clickDrawn(hud, findTextsNamed('Go')[1]); frame(hud)")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 1 and lua.eval("CpModernHud.view") == "course",
          "SAVED-011 Go loads it, shows the Course tab and starts it")
    lua.execute("show(); clickDrawn(hud, findTextsNamed('Go')[2]); frame(hud)")
    check(lua.eval("shownText('Loaded. The course is 12.0 m wide')"), "SAVED-011 with the width warning")
    lua.execute("me.canFieldWork = false; show()")
    check(lua.eval("shownText('Go (load, drive there with AutoDrive and start) needs a field implement attached.')")
          and not lua.eval("isClickableDrawn(hud, findTextsNamed('Go')[1])"), "SAVED-011 no field implement: grayed, says why")


@test
def save_and_rename():
    lua = saved("file(root, 'Wheat', 6, 150, 150); show()")
    lua.execute("clickText(hud, 'Save this course')")
    check(lua.eval("DIALOG ~= nil and DIALOG.defaultText") == "Field 7", "SAVED-012 Save asks a name, offering the course's")
    lua.execute("answerDialog('My:Field/7'); frame(hud)")
    check(lua.eval("root:getEntryByName('MyField7') ~= nil") and lua.eval("me:countCalls('saveCpCourses')") == 1,
          "SAVED-012 cleaned to a file name, the course stored in the open folder")
    check(lua.eval("hasDrawnText('Saved: MyField7')"), "SAVED-012 Saved: <name>")
    lua.execute("frame(hud); clickText(hud, 'Save this course'); answerDialog('Wheat'); frame(hud)")
    check(lua.eval("hasDrawnText('Wheat already exists.')"), "SAVED-012 a name that exists")
    lua.execute("me.saveResult = false; frame(hud); clickText(hud, 'Save this course'); answerDialog('New one'); frame(hud)")
    check(lua.eval("hasDrawnText('Could not save New one.')"), "SAVED-012 Could not save")
    lua.execute("g_time = g_time + 2001; frame(hud); clickDrawn(hud, findTextsNamed('Rename')[1]); answerDialog('Barley'); frame(hud)")
    check(lua.eval("root:getEntryByName('Barley') ~= nil"), "SAVED-012 Rename")
    lua.execute("g_time = g_time + 2001; frame(hud); clickDrawn(hud, findTextsNamed('Rename')[1]); answerDialog('MyField7'); frame(hud)")
    check(lua.eval("hasDrawnText('MyField7 already exists.')"), "SAVED-012 renaming to a name that exists")
    lua.execute("r = g_Courseplay.courseStorage.refreshes; frame(hud); clickText(hud, 'Save this course'); answerDialog('x', false)")
    check(lua.eval("g_Courseplay.courseStorage.refreshes") == lua.eval("r"), "SAVED-012 Cancel in the dialog does nothing")
    lua.execute("me.course = nil; frame(hud)")
    check(not lua.eval("hasDrawnText('Save this course')"), "SAVED-012 Save only with a course")


@test
def delete_a_course():
    lua = saved("f = file(root, 'Wheat', 6, 150, 150); show()")
    lua.execute("r = g_Courseplay.courseStorage.refreshes; clickText(hud, 'Delete'); frame(hud)")
    check(lua.eval("hasDrawnText('Delete Wheat?')") and lua.eval("root:getEntryByName('Wheat') ~= nil"), "SAVED-013 asks first")
    lua.execute("clickText(hud, 'Cancel'); frame(hud)")
    check(not lua.eval("hasDrawnText('Delete Wheat?')"), "SAVED-013 Cancel")
    lua.execute("clickText(hud, 'Delete'); frame(hud); f.delete = function() return false end; clickText(hud, 'Delete'); frame(hud)")
    check(lua.eval("hasDrawnText('Could not delete Wheat.')"), "SAVED-013 Could not delete")
    check(lua.eval("g_Courseplay.courseStorage.refreshes") > lua.eval("r"), "SAVED-001 read again after a delete")


@test
def new_folder_and_manager():
    lua = saved("show(); clickText(hud, 'New folder')")
    check(lua.eval("DIALOG ~= nil"), "SAVED-014 New folder asks a name")
    lua.execute("answerDialog('Spring'); g_time = g_time + 2001; frame(hud)")
    check(lua.eval("root:getEntryByName('Spring') ~= nil") and lua.eval("hasDrawnText('Spring')"), "SAVED-014 makes it")
    lua.execute("clickText(hud, 'New folder'); answerDialog('Spring'); frame(hud)")
    check(lua.eval("hasDrawnText('Spring already exists.')"), "SAVED-014 a name that exists")
    lua.execute("clickText(hud, 'Full course manager (move, copy, editor)')")
    check(lua.eval("publishedMenu('GUI_CP_INGAME_OPEN_COURSE_MANAGER')"), "SAVED-015 opens Courseplay's course manager")


@test
def nothing_saved():
    lua = saved("show()")
    check(lua.eval("hasDrawnText('Nothing saved here yet.')"), "SAVED-016 without entries")
