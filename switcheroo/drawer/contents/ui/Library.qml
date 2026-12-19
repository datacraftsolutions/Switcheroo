import QtQuick
import org.kde.kirigami as Kirigami

// Pop!_OS: a floating library, with the categories as tabs along the bottom.
Item {
    id: view
    property var ctl
    property int tab: -1     // -1 shows everything
    Kirigami.Theme.inherit: false
    Kirigami.Theme.colorSet: Kirigami.Theme.Window
    readonly property color ink: Kirigami.Theme.textColor
    function opened() { tab = -1; search.grab(); }

    Rectangle {
        anchors.centerIn: parent
        width: Math.min(parent.width * 0.84, 1080); height: Math.min(parent.height * 0.76, 680)
        radius: 16
        color: Kirigami.Theme.backgroundColor
        border.color: Qt.alpha(view.ink, 0.2)
        MouseArea { anchors.fill: parent }

        SearchBox {
            id: search
            anchors { top: parent.top; horizontalCenter: parent.horizontalCenter; topMargin: 24 }
            width: 320
            ctl: view.ctl; ink: view.ink; hint: "Type to search apps"; below: grid
        }
        AppGrid {
            id: grid
            anchors { top: search.bottom; left: parent.left; right: parent.right; bottom: line.top; margins: 24; bottomMargin: 8 }
            ctl: view.ctl; ink: view.ink; columns: 7; iconSize: 64; tileHeight: 124; corner: 10
            model: !view.ctl ? null : view.ctl.query ? view.ctl.results
                : view.tab < 0 ? view.ctl.allApps : view.ctl.categories.modelForRow(view.tab)
        }
        Rectangle { id: line; anchors { left: parent.left; right: parent.right; bottom: tabs.top; leftMargin: 24; rightMargin: 24; bottomMargin: 8 } height: 1; color: Qt.alpha(view.ink, 0.15) }
        ListView {
            id: tabs
            anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter; bottomMargin: 10 }
            width: Math.min(contentWidth, parent.width - 48); height: 72
            orientation: ListView.Horizontal
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            model: view.ctl ? view.ctl.categories.count + 1 : 0
            delegate: MouseArea {
                id: tabButton
                required property int index
                readonly property var spot: view.ctl.categories.index(index - 1, 0)
                readonly property string name: index === 0 ? "All apps" : view.ctl.categories.data(spot, Qt.DisplayRole) || ""
                width: 112; height: 72
                hoverEnabled: true
                Accessible.name: name
                onClicked: { view.ctl.query = ""; view.tab = index - 1; }
                Rectangle {
                    anchors { fill: parent; margins: 3 }
                    radius: 10
                    color: view.tab === tabButton.index - 1 ? Qt.alpha(Kirigami.Theme.highlightColor, 0.35) : Qt.alpha(view.ink, tabButton.containsMouse ? 0.1 : 0)
                }
                Kirigami.Icon {
                    visible: tabButton.index > 0
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 12; width: 26; height: 26
                    source: tabButton.index > 0 ? view.ctl.categories.data(tabButton.spot, Qt.DecorationRole) : ""
                    fallback: "applications-other"
                }
                Symbol {
                    visible: tabButton.index === 0
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 12; width: 26; height: 26
                    name: "all"; color: view.ink
                }
                Text {
                    anchors { bottom: parent.bottom; bottomMargin: 10; left: parent.left; right: parent.right; leftMargin: 6; rightMargin: 6 }
                    horizontalAlignment: Text.AlignHCenter
                    elide: Text.ElideRight
                    text: tabButton.name
                    color: view.ink
                    font: Kirigami.Theme.smallFont
                }
            }
        }
    }
}
