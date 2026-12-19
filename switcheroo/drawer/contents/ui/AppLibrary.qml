import QtQuick
import org.kde.kirigami as Kirigami

// iPad App Library: a folder per category. Three apps open directly, the fourth spot opens the folder.
Item {
    id: view
    property var ctl
    property var folder: null
    property string folderName: ""
    readonly property color ink: "#ffffff"
    function opened() { folder = null; search.grab(); }

    SearchBox {
        id: search
        anchors.horizontalCenter: parent.horizontalCenter
        y: 28
        width: Math.min(620, parent.width * 0.6); implicitHeight: 42; radius: 12
        ctl: view.ctl; ink: view.ink; hint: "App Library"; below: found.visible ? found : null
    }
    GridView {
        id: folders
        readonly property int columns: Math.max(3, Math.min(5, Math.floor(view.width * 0.84 / 230)))
        anchors { top: search.bottom; bottom: parent.bottom; topMargin: 30; bottomMargin: 20; horizontalCenter: parent.horizontalCenter }
        width: columns * 240
        visible: view.ctl && !view.ctl.query && !view.folder
        cellWidth: 240; cellHeight: 246
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        model: view.ctl ? view.ctl.categories : null
        delegate: Item {
            id: cell
            required property int index
            required property var model
            readonly property var apps: view.ctl.categories.modelForRow(index)
            width: 240; height: 246
            Rectangle {
                id: box
                anchors.horizontalCenter: parent.horizontalCenter
                width: 200; height: 200; radius: 38
                color: Qt.alpha("#ffffff", 0.2)
                Grid {
                    anchors.centerIn: parent
                    columns: 2; spacing: 14
                    Repeater {
                        model: cell.apps ? Math.min(4, cell.apps.count) : 0
                        Item {
                            id: spot
                            required property int index
                            readonly property bool more: index === 3 && cell.apps.count > 4
                            width: 74; height: 74
                            Kirigami.Icon {
                                anchors.fill: parent
                                visible: !spot.more
                                source: cell.apps.data(cell.apps.index(spot.index, 0), Qt.DecorationRole)
                                active: hit.containsMouse
                            }
                            Grid {
                                anchors.centerIn: parent
                                visible: spot.more
                                columns: 2; spacing: 4
                                Repeater {
                                    model: spot.more ? Math.min(4, cell.apps.count - 3) : 0
                                    Kirigami.Icon {
                                        required property int index
                                        width: 33; height: 33
                                        source: cell.apps.data(cell.apps.index(index + 3, 0), Qt.DecorationRole)
                                    }
                                }
                            }
                            MouseArea {
                                id: hit
                                anchors.fill: parent
                                hoverEnabled: true
                                Accessible.name: spot.more ? "Open " + cell.model.display : cell.apps.data(cell.apps.index(spot.index, 0), Qt.DisplayRole)
                                onClicked: if (spot.more) { view.folderName = cell.model.display; view.folder = cell.apps; } else view.ctl.launch(cell.apps, spot.index)
                            }
                        }
                    }
                }
            }
            Text {
                anchors { top: box.bottom; topMargin: 8; horizontalCenter: parent.horizontalCenter }
                width: 200
                horizontalAlignment: Text.AlignHCenter
                elide: Text.ElideRight
                text: cell.model.display || ""
                color: view.ink
                font: Kirigami.Theme.defaultFont
            }
        }
    }
    MouseArea {   // an open folder
        anchors.fill: parent
        visible: view.folder !== null && !view.ctl.query
        onClicked: view.folder = null
        z: -1
        Text {
            anchors { bottom: sheet.top; bottomMargin: 16; horizontalCenter: parent.horizontalCenter }
            text: view.folderName
            color: view.ink
            font.family: Kirigami.Theme.defaultFont.family
            font.pointSize: Kirigami.Theme.defaultFont.pointSize * 2
            font.weight: Font.DemiBold
        }
        Rectangle {
            id: sheet
            anchors.centerIn: parent
            width: Math.min(720, parent.width * 0.7); height: Math.min(520, parent.height * 0.6)
            radius: 44
            color: Qt.alpha("#ffffff", 0.2)
            AppGrid {
                anchors { fill: parent; margins: 28 }
                ctl: view.ctl; ink: view.ink; columns: 5; iconSize: 64; tileHeight: 118; corner: 16
                model: view.folder
            }
        }
    }
    AppGrid {
        id: found
        anchors { top: search.bottom; bottom: parent.bottom; horizontalCenter: parent.horizontalCenter; topMargin: 30 }
        width: Math.min(parent.width * 0.8, 1000)
        visible: view.ctl && view.ctl.query !== ""
        ctl: view.ctl; ink: view.ink; columns: 6; iconSize: 72; tileHeight: 130; corner: 16
        model: visible ? view.ctl.results : null
    }
}
