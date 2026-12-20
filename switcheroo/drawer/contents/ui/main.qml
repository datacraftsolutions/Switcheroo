import QtQuick
import QtQuick.Layouts
import QtCore
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.kde.coreaddons as KCoreAddons
import org.kde.kcmutils as KCMUtils
import org.kde.plasma.private.kicker as Kicker

PlasmoidItem {
    id: root

    readonly property string look: Plasmoid.configuration.look
    readonly property bool dark: Plasmoid.configuration.dark
    readonly property bool fullScreen: ["macos", "ipad", "pixel", "ubuntu", "popos"].indexOf(look) >= 0
    readonly property bool open: popup.visible || (cover.item !== null && cover.item.visible)
    property string query: ""

    // Models, shared by every layout
    readonly property var allApps: appsRoot.ready ? appsRoot.modelForRow(0) : null
    readonly property var favorites: appsRoot.favoritesModel
    readonly property var categories: categoryRoot
    readonly property var results: runner.count > 0 ? runner.modelForRow(0) : null
    readonly property var documents: recentDocs
    readonly property var session: sessionModel
    readonly property string userName: user.fullName || user.loginName
    readonly property url userFace: user.faceIconUrl

    // The button is the "full" view, so Plasma does not open a popup of its own.
    preferredRepresentation: fullRepresentation
    compactRepresentation: null
    fullRepresentation: MouseArea {
        Layout.minimumWidth: Plasmoid.formFactor !== PlasmaCore.Types.Horizontal ? 0 : root.look === "winxp" ? Math.round(height * 2.9) : height
        Layout.maximumWidth: Plasmoid.formFactor === PlasmaCore.Types.Horizontal ? Layout.minimumWidth : -1
        Layout.minimumHeight: Plasmoid.formFactor === PlasmaCore.Types.Vertical ? width : 0
        hoverEnabled: true
        Accessible.name: "Apps"
        Accessible.role: Accessible.Button
        onClicked: root.toggle()
        Rectangle {
            anchors.fill: parent
            radius: 4
            color: Qt.alpha(Kirigami.Theme.textColor, parent.containsMouse && root.look !== "winxp" ? 0.12 : 0)
        }
        StartIcon {
            anchors.fill: parent
            look: root.look
            opacity: parent.containsMouse && root.look === "winxp" ? 0.88 : 1
        }
    }

    Plasmoid.icon: "applications-all"
    Plasmoid.title: "Apps"
    Plasmoid.onActivated: toggle()

    function toggle() {
        query = "";
        safe = freeArea();
        if (fullScreen) {
            popup.visible = false;
            if (cover.item) cover.item.toggle();
        } else if (popup.visible) {
            popup.visible = false;
        } else {
            popup.place();
            popup.visible = true;
            popup.requestActivate();
        }
        if (open) {
            recentDocs.refresh();
            const page = fullScreen ? cover.item.mainItem : popupLoader.item;
            if (page && page.opened) page.opened();
        }
    }
    function close() {
        popup.visible = false;
        if (cover.item && cover.item.visible) cover.item.toggle();
        query = "";
    }
    function launch(model, row) {
        if (!model || row < 0) return;
        model.trigger(row, "", null);
        close();
    }
    function runSession(id) {
        for (let row = 0; row < sessionModel.count; row++) {
            if (sessionModel.data(sessionModel.index(row, 0), favoriteIdRole) === id) {
                launch(sessionModel, row);
                return;
            }
        }
    }
    // The part of the screen that panels and docks leave free
    function freeArea() {
        const c = Plasmoid.containment;
        return c.corona.availableScreenRect(c.screen);
    }
    property rect safe: Qt.rect(0, 0, 0, 0)

    // A new user has nothing pinned, which would leave half the menu empty.
    Timer {
        interval: 3000
        running: !Plasmoid.configuration.seeded
        onTriggered: {
            if (root.favorites.count === 0)
                root.favorites.portOldFavorites(["preferred://browser", "org.kde.dolphin.desktop", "systemsettings.desktop",
                    "org.kde.discover.desktop", "org.kde.konsole.desktop", "org.kde.kate.desktop", "org.kde.plasma-systemmonitor.desktop"]);
            Plasmoid.configuration.seeded = true;
        }
    }
    readonly property int favoriteIdRole: Qt.UserRole + 3
    function openFolder(place) {
        Qt.openUrlExternally(StandardPaths.writableLocation(StandardPaths[place]));
        close();
    }
    function openSettings(page) {
        if (page) {
            KCMUtils.KCMLauncher.openSystemSettings(page);
            close();
            return;
        }
        for (let row = 0; allApps && row < allApps.count; row++) {
            if (String(allApps.data(allApps.index(row, 0), favoriteIdRole)).indexOf("systemsettings") >= 0) {
                launch(allApps, row);
                return;
            }
        }
    }

    onQueryChanged: runner.query = query

    Kicker.RootModel {
        id: appsRoot
        property bool ready: false
        autoPopulate: false
        appNameFormat: 0
        flat: true
        sorted: true
        showSeparators: false
        appletInterface: root
        showAllApps: true
        showAllAppsCategorized: false
        showTopLevelItems: false
        showRecentApps: false
        showRecentDocs: false
        showPowerSession: false
        Component.onCompleted: {
            favoritesModel.initForClient("org.switcheroo.drawer.favorites");
            refresh();
        }
        onCountChanged: ready = count > 0
    }
    Kicker.RootModel {
        id: categoryRoot
        autoPopulate: false
        appNameFormat: 0
        flat: true
        sorted: true
        showSeparators: false
        appletInterface: root
        showAllApps: false
        showTopLevelItems: false
        showRecentApps: false
        showRecentDocs: false
        showPowerSession: false
        Component.onCompleted: refresh()
    }
    Kicker.RunnerModel {
        id: runner
        appletInterface: root
        favoritesModel: appsRoot.favoritesModel
        mergeResults: true
    }
    Kicker.RecentUsageModel {
        id: recentDocs
        ordering: 0
        shownItems: Kicker.RecentUsageModel.OnlyDocs
    }
    Kicker.SystemModel { id: sessionModel }
    KCoreAddons.KUser { id: user }

    // Start menus
    PlasmaCore.Dialog {
        id: popup
        type: PlasmaCore.Dialog.PopupMenu
        flags: Qt.WindowStaysOnTopHint
        location: PlasmaCore.Types.Floating
        hideOnWindowDeactivate: true
        backgroundHints: PlasmaCore.Dialog.NoBackground
        visualParent: null

        function place() {
            const free = root.safe, edge = root.Plasmoid.location, centered = root.Plasmoid.configuration.centered;
            const full = root.Plasmoid.containment.corona.screenGeometry(root.Plasmoid.containment.screen);
            const w = popupLoader.width, h = popupLoader.height, gap = root.look === "win11" ? 10 : 0;
            // A taskbar that hides itself is not taken off the free area, so its thickness is counted here.
            const left = Math.max(free.x, edge === PlasmaCore.Types.LeftEdge ? root.width : 0);
            const top = Math.max(free.y, edge === PlasmaCore.Types.TopEdge ? root.height : 0);
            const right = Math.min(free.x + free.width, full.width - (edge === PlasmaCore.Types.RightEdge ? root.width : 0));
            const bottom = Math.min(free.y + free.height, full.height - (edge === PlasmaCore.Types.BottomEdge ? root.height : 0));
            if (edge === PlasmaCore.Types.LeftEdge || edge === PlasmaCore.Types.RightEdge) {
                x = full.x + (edge === PlasmaCore.Types.LeftEdge ? left + gap : right - w - gap);
                y = full.y + (centered ? Math.round((top + bottom - h) / 2) : top + gap);
            } else {
                x = full.x + (centered ? Math.round((full.width - w) / 2) : left + gap);
                y = full.y + (edge === PlasmaCore.Types.TopEdge ? top + gap : bottom - h - gap);
            }
        }
        mainItem: Loader {
            id: popupLoader
            readonly property int room: root.Screen.height - 80
            width: root.look === "win11" ? 640 : root.look === "win10" ? 700 : 460
            height: Math.min(room, root.look === "win11" ? 700 : root.look === "win10" ? 620 : 560)
            active: !root.fullScreen
            source: root.look === "winxp" ? "StartXP.qml" : root.look === "win10" ? "Start10.qml" : "Start11.qml"
            onLoaded: item.ctl = root
            Keys.onEscapePressed: root.query ? root.query = "" : root.close()
        }
    }

    // Full-screen drawers
    Loader {
        id: cover
        active: root.fullScreen
        sourceComponent: Kicker.DashboardWindow {
            id: window
            visualParent: root
            backgroundColor: root.look === "ubuntu" ? "#f0262626" : root.look === "macos" ? "#8c14141e"
                : root.look === "ipad" ? "#80202433" : "#59000000"
            onKeyEscapePressed: root.query ? root.query = "" : root.close()
            mainItem: FullScreen { ctl: root; anchors.fill: parent }
        }
    }
}
