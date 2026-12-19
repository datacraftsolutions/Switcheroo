import QtQuick
import org.kde.kirigami as Kirigami

// One of the drawer's own symbols. Icon sets are not used for these: some hold other systems' logos,
// or colored pictures that turn into a solid block when tinted. The files have names that no icon set
// uses, because KDE looks for a matching name in the icon set first.
Kirigami.Icon {
    property string name
    source: name ? Qt.resolvedUrl("symbols/switcheroo-" + name + ".svg") : ""
    isMask: true
    smooth: true
}
