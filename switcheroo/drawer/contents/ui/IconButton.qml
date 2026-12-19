import QtQuick
import org.kde.kirigami as Kirigami

MouseArea {
    id: button
    property string icon
    property string label            // always set: read out, and shown when `wide`
    property bool wide: false
    property color ink: "black"
    property real corner: 6
    property color fill: "transparent"
    implicitWidth: wide ? text.implicitWidth + (icon ? 48 : 24) : 40
    implicitHeight: 36
    hoverEnabled: true
    activeFocusOnTab: true
    Accessible.name: label
    Accessible.role: Accessible.Button
    Keys.onReturnPressed: clicked(null)
    Rectangle {
        anchors.fill: parent
        radius: button.corner
        color: button.fill
        border.width: button.activeFocus ? 2 : 0
        border.color: button.ink
        Rectangle { anchors.fill: parent; radius: parent.radius; color: Qt.alpha(button.ink, button.containsMouse ? 0.12 : 0) }
    }
    Kirigami.Icon {
        width: 18; height: 18
        visible: button.icon !== ""
        anchors.verticalCenter: parent.verticalCenter
        x: button.wide ? 12 : (parent.width - width) / 2
        source: button.icon
        color: button.ink
        isMask: button.icon.indexOf("-symbolic") > 0
    }
    Text {
        id: text
        visible: button.wide
        anchors.verticalCenter: parent.verticalCenter
        x: button.icon ? 38 : 12
        text: button.label
        color: button.ink
        font: Kirigami.Theme.defaultFont
    }
}
