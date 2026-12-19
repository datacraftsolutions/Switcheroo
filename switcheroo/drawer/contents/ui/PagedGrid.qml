import QtQuick

// Launchpad and the Ubuntu app grid: pages of icons, with dots to move between them.
Item {
    id: view
    property var ctl
    readonly property bool mac: ctl ? ctl.look === "macos" : true
    readonly property int columns: mac ? 7 : 8
    readonly property int rows: mac ? 5 : 4
    readonly property int iconSize: Math.min(mac ? 80 : 72, Math.round(pages.height / rows * 0.5))
    readonly property int perPage: columns * rows
    readonly property var apps: ctl ? ctl.allApps : null
    readonly property color ink: "#ffffff"
    function opened() { pages.positionViewAtBeginning(); pages.currentIndex = 0; search.grab(); }

    SearchBox {
        id: search
        anchors.horizontalCenter: parent.horizontalCenter
        y: 28
        width: view.mac ? 260 : 360
        implicitHeight: view.mac ? 32 : 40
        radius: view.mac ? 7 : height / 2
        ctl: view.ctl; ink: view.ink
        hint: view.mac ? "Search" : "Type to search"
        below: view.ctl && view.ctl.query ? found : pages
    }
    ListView {
        id: pages
        anchors { top: search.bottom; left: parent.left; right: parent.right; bottom: dots.top; topMargin: 28; bottomMargin: 12; leftMargin: parent.width * 0.08; rightMargin: parent.width * 0.08 }
        visible: view.ctl && !view.ctl.query
        orientation: ListView.Horizontal
        snapMode: ListView.SnapOneItem
        highlightRangeMode: ListView.StrictlyEnforceRange
        highlightMoveDuration: 250
        boundsBehavior: Flickable.StopAtBounds
        clip: true
        keyNavigationEnabled: true
        model: view.apps ? Math.ceil(view.apps.count / view.perPage) : 0
        WheelHandler {
            onWheel: event => { if (!pages.moving) (event.angleDelta.y || event.angleDelta.x) < 0 ? pages.incrementCurrentIndex() : pages.decrementCurrentIndex(); }
        }
        delegate: Item {
            id: page
            required property int index
            width: pages.width; height: pages.height
            Grid {
                columns: view.columns
                Repeater {
                    model: Math.min(view.perPage, view.apps.count - page.index * view.perPage)
                    Item {
                        id: cell
                        required property int index
                        readonly property int at: page.index * view.perPage + index
                        readonly property var spot: view.apps.index(at, 0)
                        width: Math.floor(pages.width / view.columns); height: Math.floor(pages.height / view.rows)
                        AppTile {
                            anchors.fill: parent
                            index: cell.at
                            model: ({ display: view.apps.data(cell.spot, Qt.DisplayRole), decoration: view.apps.data(cell.spot, Qt.DecorationRole),
                                      favoriteId: view.apps.data(cell.spot, view.ctl.favoriteIdRole) })
                            ctl: view.ctl; source: view.apps; current: false
                            iconSize: view.iconSize; ink: view.ink; corner: 14
                        }
                    }
                }
            }
        }
    }
    AppGrid {
        id: found
        anchors.fill: pages
        visible: view.ctl && view.ctl.query !== ""
        ctl: view.ctl; ink: view.ink; columns: view.columns
        iconSize: view.iconSize; tileHeight: Math.floor(pages.height / view.rows); corner: 14
        model: visible ? view.ctl.results : null
    }
    Row {
        id: dots
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 14 }
        height: 20
        visible: pages.count > 1 && pages.visible
        Repeater {
            model: pages.count
            MouseArea {
                required property int index
                width: 22; height: 20
                Accessible.name: "Page " + (index + 1)
                onClicked: pages.currentIndex = index
                Rectangle { anchors.centerIn: parent; width: 8; height: 8; radius: 4; color: view.ink; opacity: pages.currentIndex === parent.index ? 1 : 0.4 }
            }
        }
    }
}
