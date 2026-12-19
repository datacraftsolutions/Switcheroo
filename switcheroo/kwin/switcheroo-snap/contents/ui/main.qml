import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.kwin

// Windows 11 style snap layouts. While a window is dragged near the top of the screen, a bar of
// layouts drops down. Dropping the window on one of the boxes puts it in that part of the screen.
Item {
    id: root

    // Each box is x, y, width and height, as parts of the screen
    readonly property var layouts: [
        [[0, 0, 1/2, 1], [1/2, 0, 1/2, 1]],
        [[0, 0, 2/3, 1], [2/3, 0, 1/3, 1]],
        [[0, 0, 1/3, 1], [1/3, 0, 1/3, 1], [2/3, 0, 1/3, 1]],
        [[0, 0, 1/2, 1], [1/2, 0, 1/2, 1/2], [1/2, 1/2, 1/2, 1/2]],
        [[0, 0, 1/2, 1/2], [1/2, 0, 1/2, 1/2], [0, 1/2, 1/2, 1/2], [1/2, 1/2, 1/2, 1/2]]
    ]
    property var dragged: null
    property bool showing: false
    property rect area: Qt.rect(0, 0, 0, 0)
    property point at: Qt.point(-1, -1)      // the mouse, measured from the bar's corner
    property var sizes: ({})                 // how big windows were before they were snapped

    readonly property int boxWidth: 108
    readonly property int boxHeight: 68
    readonly property int gap: 14
    readonly property int barWidth: layouts.length * (boxWidth + gap) + gap
    readonly property int barHeight: boxHeight + 2 * gap

    function zoneAt(x, y) {
        const n = Math.floor((x - gap) / (boxWidth + gap));
        const left = x - gap - n * (boxWidth + gap), top = y - gap;
        if (n < 0 || n >= layouts.length || left < 0 || left >= boxWidth || top < 0 || top >= boxHeight) return null;
        const part = layouts[n].findIndex(b => left >= b[0] * boxWidth && left < (b[0] + b[2]) * boxWidth
                                             && top >= b[1] * boxHeight && top < (b[1] + b[3]) * boxHeight);
        return part < 0 ? null : { layout: n, part: part };
    }
    readonly property var zone: showing ? zoneAt(at.x, at.y) : null

    function begin(window) {
        if (!window.move || !window.resizeable || window.fullScreen) return;
        dragged = window;
        step(window);
    }
    function step(window) {
        if (dragged !== window) return;
        const pos = Workspace.cursorPos;
        area = Workspace.clientArea(KWin.MaximizeArea, Workspace.screenAt(pos), Workspace.currentDesktop);
        const left = area.x + Math.round((area.width - barWidth) / 2);
        at = Qt.point(pos.x - left, pos.y - area.y - 10);
        // It opens only at the top, above the boxes, so a window dropped nearby never snaps by accident.
        const near = pos.y < area.y + (showing ? barHeight + 50 : 22)
                  && pos.x > left - 60 && pos.x < left + barWidth + 60;
        showing = near;
    }
    function finish(window) {
        if (dragged !== window) return;
        const target = zone, id = String(window.internalId), old = sizes[id];
        showing = false;
        dragged = null;
        if (target) {
            const b = layouts[target.layout][target.part], g = window.frameGeometry;
            if (!old) sizes[id] = Qt.size(g.width, g.height);
            const x = Math.round(area.x + b[0] * area.width), y = Math.round(area.y + b[1] * area.height);
            window.frameGeometry = Qt.rect(x, y, Math.round(area.x + (b[0] + b[2]) * area.width) - x,
                                           Math.round(area.y + (b[1] + b[3]) * area.height) - y);
        } else if (old) {   // dragged away: back to its own size, still under the mouse
            delete sizes[id];
            const g = window.frameGeometry, pos = Workspace.cursorPos;
            if (pos.y > area.y + 2 && pos.x > area.x + 2 && pos.x < area.x + area.width - 2)
                window.frameGeometry = Qt.rect(Math.round(pos.x - (pos.x - g.x) / g.width * old.width), g.y, old.width, old.height);
        }
    }
    function watch(window) {
        if (window.normalWindow) follower.createObject(root, { window: window });
    }
    // These belong to this item, so they stop with it. Functions connected by hand would stay attached
    // to every open window after the script is turned off, and fail each time one is moved.
    Component {
        id: follower
        Connections {
            id: link
            required property var window
            target: window
            function onInteractiveMoveResizeStarted() { root.begin(link.window); }
            function onInteractiveMoveResizeStepped() { root.step(link.window); }
            function onInteractiveMoveResizeFinished() { root.finish(link.window); }
            function onClosed() {
                delete root.sizes[String(link.window.internalId)];
                if (root.dragged === link.window) { root.dragged = null; root.showing = false; }
                link.destroy();
            }
        }
    }
    Component.onCompleted: {
        popup = maker.createObject(null);
        Workspace.stackingOrder.forEach(watch);
    }
    Component.onDestruction: if (popup) popup.destroy()
    Connections {
        target: Workspace
        function onWindowAdded(window) { root.watch(window); }
    }

    // Created on its own: as part of this item, the window would wait for a parent window that does not exist.
    property var popup: null
    Component {
        id: maker
        Window {
            x: root.area.x + Math.round((root.area.width - width) / 2)
            y: root.area.y + 10
            width: root.barWidth
            height: root.barHeight
            visible: root.showing
            color: "transparent"
            flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.BypassWindowManagerHint

            Rectangle {
                anchors.fill: parent
                radius: 8
                color: Kirigami.Theme.backgroundColor
                border.color: Qt.alpha(Kirigami.Theme.textColor, 0.2)
                Row {
                    x: root.gap; y: root.gap
                    spacing: root.gap
                    Repeater {
                        model: root.layouts
                        Item {
                            id: layout
                            required property int index
                            required property var modelData
                            width: root.boxWidth; height: root.boxHeight
                            Repeater {
                                model: layout.modelData
                                Rectangle {
                                    required property int index
                                    required property var modelData
                                    readonly property bool chosen: root.zone !== null && root.zone.layout === layout.index && root.zone.part === index
                                    x: modelData[0] * layout.width + 2
                                    y: modelData[1] * layout.height + 2
                                    width: modelData[2] * layout.width - 4
                                    height: modelData[3] * layout.height - 4
                                    radius: 4
                                    color: chosen ? Kirigami.Theme.highlightColor : Qt.alpha(Kirigami.Theme.textColor, 0.12)
                                    border.color: Qt.alpha(Kirigami.Theme.textColor, chosen ? 0 : 0.3)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
