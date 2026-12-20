"""Switcheroo: make a KDE Plasma desktop look like another operating system."""
__version__ = "1.5.0"


def desktop_entry(command, icon):
    """The app menu entry, for the package and for running from this folder."""
    return ("[Desktop Entry]\nType=Application\nName=Switcheroo\n"
            "Comment=Make your desktop look like another system\n"
            f"Exec={command} open %f\nMimeType=application/x-switcheroo-look;\nIcon={icon}\n"
            "Categories=Qt;KDE;Settings;DesktopSettings;\nKeywords=theme;look;dark;color;\n")
