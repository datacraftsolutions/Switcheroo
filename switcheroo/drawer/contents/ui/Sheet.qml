import QtQuick
import org.kde.kirigami as Kirigami

// Pixel: a sheet that slides up from the bottom, with a search pill and one long grid.
Item {
    id: view
    property var ctl
    Kirigami.Theme.inherit: false
    Kirigami.Theme.colorSet: Kirigami.Theme.Window
    readonly property color ink: Kirigami.Theme.textColor
    function opened() { rise.restart(); grid.positionViewAtBeginning(); search.grab(); }

    Rectangle {
        id: sheet
        width: Math.min(parent.width * 0.86, 1180)
        height: parent.height - 40
        anchors.horizontalCenter: parent.horizontalCenter
        y: 40
        topLeftRadius: 28; topRightRadius: 28
        color: Kirigami.Theme.backgroundColor
        NumberAnimation { id: rise; target: sheet; property: "y"; from: view.height * 0.35; to: 40; duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic }
        MouseArea { anchors.fill: parent }   // clicks on the sheet do not close it

        Rectangle { id: handle; anchors.horizontalCenter: parent.horizontalCenter; y: 12; width: 36; height: 4; radius: 2; color: Qt.alpha(view.ink, 0.4) }
        SearchBox {
            id: search
            anchors { top: handle.bottom; left: parent.left; right: parent.right; topMargin: 18; leftMargin: 40; rightMargin: 40 }
            implicitHeight: 52
            ctl: view.ctl; ink: view.ink; hint: "Search your tablet"; below: grid
        }
        AppGrid {   // pinned apps, where Pixel shows its suggestions
            id: top
            anchors { top: search.bottom; left: grid.left; right: grid.right; topMargin: 16 }
            visible: view.ctl && !view.ctl.query && count > 0
            height: visible ? tileHeight : 0
            interactive: false
            ctl: view.ctl; ink: view.ink; columns: grid.columns; iconSize: 56; tileHeight: 112; corner: 24
            model: view.ctl ? view.ctl.favorites : null
        }
        Rectangle { id: line; anchors { top: top.bottom; left: grid.left; right: grid.right; topMargin: 4 } height: 1; color: Qt.alpha(view.ink, 0.15); visible: top.visible }
        AppGrid {
            id: grid
            anchors { top: line.bottom; left: parent.left; right: parent.right; bottom: parent.bottom; topMargin: 8; leftMargin: 32; rightMargin: 32 }
            ctl: view.ctl; ink: view.ink; columns: Math.max(5, Math.floor(width / 140)); iconSize: 56; tileHeight: 112; corner: 24
            model: !view.ctl ? null : view.ctl.query ? view.ctl.results : view.ctl.allApps
        }
    }
}
