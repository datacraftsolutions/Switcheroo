import QtQuick

// A grid of apps.
GridView {
    id: grid
    property var ctl
    property color ink: "black"
    property int columns: 6
    property int iconSize: 32
    property int tileHeight: 84
    property real corner: 6
    property int lines: 1
    cellWidth: Math.floor(width / columns)
    cellHeight: tileHeight
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    keyNavigationEnabled: true
    Keys.onReturnPressed: ctl.launch(model, currentIndex)
    Keys.onEnterPressed: ctl.launch(model, currentIndex)
    delegate: AppTile {
        width: grid.cellWidth; height: grid.cellHeight
        ctl: grid.ctl; source: grid.model
        iconSize: grid.iconSize; ink: grid.ink; corner: grid.corner; lines: grid.lines
        glow: Qt.alpha(grid.ink, grid.activeFocus && GridView.isCurrentItem ? 0.18 : 0.1)
    }
}
