"""Step 3: read Windows' registered desktop-application records.

No changes are made to the Registry. A missing match is not proof that an
application is absent, especially for Store apps, portable apps and MSIX.
"""
import sys

if sys.platform == "win32":
    import winreg
else:
    winreg = None


# Aliases are conservative: only whole names or recognized suffixes match.
# Some application names and installation versions vary by vendor.
APP_ALIASES = {
    "Google Chrome": ["Google Chrome"],
    "Webex": ["Webex", "Cisco Webex", "Cisco Webex Meetings"],
    "Zoom": ["Zoom", "Zoom Workplace", "Zoom Meetings"],
    "AnyDesk": ["AnyDesk"],
    "VLC": ["VLC media player", "VLC"],
    "Python": ["Python 3", "Python 2", "Python"],
    "Java": ["Java 8 Update", "Java(TM)", "Java SE Development Kit", "Java"],
    "PyCharm": ["PyCharm", "JetBrains PyCharm"],
    "Eclipse Java": ["Eclipse IDE", "Eclipse Java"],
    "Adobe Acrobat": ["Adobe Acrobat", "Adobe Acrobat Reader", "Adobe Reader"],
    "Blender": ["Blender"],
    "FreeCAD": ["FreeCAD"],
    "LockDown Browser": ["Respondus LockDown Browser", "LockDown Browser"],
}


class InstalledAppChecker:
    def __init__(self):
        self.installed_apps = []
        self.scan_successful = False

    def scan_installed_apps(self):
        """Read 64-bit, 32-bit and current-user uninstall registrations."""
        self.installed_apps = []
        self.scan_successful = False
        if winreg is None:
            return self.installed_apps

        root = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
        locations = [
            (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_64KEY),
            (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_32KEY),
            (winreg.HKEY_CURRENT_USER, 0),
        ]
        unique = set()
        for hive, view in locations:
            try:
                with winreg.OpenKey(hive, root, 0, winreg.KEY_READ | view) as key:
                    self.scan_successful = True
                    index = 0
                    while True:
                        try:
                            subkey_name = winreg.EnumKey(key, index)
                            index += 1
                        except OSError:
                            break
                        try:
                            with winreg.OpenKey(key, subkey_name) as subkey:
                                name = winreg.QueryValueEx(subkey, "DisplayName")[0]
                                if not isinstance(name, str) or not name.strip():
                                    continue
                                try:
                                    version = winreg.QueryValueEx(subkey, "DisplayVersion")[0]
                                except OSError:
                                    version = "Unknown"
                                identity = (name.casefold(), str(version))
                                if identity not in unique:
                                    self.installed_apps.append({
                                        "name": name, "version": str(version)
                                    })
                                    unique.add(identity)
                        except OSError:
                            continue
            except OSError:
                continue
        return self.installed_apps

    def check_app(self, app_name):
        """Return registered entries matching a supported GUI application."""
        aliases = APP_ALIASES.get(app_name, [app_name])
        matches = []
        for record in self.installed_apps:
            installed = record["name"].casefold()
            for alias in aliases:
                expected = alias.casefold()
                if (installed == expected
                        or installed.startswith(expected + " ")
                        or installed.startswith(expected + " (")
                        or installed.startswith(expected + "-")
                        or installed.startswith(expected + "™")):
                    matches.append(record)
                    break
        return matches


if __name__ == "__main__":
    from scan_test import APP_FOLDERS
    checker = InstalledAppChecker()
    apps = checker.scan_installed_apps()
    if not checker.scan_successful:
        print("Could not read Windows installed-app Registry records.")
    else:
        print(f"Read {len(apps)} registered applications.\n")
    for app in APP_FOLDERS:
        matches = checker.check_app(app)
        if matches:
            print(f"{app}: REGISTERED ({matches[0]['name']})")
        else:
            print(f"{app}: No matching Registry entry (not necessarily absent)")
