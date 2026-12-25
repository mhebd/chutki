"""List and open installed desktop applications."""
from gi.repository import Gio, GLib


def installed():
    """Return (desktop id, name) for apps shown in the app menu."""
    apps = [(a.get_id(), a.get_display_name())
            for a in Gio.AppInfo.get_all() if a.get_id() and a.should_show()]
    return sorted(apps, key=lambda a: a[1].casefold())


def launch(app_id):
    if not app_id:
        return False
    try:
        return Gio.DesktopAppInfo.new(app_id).launch([], None)
    except (TypeError, GLib.Error):
        return False
