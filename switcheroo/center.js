// Spacers keep their old size after a reorder until a setting changes. `expand` is added in front.
panels().forEach(function (p) {
    p.widgets("org.kde.plasma.panelspacer").forEach(function (w) {
        w.currentConfigGroup = ["Switcheroo"];
        if (String(w.readConfig("own", "")) !== "1") return;
        w.currentConfigGroup = ["General"];
        w.writeConfig("expanding", expand);
        w.reloadConfig();
    });
});
