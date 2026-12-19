import QtQuick
import org.kde.plasma.extras as PlasmaExtras

IconButton {
    id: power
    property var ctl
    icon: "system-shutdown-symbolic"
    label: "Power"
    onClicked: { menu.visualParent = power; menu.open(0, 0); }
    PlasmaExtras.Menu {
        id: menu
        placement: PlasmaExtras.Menu.TopPosedRightAlignedPopup
        PlasmaExtras.MenuItem { text: "Lock"; icon: "system-lock-screen"; onClicked: power.ctl.runSession("lock-screen") }
        PlasmaExtras.MenuItem { text: "Sign out"; icon: "system-log-out"; onClicked: power.ctl.runSession("logout") }
        PlasmaExtras.MenuItem { text: "Sleep"; icon: "system-suspend"; onClicked: power.ctl.runSession("suspend") }
        PlasmaExtras.MenuItem { text: "Restart"; icon: "system-reboot"; onClicked: power.ctl.runSession("reboot") }
        PlasmaExtras.MenuItem { text: "Shut down"; icon: "system-shutdown"; onClicked: power.ctl.runSession("shutdown") }
    }
}
