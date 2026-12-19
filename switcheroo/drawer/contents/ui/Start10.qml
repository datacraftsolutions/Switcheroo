import QtQuick
import org.kde.kirigami as Kirigami

// A narrow rail, the A to Z list, and pinned apps as tiles.
Rectangle {
    id: menu
    property var ctl
    Kirigami.Theme.inherit: false
    Kirigami.Theme.colorSet: Kirigami.Theme.Window
    readonly property color ink: Kirigami.Theme.textColor
    function opened() { search.grab(); }
    color: Kirigami.Theme.backgroundColor

    Column {
        id: rail
        anchors { left: parent.left; bottom: parent.bottom; bottomMargin: 4 }
        width: 48
        component RailButton: IconButton { width: 48; height: 46; corner: 0; ink: menu.ink }
        RailButton { icon: "user-identity-symbolic"; label: menu.ctl ? menu.ctl.userName : ""; onClicked: menu.ctl.openSettings("kcm_users") }
        RailButton { icon: "folder-documents-symbolic"; label: "Documents"; onClicked: menu.ctl.openFolder("DocumentsLocation") }
        RailButton { icon: "folder-pictures-symbolic"; label: "Pictures"; onClicked: menu.ctl.openFolder("PicturesLocation") }
        RailButton { icon: "configure-symbolic"; label: "Settings"; onClicked: menu.ctl.openSettings("") }
        PowerButton { width: 48; height: 46; corner: 0; ctl: menu.ctl; ink: menu.ink }
    }
    AppList {
        id: all
        anchors { left: rail.right; top: parent.top; bottom: search.top; topMargin: 8; bottomMargin: 8 }
        width: 260
        ctl: menu.ctl; ink: menu.ink; corner: 0; iconSize: 28
        letters: menu.ctl && !menu.ctl.query
        model: !menu.ctl ? null : menu.ctl.query ? menu.ctl.results : menu.ctl.allApps
    }
    SearchBox {
        id: search
        anchors { left: rail.right; bottom: parent.bottom; bottomMargin: 8 }
        width: 252
        radius: 0
        ctl: menu.ctl; ink: menu.ink; hint: "Type to search"; below: all
    }
    GridView {
        id: tiles
        anchors { left: all.right; right: parent.right; top: parent.top; bottom: parent.bottom; leftMargin: 14; rightMargin: 10; topMargin: 14; bottomMargin: 10 }
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        cellWidth: Math.floor(width / 3); cellHeight: cellWidth
        model: menu.ctl ? menu.ctl.favorites : null
        delegate: Item {
            id: cell
            required property int index
            required property var model
            width: tiles.cellWidth; height: tiles.cellHeight
            Rectangle {
                anchors.fill: parent
                anchors.margins: 2
                color: Kirigami.Theme.highlightColor
                AppTile {
                    anchors.fill: parent
                    index: cell.index; model: cell.model
                    ctl: menu.ctl; source: tiles.model
                    iconSize: 40; corner: 0
                    ink: Kirigami.Theme.highlightedTextColor
                    glow: Qt.alpha(ink, 0.2)
                }
            }
        }
    }
}
