// Puts widgets in the order noted by panel.js. Prints "ok" once nothing had to move.
var moved = false;
panels().forEach(function (p) {
    p.currentConfigGroup = ["Switcheroo"];
    var ids = String(p.readConfig("order", "")).split(",").filter(Boolean).map(Number);
    if (!ids.length) return;
    var now = p.widgets().slice().sort(function (a, b) { return a.index - b.index; }).map(function (w) { return w.id; });
    if (now.join() === ids.join()) return;
    moved = true;
    // Left to right, and only what is out of place: setting the same position again moves a widget.
    ids.forEach(function (id, i) {
        var w = p.widgetById(id);
        if (w && w.index !== i) w.index = i;
    });
});
print(moved ? "moved" : "ok");
