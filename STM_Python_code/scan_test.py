"""Step 1 and 2: find STM's approved application installers.

Run this file by itself to list the folder contents.  Import InstallerScanner
from the GUI or installation engine to use it as part of STM.
"""
from pathlib import Path
import sys


def get_project_folder():
    """Find Setup_Manager whether running as .py or a packaged .exe."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


# GUI label: actual folder name in Applications_installer_folder.
# Folder spelling is based on the screenshots in the project presentation.
APP_FOLDERS = {
    "Google Chrome": "google_chrome",
    "Webex": "webex",
    "Zoom": "Zoom",
    "AnyDesk": "anydesk",
    "VLC": "VLC",
    "Python": "Python",
    "Java": "Java",
    "PyCharm": "Pycharm",
    "Eclipse Java": "eclipse_java",
    "Adobe Acrobat": "adobe_acrobat",
    "Blender": "blender",
    "FreeCAD": "FreeCad",
    "LockDown Browser": "lockdown_browser",
}

SUPPORTED_FORMATS = {".msi", ".exe", ".msix"}
# Eclipse IDE is supplied as an official ZIP distribution, not the Oomph EXE.
ECLIPSE_FORMATS = SUPPORTED_FORMATS | {".zip"}


class InstallerScanner:
    def __init__(self, project_folder=None):
        if project_folder is None:
            project_folder = get_project_folder()
        self.project_folder = Path(project_folder).resolve()
        self.installer_folder = self.project_folder / "Applications_installer_folder"

    def scan(self):
        """Return a dictionary of EVERY application and its installer candidates."""
        results = {}
        for app_name, folder_name in APP_FOLDERS.items():
            directory = self.installer_folder / folder_name
            # Path.resolve prevents a symlink from redirecting the scan outside
            # the approved installer folder.
            if not directory.is_dir() or not directory.resolve().is_relative_to(
                    self.installer_folder.resolve()):
                results[app_name] = []
                continue
            candidates = []
            for file in sorted(directory.iterdir(), key=lambda p: p.name.lower()):
                if (file.is_file()
                        and file.suffix.lower() in (ECLIPSE_FORMATS if app_name == "Eclipse Java" else SUPPORTED_FORMATS)
                        and file.resolve().is_relative_to(directory.resolve())):
                    candidates.append(file)
            results[app_name] = candidates
        return results

    def connect_apps(self, selected_apps):
        """Connect GUI names to files. Never choose between multiple installers."""
        scanned = self.scan()
        connections = {}
        for name in dict.fromkeys(selected_apps):
            if name not in APP_FOLDERS:
                connections[name] = "Unknown application"
                continue
            app_dir = self.installer_folder / APP_FOLDERS[name]
            if not app_dir.is_dir():
                connections[name] = "Application folder missing"
                continue
            files = scanned[name]
            if len(files) == 0:
                connections[name] = "No supported installer found"
            elif len(files) > 1:
                connections[name] = "Multiple installers found; choose one manually"
            else:
                connections[name] = {
                    "path": str(files[0]),
                    "type": files[0].suffix.lower(),
                    "status": "Ready",
                }
        return connections


if __name__ == "__main__":
    scanner = InstallerScanner()
    results = scanner.connect_apps(APP_FOLDERS.keys())
    print("STM installer scan:", scanner.installer_folder)
    for name, result in results.items():
        if isinstance(result, dict):
            print(f"{name}: {result['type']}  ->  {result['path']}")
        else:
            print(f"{name}: {result}")
