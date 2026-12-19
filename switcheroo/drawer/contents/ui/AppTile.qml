import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.extras as PlasmaExtras

// One app: icon over name, or icon beside name when `row` is set.
MouseArea {
    id: tile
    required property int index
    required property var model
    property var ctl
    property var source              // the model to launch from
    property int iconSize: 32
    property color ink: "black"
    property color glow: Qt.alpha(ink, 0.1)
    property real corner: 6
    property bool row: false
    property bool note: false        // show the description too
    property bool current: GridView.isCurrentItem || ListView.isCurrentItem
    property int lines: 1
    readonly property string favoriteId: model.favoriteId || ""

    hoverEnabled: true
    acceptedButtons: Qt.LeftButton | Qt.RightButton
    Accessible.name: model.display || ""
    Accessible.role: Accessible.Button
    onClicked: mouse => {
        if (mouse.button === Qt.LeftButton) ctl.launch(source, index);
        else if (favoriteId) { menu.visualParent = tile; menu.open(mouse.x, mouse.y); }
    }

    PlasmaExtras.Menu {
        id: menu
        readonly property bool pinned: tile.ctl && tile.ctl.favorites ? tile.ctl.favorites.isFavorite(tile.favoriteId) : false
        PlasmaExtras.MenuItem {
            text: menu.pinned ? "Unpin" : "Pin"
            icon: menu.pinned ? "window-unpin" : "window-pin"
            onClicked: menu.pinned ? tile.ctl.favorites.removeFavorite(tile.favoriteId) : tile.ctl.favorites.addFavorite(tile.favoriteId)
        }
    }
    Rectangle {
        anchors.fill: parent
        anchors.margins: 2
        radius: tile.corner
        color: tile.containsMouse || (tile.current && tile.activeFocus) ? tile.glow : "transparent"
    }
    Kirigami.Icon {
        id: icon
        width: tile.iconSize; height: width
        source: tile.model.decoration
        Kirigami.Theme.inherit: false
        Kirigami.Theme.textColor: tile.ink
        x: tile.row ? 12 : (tile.width - width) / 2
        y: tile.row ? (tile.height - height) / 2 : Math.max(6, (tile.height - height - labels.height - 8) / 2)
    }
    Column {   // keeps the texts together, so neither has to work out its place from its own height
        id: labels
        anchors.left: tile.row ? icon.right : parent.left
        anchors.right: parent.right
        anchors.leftMargin: tile.row ? 12 : 4
        anchors.rightMargin: 4
        y: tile.row ? (tile.height - height) / 2 : icon.y + icon.height + 8
        Text {
            width: parent.width
            text: tile.model.display || ""
            color: tile.ink
            font: Kirigami.Theme.defaultFont
            elide: Text.ElideRight
            maximumLineCount: tile.row ? 1 : tile.lines
            wrapMode: tile.lines > 1 ? Text.Wrap : Text.NoWrap
            horizontalAlignment: tile.row ? Text.AlignLeft : Text.AlignHCenter
            textFormat: Text.PlainText
        }
        Text {
            visible: tile.row && tile.note && text !== ""
            width: parent.width
            text: tile.model.description || ""
            color: Qt.alpha(tile.ink, 0.7)
            font: Kirigami.Theme.smallFont
            elide: Text.ElideRight
            textFormat: Text.PlainText
        }
    }
}
