import QtQuick
import org.kde.kirigami as Kirigami

// Search on top, pinned apps, recent files, then the account and power row.
Rectangle {
    id: menu
    property var ctl
    property bool showAll: false
    Kirigami.Theme.inherit: false
    Kirigami.Theme.colorSet: Kirigami.Theme.Window
    readonly property color ink: Kirigami.Theme.textColor
    function opened() { showAll = false; search.grab(); }

    color: Kirigami.Theme.backgroundColor
    radius: 10
    border.color: Qt.alpha(ink, 0.18)

    SearchBox {
        id: search
        ctl: menu.ctl; ink: menu.ink
        hint: "Search for apps, settings and documents"
        below: results.visible ? results : all.visible ? all : pinned
        anchors { top: parent.top; left: parent.left; right: parent.right; margins: 28 }
    }
    Item {
        id: body
        anchors { top: search.bottom; left: parent.left; right: parent.right; bottom: footer.top; topMargin: 18; leftMargin: 28; rightMargin: 28; bottomMargin: 8 }
        visible: menu.ctl && !menu.ctl.query

        Text {
            id: title
            x: 20; height: 32
            verticalAlignment: Text.AlignVCenter
            text: menu.showAll ? "All apps" : "Pinned"
            color: menu.ink
            font.family: Kirigami.Theme.defaultFont.family
            font.pointSize: Kirigami.Theme.defaultFont.pointSize
            font.weight: Font.DemiBold
        }
        IconButton {
            anchors.right: parent.right
            height: 30
            wide: true
            label: menu.showAll ? "Back" : "All apps"
            ink: menu.ink
            fill: Qt.alpha(menu.ink, 0.06)
            onClicked: menu.showAll = !menu.showAll
        }
        AppGrid {
            id: pinned
            visible: !menu.showAll
            anchors { top: title.bottom; left: parent.left; right: parent.right; topMargin: 8 }
            height: tileHeight * 3
            ctl: menu.ctl; ink: menu.ink
            model: menu.ctl ? menu.ctl.favorites : null
        }
        Text {
            id: recentTitle
            visible: !menu.showAll
            anchors { top: pinned.bottom; topMargin: 8 }
            x: 20; height: 32
            verticalAlignment: Text.AlignVCenter
            text: "Recommended"
            color: menu.ink
            font: title.font
        }
        Text {
            visible: !menu.showAll && recent.count === 0
            anchors { top: recentTitle.bottom; topMargin: 4 }
            x: 20
            text: "Files you open will show up here."
            color: Qt.alpha(menu.ink, 0.7)
            font: Kirigami.Theme.defaultFont
        }
        GridView {
            id: recent
            visible: !menu.showAll
            anchors { top: recentTitle.bottom; left: parent.left; right: parent.right; bottom: parent.bottom; topMargin: 4 }
            clip: true
            interactive: false
            cellWidth: width / 2; cellHeight: 52
            model: menu.ctl ? menu.ctl.documents : null
            delegate: AppTile {
                width: GridView.view.cellWidth; height: 52
                ctl: menu.ctl; source: GridView.view.model
                row: true; note: true; iconSize: 28; ink: menu.ink
            }
        }
        AppList {
            id: all
            visible: menu.showAll
            anchors { top: title.bottom; left: parent.left; right: parent.right; bottom: parent.bottom; topMargin: 8 }
            ctl: menu.ctl; ink: menu.ink; letters: true
            model: menu.showAll && menu.ctl ? menu.ctl.allApps : null
        }
    }
    AppList {
        id: results
        visible: menu.ctl && menu.ctl.query !== ""
        anchors.fill: body
        ctl: menu.ctl; ink: menu.ink; note: true; rowHeight: 48; iconSize: 30
        model: visible ? menu.ctl.results : null
    }
    Rectangle {
        id: footer
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 1 }
        height: 62
        bottomLeftRadius: 9; bottomRightRadius: 9
        color: Qt.alpha(menu.ink, 0.05)
        IconButton {
            x: 40; anchors.verticalCenter: parent.verticalCenter
            wide: true; icon: "user-identity"
            label: menu.ctl ? menu.ctl.userName : ""
            ink: menu.ink
            onClicked: menu.ctl.openSettings("kcm_users")
        }
        PowerButton {
            anchors { right: parent.right; rightMargin: 40; verticalCenter: parent.verticalCenter }
            ctl: menu.ctl; ink: menu.ink
        }
    }
}
