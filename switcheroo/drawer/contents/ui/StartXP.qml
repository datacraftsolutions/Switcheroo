import QtQuick
import org.kde.kirigami as Kirigami

// Name across the top, pinned and all programs on the left, places on the right.
Rectangle {
    id: menu
    property var ctl
    property bool showAll: false
    Kirigami.Theme.inherit: false
    Kirigami.Theme.colorSet: Kirigami.Theme.Window
    readonly property bool dark: ctl ? ctl.dark : false
    readonly property color frame: Kirigami.Theme.backgroundColor
    readonly property color frameInk: 0.3 * frame.r + 0.59 * frame.g + 0.11 * frame.b < 0.6 ? "#ffffff" : "#1b1b1b"
    readonly property color paper: dark ? "#25272d" : "#ffffff"
    readonly property color side: dark ? Qt.tint("#25272d", Qt.alpha(frame, 0.55)) : Qt.tint("#ffffff", Qt.alpha(frame, 0.22))
    readonly property color ink: dark ? "#f0f0f0" : "#1b1b1b"
    function opened() { showAll = false; search.grab(); }
    topLeftRadius: 8; topRightRadius: 8
    color: frame
    border.color: Qt.darker(frame, 1.3)

    Rectangle {
        id: head
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 1 }
        height: 62
        topLeftRadius: 7; topRightRadius: 7
        gradient: Gradient {
            GradientStop { position: 0; color: Qt.lighter(menu.frame, 1.25) }
            GradientStop { position: 0.3; color: menu.frame }
            GradientStop { position: 1; color: Qt.lighter(menu.frame, 1.12) }
        }
        Rectangle {
            id: face
            x: 8; anchors.verticalCenter: parent.verticalCenter
            width: 46; height: 46; radius: 4
            color: menu.paper; border.color: "#ffffff"; border.width: 2
            Symbol { visible: !photo.visible; anchors.fill: parent; anchors.margins: 6; name: "user"; color: menu.ink }
            Image { id: photo; visible: status === Image.Ready; anchors.fill: parent; anchors.margins: 3; fillMode: Image.PreserveAspectCrop; source: menu.ctl ? menu.ctl.userFace : "" }
        }
        Text {
            anchors { left: face.right; leftMargin: 12; verticalCenter: parent.verticalCenter }
            text: menu.ctl ? menu.ctl.userName : ""
            color: menu.frameInk
            font.family: Kirigami.Theme.defaultFont.family
            font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.4
            font.weight: Font.Bold
        }
    }
    Rectangle {   // the orange line
        id: stripe
        anchors { left: parent.left; right: parent.right; top: head.bottom }
        height: 2
        color: "#e78f2f"
    }
    Rectangle {
        id: left
        anchors { left: parent.left; top: stripe.bottom; bottom: foot.top; leftMargin: 1 }
        width: menu.showAll || (menu.ctl && menu.ctl.query) ? menu.width - 2 : Math.round(menu.width * 0.54)
        color: menu.paper
        AppList {
            id: list
            anchors { fill: parent; topMargin: 6; leftMargin: 4; rightMargin: 4; bottomMargin: 82 }
            ctl: menu.ctl; ink: menu.ink; corner: 2
            iconSize: menu.showAll ? 22 : 32
            rowHeight: menu.showAll ? 32 : 44
            model: !menu.ctl ? null : menu.ctl.query ? menu.ctl.results : menu.showAll ? menu.ctl.allApps : menu.ctl.favorites
        }
        Rectangle { anchors { left: parent.left; right: parent.right; bottom: more.top; margins: 8; bottomMargin: 2 } height: 1; color: Qt.alpha(menu.ink, 0.2) }
        IconButton {
            id: more
            anchors { horizontalCenter: parent.horizontalCenter; bottom: search.top; bottomMargin: 4 }
            height: 30; corner: 2; wide: true
            symbol: menu.showAll ? "back" : "next"
            label: menu.showAll ? "Back" : "All Programs"
            ink: menu.ink
            onClicked: menu.showAll = !menu.showAll
        }
        SearchBox {
            id: search
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 8 }
            implicitHeight: 28
            radius: 2
            ctl: menu.ctl; ink: menu.ink; below: list
        }
    }
    Rectangle {
        anchors { left: left.right; right: parent.right; top: stripe.bottom; bottom: foot.top; rightMargin: 1 }
        color: menu.side
        visible: width > 20
        Column {
            anchors { fill: parent; margins: 6 }
            component Place: IconButton { width: parent.width; height: 36; corner: 2; wide: true; ink: menu.ink }
            Place { icon: "folder-documents"; label: "My Documents"; onClicked: menu.ctl.openFolder("DocumentsLocation") }
            Place { icon: "folder-pictures"; label: "My Pictures"; onClicked: menu.ctl.openFolder("PicturesLocation") }
            Place { icon: "folder-music"; label: "My Music"; onClicked: menu.ctl.openFolder("MusicLocation") }
            Place { icon: "computer"; label: "My Computer"; onClicked: menu.ctl.openFolder("HomeLocation") }
            Item { width: 1; height: 10 }
            Place { icon: "preferences-system"; label: "Control Panel"; onClicked: menu.ctl.openSettings("") }
            Place { icon: "printer"; label: "Printers"; onClicked: menu.ctl.openSettings("kcm_printer_manager") }
        }
    }
    Item {
        id: foot
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        height: 44
        Row {
            anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
            IconButton { wide: true; symbol: "lock"; label: "Log Off"; ink: menu.frameInk; corner: 2; onClicked: menu.ctl.runSession("logout") }
            IconButton { wide: true; symbol: "power"; label: "Turn Off Computer"; ink: menu.frameInk; corner: 2; onClicked: menu.ctl.runSession("shutdown") }
        }
    }
}
