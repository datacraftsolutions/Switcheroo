import QtQuick
import org.kde.kirigami as Kirigami

// The button that opens the drawer, drawn for each look.
Item {
    id: icon
    property string look
    property color ink: Kirigami.Theme.textColor
    readonly property bool wide: look === "winxp" && width > height * 1.5
    readonly property real side: Math.min(width, height)

    Grid {   // Windows: four tiles
        id: tiles
        visible: ["win11", "win10"].indexOf(icon.look) >= 0
        anchors.centerIn: parent
        readonly property int size: Math.max(5, Math.round(icon.side * (icon.look === "win11" ? 0.27 : 0.24)))
        columns: 2
        spacing: Math.max(1, Math.round(icon.side * 0.04))
        Repeater {
            model: 4
            Rectangle {
                width: tiles.size; height: width
                radius: icon.look === "win11" ? width * 0.12 : 0
                color: icon.look === "win11" ? Kirigami.Theme.highlightColor : icon.ink
            }
        }
    }
    Rectangle {   // Windows XP: the green button
        visible: icon.look === "winxp"
        width: icon.wide ? parent.width : icon.side; height: icon.wide ? parent.height : icon.side
        anchors.centerIn: parent
        topRightRadius: height * 0.35; bottomRightRadius: height * 0.35
        gradient: Gradient {
            GradientStop { position: 0; color: "#6cbf63" }
            GradientStop { position: 0.15; color: "#3c9a35" }
            GradientStop { position: 0.8; color: "#37912f" }
            GradientStop { position: 1; color: "#256d20" }
        }
        Row {
            anchors.centerIn: parent
            spacing: icon.side * 0.18
            Grid {
                id: flag
                anchors.verticalCenter: parent.verticalCenter
                readonly property int size: Math.max(4, Math.round(icon.side * 0.21))
                columns: 2
                spacing: 1
                Repeater {
                    model: ["#f0623a", "#9bd14b", "#5aa6ee", "#f8cf3c"]
                    Rectangle { required property string modelData; width: flag.size; height: width; radius: 1; color: modelData }
                }
            }
            Text {
                visible: icon.wide
                anchors.verticalCenter: parent.verticalCenter
                text: "start"
                color: "#ffffff"
                style: Text.Raised
                styleColor: "#60000000"
                font.family: Kirigami.Theme.defaultFont.family
                font.pixelSize: icon.side * 0.52
                font.italic: true
                font.weight: Font.Bold
            }
        }
    }
    Grid {   // iPad: the App Library, three apps and a folder
        id: library
        visible: icon.look === "ipad"
        anchors.centerIn: parent
        readonly property int size: Math.max(5, Math.round(icon.side * 0.24))
        columns: 2
        spacing: Math.max(2, Math.round(icon.side * 0.08))
        Repeater {
            model: 4
            Item {
                id: spot
                required property int index
                width: library.size; height: width
                Rectangle { visible: spot.index < 3; anchors.fill: parent; radius: width * 0.28; color: icon.ink }
                Grid {
                    visible: spot.index === 3
                    anchors.fill: parent
                    columns: 2
                    spacing: Math.max(1, library.size * 0.16)
                    Repeater {
                        model: 4
                        Rectangle { width: (library.size - parent.spacing) / 2; height: width; radius: width * 0.28; color: icon.ink }
                    }
                }
            }
        }
    }
    Grid {   // the rest: all apps, as squares or dots
        id: dots
        visible: ["macos", "pixel", "ubuntu", "popos"].indexOf(icon.look) >= 0
        anchors.centerIn: parent
        columns: 3
        readonly property real size: Math.max(3, icon.side * 0.14)
        spacing: size * 0.8
        Repeater {
            model: 9
            Rectangle {
                width: dots.size; height: width
                radius: icon.look === "macos" || icon.look === "popos" ? width * 0.3 : width / 2
                color: icon.ink
            }
        }
    }
}
