// Pop!_OS style tiling. Each screen of each desktop is a tree: a new window shares the space of the
// window that was active, split along its longer side. Dialogs and fixed-size windows keep floating.
var GAP = 8;
var on = true;
var trees = {};        // "desktop/screen" -> node. A leaf has `window`; a split has `a`, `b`, `wide` and `part`.
var before = {};       // where windows were before they were tiled
var recent = null;     // the last active tiled window
var arranging = false;

function id(w) { return String(w.internalId); }
function key(desktop, output) { return desktop.id + "/" + output.name; }
function spot(w) { return key(w.desktops.length ? w.desktops[0] : workspace.currentDesktop, w.output); }

function fits(w) {
    return w && w.normalWindow && w.managed && !w.deleted && !w.transient && !w.modal && w.resizeable && w.moveable
        && !w.minimized && !w.fullScreen && w.desktops.length === 1
        && !(w.minSize.width === w.maxSize.width && w.minSize.height === w.maxSize.height);
}

function find(node, w) {
    if (!node) return null;
    if (node.window) return node.window === w ? node : null;
    return find(node.a, w) || find(node.b, w);
}
function home(w) {     // which tree a window is in
    for (var k in trees) if (find(trees[k], w)) return k;
    return null;
}
function leaves(node) { return !node ? [] : node.window ? [node] : leaves(node.a).concat(leaves(node.b)); }
function swap(root, old, now) {   // put `now` where `old` is
    if (root === old) return now;
    if (!root.window) { root.a = swap(root.a, old, now); root.b = swap(root.b, old, now); }
    return root;
}

function area(k) {
    var parts = k.split("/"), name = parts.slice(1).join("/");
    var output = workspace.screens.find(function (s) { return s.name === name; });
    var desktop = workspace.desktops.find(function (d) { return d.id === parts[0]; });
    if (!output || !desktop) return null;
    var r = workspace.clientArea(KWin.MaximizeArea, output, desktop);
    return { x: r.x + GAP / 2, y: r.y + GAP / 2, width: r.width - GAP, height: r.height - GAP };
}

function place(node, r) {
    node.area = r;
    if (node.window) {
        var w = node.window, g = { x: Math.round(r.x + GAP / 2), y: Math.round(r.y + GAP / 2),
                                   width: Math.round(r.width - GAP), height: Math.round(r.height - GAP) };
        if (w.maximizeMode) w.setMaximize(false, false);
        w.frameGeometry = g;
        return;
    }
    var first = (node.wide ? r.width : r.height) * node.part;
    if (node.wide) {
        place(node.a, { x: r.x, y: r.y, width: first, height: r.height });
        place(node.b, { x: r.x + first, y: r.y, width: r.width - first, height: r.height });
    } else {
        place(node.a, { x: r.x, y: r.y, width: r.width, height: first });
        place(node.b, { x: r.x, y: r.y + first, width: r.width, height: r.height - first });
    }
}
function arrange(k) {
    var r = trees[k] && area(k);
    if (!on || !r) return;
    arranging = true;
    place(trees[k], r);
    arranging = false;
}

function add(w) {
    if (!on || !fits(w) || home(w)) return;
    var k = spot(w), root = trees[k], all = leaves(root);
    if (!before[id(w)]) { var g = w.frameGeometry; before[id(w)] = { x: g.x, y: g.y, width: g.width, height: g.height }; }
    if (!root) {
        trees[k] = { window: w };
    } else {
        var host = (recent !== w && find(root, recent)) || all[all.length - 1];
        if (!host.area) place(root, area(k));
        var split = { a: { window: host.window }, b: { window: w }, wide: host.area.width >= host.area.height, part: 0.5 };
        trees[k] = swap(root, host, split);
    }
    arrange(k);
}
function remove(w) {
    var k = home(w);
    if (!k) return;
    function without(node) {
        if (node.window) return node.window === w ? null : node;
        var a = without(node.a), b = without(node.b);
        if (!a || !b) return a || b;
        node.a = a; node.b = b;
        return node;
    }
    trees[k] = without(trees[k]);
    if (!trees[k]) delete trees[k];
    arrange(k);
}
function refresh(w) {   // after something about a window changed
    if (arranging || !on) return;
    if (fits(w)) {
        var k = home(w);
        if (k && k !== spot(w)) remove(w);
        add(w);
    } else {
        remove(w);
    }
}

// Letting go after a drag: over another tile the two change places, otherwise the window goes back.
function dropped(w, moved, start) {
    var k = home(w);
    if (!on || !k) return;
    var mine = find(trees[k], w);
    if (moved) {
        var p = workspace.cursorPos, to = key(workspace.currentDesktop, workspace.screenAt(p));
        if (to !== k) { remove(w); add(w); return; }
        var other = leaves(trees[k]).find(function (n) {
            return n !== mine && p.x >= n.area.x && p.x < n.area.x + n.area.width && p.y >= n.area.y && p.y < n.area.y + n.area.height;
        });
        if (other) { mine.window = other.window; other.window = w; }
    } else {
        var g = w.frameGeometry;
        resize(trees[k], mine, g, start);
    }
    arrange(k);
}
// Move the dividers that the dragged edges belong to.
function resize(node, leaf, g, start) {
    if (node.window) return node === leaf;
    var inA = resize(node.a, leaf, g, start), inB = !inA && resize(node.b, leaf, g, start);
    if (!inA && !inB) return false;
    var r = node.area, size = node.wide ? r.width : r.height, from = node.wide ? r.x : r.y;
    var edge = node.wide ? (inA ? g.x + g.width : g.x) : (inA ? g.y + g.height : g.y);
    var old = node.wide ? (inA ? start.x + start.width : start.x) : (inA ? start.y + start.height : start.y);
    var line = from + size * node.part;
    if (Math.abs(edge - old) > 1 && Math.abs(old - line) <= GAP) {
        node.part = Math.max(0.1, Math.min(0.9, (edge + (inA ? GAP / 2 : -GAP / 2) - from) / size));
    }
    return true;
}

function watch(w) {
    if (!w.normalWindow) return;
    var moving = false, start = null;
    w.interactiveMoveResizeStarted.connect(function () {
        moving = w.move;
        var g = w.frameGeometry;
        start = { x: g.x, y: g.y, width: g.width, height: g.height };
    });
    w.interactiveMoveResizeFinished.connect(function () { dropped(w, moving, start); });
    w.minimizedChanged.connect(function () { refresh(w); });
    w.fullScreenChanged.connect(function () { refresh(w); });
    w.desktopsChanged.connect(function () { refresh(w); });
    w.outputChanged.connect(function () { if (!w.move) refresh(w); });
    add(w);
}

function toggle() {
    on = !on;
    if (on) {
        workspace.stackingOrder.forEach(add);
    } else {
        trees = {};
        workspace.stackingOrder.forEach(function (w) {
            if (before[id(w)]) w.frameGeometry = before[id(w)];
        });
        before = {};
    }
    callDBus("org.kde.plasmashell", "/org/kde/osdService", "org.kde.osdService", "showText",
             "preferences-system-windows", on ? "Tiling on" : "Tiling off");
}

recent = workspace.activeWindow;
workspace.stackingOrder.forEach(watch);
workspace.windowAdded.connect(watch);
workspace.windowRemoved.connect(function (w) { delete before[id(w)]; if (recent === w) recent = null; remove(w); });
workspace.windowActivated.connect(function (w) { if (w && home(w)) recent = w; });
workspace.screensChanged.connect(function () { for (var k in trees) arrange(k); });
registerShortcut("SwitcherooTiling", "Switcheroo: turn tiling on or off", "Meta+Y", toggle);
