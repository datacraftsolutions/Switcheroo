import QtQuick
import org.kde.kirigami as Kirigami

// Search field. Enter opens the first result, Down moves into `below`.
Rectangle {
    id: box
    property var ctl
    property color ink: "black"
    property string hint: "Search"
    property Item below: null
    property bool centered: false
    function grab() { input.forceActiveFocus(); }

    implicitHeight: 36
    radius: height / 2
    color: Qt.alpha(ink, 0.08)
    border.color: Qt.alpha(ink, input.activeFocus ? 0.35 : 0.15)

    Kirigami.Icon {
        id: glass
        width: 16; height: 16
        anchors.verticalCenter: parent.verticalCenter
        x: 14
        source: "search-symbolic"
        fallback: "search"
        color: box.ink
        isMask: true
    }
    TextInput {
        id: input
        anchors { left: glass.right; right: parent.right; leftMargin: 10; rightMargin: 14; verticalCenter: parent.verticalCenter }
        clip: true
        focus: true
        color: box.ink
        selectionColor: Kirigami.Theme.highlightColor
        font: Kirigami.Theme.defaultFont
        text: box.ctl ? box.ctl.query : ""
        onTextEdited: box.ctl.query = text
        Accessible.name: box.hint
        Keys.onReturnPressed: if (box.ctl.query) box.ctl.launch(box.ctl.results, 0)
        Keys.onEnterPressed: if (box.ctl.query) box.ctl.launch(box.ctl.results, 0)
        Keys.onDownPressed: if (box.below) box.below.forceActiveFocus()
        Keys.onEscapePressed: event => { if (box.ctl.query) box.ctl.query = ""; else box.ctl.close(); }
        Text {
            visible: !input.text
            text: box.hint
            color: Qt.alpha(box.ink, 0.65)
            font: input.font
        }
    }
}
