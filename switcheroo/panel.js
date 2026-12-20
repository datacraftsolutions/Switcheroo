// Arranges the taskbar for a look. `spec` is added in front of this file.
// The user's own panel always keeps the tray, clock and any other widgets. The launcher and apps
// sit in it for Windows looks, and move to a separate dock for the others.
var DRAWER = "org.switcheroo.drawer", KICKOFF = "org.kde.plasma.kickoff";
var LAUNCHERS = /kickoff|kicker|menu|launcher|drawer/i, TASKS = /\.(icontasks|taskmanager)$/;
var SPACER = "org.kde.plasma.panelspacer", MENU = "org.kde.plasma.appmenu", CLOCK = "org.kde.plasma.digitalclock";

function mark(item, key) {          // read a Switcheroo note from a panel or widget
    item.currentConfigGroup = ["Switcheroo"];
    return String(item.readConfig(key, ""));
}
function note(item, key, value) {
    item.currentConfigGroup = ["Switcheroo"];
    item.writeConfig(key, value);
}
function find(panel, test) {
    // Removed widgets can stay listed for a moment, so the menu bar is ruled out by name.
    return panel ? panel.widgets().filter(function (w) { return w.type !== MENU && test.test(w.type); })[0] : undefined;
}
function copy(widget, panel, fallback) {
    var made = panel.addWidget(widget ? widget.type : fallback);
    if (!widget) return made;
    widget.configGroups.forEach(function (g) {
        widget.currentConfigGroup = [g];
        made.currentConfigGroup = [g];
        widget.configKeys.forEach(function (k) {
            var value = widget.readConfig(k, "");
            // Pinned apps are read as text but have to be written as a list.
            made.writeConfig(k, k === "launchers" ? String(value).split(",").filter(Boolean) : value);
        });
    });
    made.reloadConfig();
    return made;
}
function own(panel, type) {
    var w = panel.addWidget(type);
    note(w, "own", "1");
    return w;
}
// Plasma places new widgets a moment later, so the order is noted here and applied by order.js.
function order(panel, list) { note(panel, "order", list.map(function (w) { return w.id; }).join(",")); }
var gone = [];
function drop(w) { gone.push(w.id); w.remove(); }
function kept(panel) { return panel.widgets().filter(function (w) { return gone.indexOf(w.id) < 0; }); }

// Only a panel that was hidden here is shown again, so the user's own choice stays.
function hide(panel, on) {
    if (on) { panel.hiding = "autohide"; note(panel, "hid", "1"); }
    else if (mark(panel, "hid") === "1") { panel.hiding = "none"; note(panel, "hid", ""); }
}

// Find the pieces
panels().forEach(function (p) { if (mark(p, "bar") === "1") p.remove(); });   // from older versions
var dock = panels().filter(function (p) { return mark(p, "dock") === "1"; })[0];
var mine = panels().filter(function (p) { return mark(p, "dock") !== "1"; });
var main = mine.filter(function (p) { return p.widgets("org.kde.plasma.systemtray").length; })[0]
    || mine.filter(function (p) { return find(p, TASKS); })[0] || mine[0];

if (main) {
    main.widgets().forEach(function (w) { if (mark(w, "own") === "1" || w.type === SPACER) drop(w); });
    var launcher = find(main, LAUNCHERS) || find(dock, LAUNCHERS);
    var tasks = find(main, TASKS) || find(dock, TASKS);
    var home = spec.bar ? (dock || new Panel) : main;
    var inHome = function (w) { return w && home.widgetIds.indexOf(w.id) >= 0; };
    var moved = [];
    // The drawer replaces the user's launcher and remembers which one it was.
    var isDrawer = launcher && launcher.type === DRAWER;
    var before = isDrawer ? mark(launcher, "was") || KICKOFF : launcher ? launcher.type : KICKOFF;
    var wanted = spec.drawer ? DRAWER : before;
    if (!launcher || launcher.type !== wanted) {
        if (launcher) moved.push(launcher);
        launcher = home.addWidget(wanted);
    } else if (!inHome(launcher)) {
        moved.push(launcher);
        launcher = copy(launcher, home);
    }
    if (spec.drawer) {
        note(launcher, "was", before);
        launcher.currentConfigGroup = ["General"];
        launcher.writeConfig("look", spec.drawer);
        launcher.writeConfig("dark", spec.dark);
        launcher.writeConfig("centered", spec.centered);
        launcher.reloadConfig();
    }
    if (!inHome(tasks)) { var b = copy(tasks, home, "org.kde.plasma.icontasks"); if (tasks) moved.push(tasks); tasks = b; }
    moved.forEach(drop);
    var clock = main.widgets(CLOCK)[0];

    if (spec.bar) {
        note(home, "dock", "1");
        main.location = "top";
        main.alignment = "center"; main.lengthMode = "fill"; main.floating = false; main.height = spec.barHeight;
        home.widgets(SPACER).forEach(drop);
        home.location = spec.location;
        home.alignment = spec.fit && !spec.centered ? "left" : "center"; home.lengthMode = spec.fit ? "fit" : "fill"; home.floating = spec.floating; home.height = spec.height;
        hide(home, spec.hide);
        hide(main, false);
        var apps = spec.last ? [tasks, launcher] : [launcher, tasks];
        order(home, spec.centered && !spec.fit ? [own(home, SPACER)].concat(apps, own(home, SPACER)) : apps);
        var rest = kept(main).filter(function (w) { return !clock || w.id !== clock.id; });
        if (spec.bar === "menu") order(main, [own(main, MENU), own(main, SPACER)].concat(rest, clock || []));
        if (spec.bar === "clock-left") order(main, [].concat(clock || [], own(main, SPACER), rest));
        if (spec.bar === "clock-center") order(main, [own(main, SPACER)].concat(clock || [], own(main, SPACER), rest));
    } else {
        if (dock) dock.remove();
        main.location = spec.location;
        hide(main, spec.hide);
        main.alignment = "center"; main.lengthMode = "fill"; main.floating = spec.floating; main.height = spec.height;
        var others = kept(main).filter(function (w) { return w.id !== launcher.id && w.id !== tasks.id; });
        order(main, (spec.centered ? [own(main, SPACER), launcher, tasks, own(main, SPACER)] : [launcher, tasks]).concat(others));
    }
}
