import QtQuick

// Picks the layout for the looks that cover the screen. A click on empty space closes it.
MouseArea {
    id: screen
    property var ctl
    readonly property string look: ctl ? ctl.look : ""
    function opened() { if (loader.item) loader.item.opened(); }
    onClicked: ctl.close()
    Loader {
        id: loader
        readonly property rect safe: screen.ctl ? screen.ctl.safe : Qt.rect(0, 0, 0, 0)
        x: safe.x; y: safe.y
        width: safe.width || screen.width; height: safe.height || screen.height
        source: screen.look === "ipad" ? "AppLibrary.qml" : screen.look === "pixel" ? "Sheet.qml"
            : screen.look === "popos" ? "Library.qml" : "PagedGrid.qml"
        onLoaded: item.ctl = screen.ctl
    }
}
