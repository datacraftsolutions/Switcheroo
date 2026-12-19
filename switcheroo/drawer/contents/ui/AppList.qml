import QtQuick
import org.kde.kirigami as Kirigami

// A vertical list of apps or search results, with letter headings when `letters` is set.
ListView {
    id: list
    property var ctl
    property color ink: "black"
    property int iconSize: 24
    property int rowHeight: 40
    property bool letters: false
    property bool note: false
    property real corner: 6
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    keyNavigationEnabled: true
    Keys.onReturnPressed: ctl.launch(model, currentIndex)
    Keys.onEnterPressed: ctl.launch(model, currentIndex)
    delegate: Column {
        id: cell
        required property int index
        required property var model
        readonly property string letter: {
            const c = (model.display || "").charAt(0).toUpperCase();
            return c >= "A" && c <= "Z" ? c : "#";
        }
        readonly property string before: {
            if (!list.letters || index === 0) return "";
            const c = String(list.model.data(list.model.index(index - 1, 0), Qt.DisplayRole) || "").charAt(0).toUpperCase();
            return c >= "A" && c <= "Z" ? c : "#";
        }
        width: list.width
        Text {
            visible: list.letters && (cell.index === 0 || cell.letter !== cell.before)
            text: cell.letter
            leftPadding: 14; topPadding: 8; bottomPadding: 4
            color: list.ink
            font.family: Kirigami.Theme.defaultFont.family
            font.pointSize: Kirigami.Theme.defaultFont.pointSize
            font.weight: Font.DemiBold
        }
        AppTile {
            width: list.width; height: list.rowHeight
            index: cell.index; model: cell.model
            ctl: list.ctl; source: list.model
            row: true; note: list.note
            iconSize: list.iconSize; ink: list.ink; corner: list.corner
            current: list.activeFocus && list.currentIndex === cell.index
        }
    }
}
