"""STM: unattended installation recipes for all 13 supported applications.

The installer file must be supplied locally, trusted, and appropriate for its
vendor. An EXE has no universal silent switch; each recipe is explicit.
Unsupported download stubs are rejected, never launched with guessed switches.

No installation happens in prepare(). install_one() requires confirmed=True.
"""

from datetime import datetime
from pathlib import Path, PurePosixPath
import os
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile, BadZipFile

from scan_test import InstallerScanner, APP_FOLDERS, get_project_folder
from installed_check import InstalledAppChecker


# For each application STM requires a known, approved deployment package.
# MSI uses msiexec for every app. EXE/MSIX/ZIP have specific supported recipes.
EXE_SUPPORTED = {"AnyDesk", "VLC", "Java", "PyCharm", "FreeCAD", "Adobe Acrobat"}
PACKAGE_NOTES = {
    "Webex": "Replace the small Webex downloader EXE with Cisco's full Webex MSI.",
    "Zoom": "Replace ZoomInstaller.exe with the full ZoomInstallerFull.msi package.",
    "Adobe Acrobat": "Reader_en_install.exe is a web downloader. Use the full Adobe Reader MSI/deployment package or an official full AcroRdr EXE.",
    "Eclipse Java": "Replace eclipse-inst-jre EXE with the official Eclipse IDE for Java Developers ZIP archive.",
    "LockDown Browser": "Use an institution-authorized LockDown Browser MSI; the institution-specific EXE isn't configured here.",
    "Python": "Use the Python install-manager MSIX (per-user Windows packaged app) or a supported MSI.",
}


class ApplicationInstaller:
    def __init__(self, project_folder=None):
        self.project_folder = Path(project_folder or get_project_folder()).resolve()
        self.installer_root = self.project_folder / "Applications_installer_folder"
        self.report_folder = self.project_folder / "Installation_report"

    def _recipe_for(self, name, path):
        """Return (recipe, note) for an APPROVED package; never guess EXE flags."""
        ext = path.suffix.lower()
        filename = path.name.casefold()
        if ext == ".msi":
            return "msi", "Silent Windows Installer package; installs to vendor-configured destination."
        if ext == ".msix" and name == "Python":
            return "python_msix", "Install Python Manager for current Windows user using Add-AppxPackage."
        if ext == ".zip" and name == "Eclipse Java":
            return "eclipse_zip", "Extract official Eclipse IDE ZIP into Program Files\\Eclipse (requires permission)."
        if ext != ".exe" or name not in EXE_SUPPORTED:
            return None, PACKAGE_NOTES.get(name, "No verified unattended recipe for this file type.")
        if name == "AnyDesk":
            return "anydesk_exe", "AnyDesk documented --install <folder> --silent."
        if name == "VLC" and filename.startswith("vlc-"):
            return "nsis_exe", "VLC NSIS /S silent mode."
        if name == "Java" and (filename.startswith("jre-") or filename.startswith("jdk-")):
            return "java_exe", "Oracle Java offline /s silent mode; check package licensing and architecture."
        if name == "PyCharm" and filename.startswith("pycharm-"):
            return "pycharm_exe", "JetBrains PyCharm /S silent mode."
        if name == "FreeCAD" and filename.startswith("freecad"):
            return "nsis_exe", "FreeCAD NSIS /S silent mode."
        if name == "Adobe Acrobat" and filename.startswith("acror"):
            return "adobe_full_exe", "Official full Adobe Reader deployment EXE (not Reader_en_install downloader)."
        return None, PACKAGE_NOTES.get(name, "Unrecognized EXE; need official full vendor installer and supported switches.")

    def prepare(self, selected_apps, scanner=None, checker=None):
        """Preview each selected app; never install from here."""
        scanner = scanner or InstallerScanner(self.project_folder)
        checker = checker or InstalledAppChecker()
        connected = scanner.connect_apps(selected_apps)
        checker.scan_installed_apps()
        plan = []
        for name in dict.fromkeys(selected_apps):
            info = connected.get(name, "Unknown application")
            item = {"name": name, "status": "", "path": "", "type": "", "recipe": "", "note": ""}
            if not isinstance(info, dict):
                item["status"] = "Unavailable"
                item["note"] = str(info)
                if name in PACKAGE_NOTES:
                    item["note"] += ". " + PACKAGE_NOTES[name]
            elif checker.check_app(name):
                item["status"] = "Already registered"
                item["note"] = "Matched a Windows installed-app entry; skip by default."
            elif not checker.scan_successful:
                item["status"] = "Needs review"
                item["note"] = "Cannot read Windows installed-app Registry reliably on this computer."
            else:
                package = Path(info["path"]).resolve()
                if not (package.is_relative_to(self.installer_root.resolve()) and package.is_file()):
                    item["status"] = "Unavailable"
                    item["note"] = "Package missing or outside the approved installer folder."
                else:
                    recipe, note = self._recipe_for(name, package)
                    item["path"] = str(package)
                    item["type"] = package.suffix.lower()
                    item["note"] = note
                    if recipe is None:
                        item["status"] = "Needs package"
                    else:
                        item["status"] = "Ready"
                        item["recipe"] = recipe
            plan.append(item)
        return plan

    def _result(self, name, status="Skipped", detail="", return_code=None):
        return {"name": name, "status": status, "detail": detail,
                "return_code": return_code,
                "timestamp": datetime.now().isoformat(timespec="seconds")}

    def _build_command(self, item, log_path):
        """Produce argument lists (no shell=True) only for known packages."""
        package = Path(item["path"])
        name = item["name"]
        recipe = item["recipe"]
        if recipe == "msi":
            return ["msiexec.exe", "/i", str(package), "/qn", "/norestart", "/L*v", str(log_path)]
        if recipe == "anydesk_exe":
            base = Path(os.environ.get("ProgramFiles(x86)") or os.environ.get("ProgramFiles") or r"C:\Program Files")
            return [str(package), "--install", str(base / "AnyDesk"), "--silent"]
        if recipe == "nsis_exe":
            return [str(package), "/S"]
        if recipe == "java_exe":
            return [str(package), "/s"]
        if recipe == "pycharm_exe":
            return [str(package), "/S", f"/LOG={log_path}"]
        if recipe == "adobe_full_exe":
            return [str(package), "-sfx_nu", "/sAll", "/msi", "EULA_ACCEPT=YES"]
        if recipe == "python_msix":
            # Escape embedded single quotes before passing the path as a PowerShell literal.
            literal_path = str(package).replace("'", "''")
            script = "$ErrorActionPreference = 'Stop'; Add-AppxPackage -Path '" + literal_path + "' -ErrorAction Stop"
            return ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script]
        raise ValueError("Unsupported or unapproved installation recipe")

    def _install_eclipse_zip(self, package):
        """Unpack a verified Eclipse ZIP structure, rejecting unsafe paths.

        Expects the official Eclipse IDE ZIP with eclipse/eclipse.exe inside.
        This is a portable distribution, not an interactive setup EXE.
        """
        destination = Path(os.environ.get("ProgramFiles") or r"C:\Program Files") / "Eclipse"
        if destination.exists():
            return ("Already registered" if (destination / "eclipse.exe").is_file() else "Failed",
                    f"Eclipse destination already exists: {destination}. No files overwritten.")
        try:
            with ZipFile(package) as archive:
                members = archive.infolist()
                if len(members) > 25000 or sum(m.file_size for m in members) > 4_000_000_000:
                    return "Failed", "ZIP exceeds the safe file-count/expanded-size limit."
                names = {m.filename for m in members}
                if "eclipse/eclipse.exe" not in names:
                    return "Failed", "Use an official Eclipse IDE ZIP containing eclipse/eclipse.exe."
                # No file is extracted before every member is validated.
                for member in members:
                    s = member.filename
                    segments = PurePosixPath(s).parts
                    if (not s.startswith("eclipse/") or "\\" in s or ":" in s or
                            any(part in (".", "..") for part in segments) or
                            segments[0] != "eclipse" or
                            (member.external_attr >> 16) & 0o170000 == 0o120000):
                        return "Failed", f"Unsafe archive entry rejected: {s[:100]}"
                destination.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.TemporaryDirectory(prefix="stm_eclipse_", dir=destination.parent) as tmp:
                    staged = Path(tmp) / "eclipse"
                    for m in members:
                        relative = PurePosixPath(m.filename)
                        target = staged.joinpath(*relative.parts[1:])
                        if m.is_dir():
                            target.mkdir(parents=True, exist_ok=True)
                        else:
                            target.parent.mkdir(parents=True, exist_ok=True)
                            with archive.open(m) as src, target.open("wb") as dst:
                                shutil.copyfileobj(src, dst, length=1024 * 1024)
                    if not (staged / "eclipse.exe").is_file():
                        return "Failed", "Eclipse executable missing after extracting archive."
                    staged.rename(destination)
            return "Installed", f"Extracted Eclipse IDE to {destination} (no interactive wizard)."
        except (OSError, BadZipFile, ValueError, RuntimeError) as error:
            return "Failed", f"Could not extract Eclipse ZIP: {error}"

    def install_one(self, item, confirmed=False):
        """Install one approved local package ONLY after an explicit confirmation."""
        name = item.get("name", "Unknown")
        if not confirmed:
            return self._result(name, detail="Installation not confirmed by the technician.")
        if item.get("status") != "Ready":
            return self._result(name, detail=item.get("note", "Not ready"))
        if sys.platform != "win32":
            return self._result(name, detail="Actual installations require Windows 11.")
        package = Path(item.get("path", "")).resolve()
        if not package.is_file() or not package.is_relative_to(self.installer_root.resolve()):
            return self._result(name, detail="Installer missing or outside the approved installer directory.")
        # Re-evaluate recipe instead of trusting a UI-editable item dictionary.
        recipe, note = self._recipe_for(name, package)
        if recipe is None or item.get("recipe") != recipe:
            return self._result(name, detail="The installer or recipe changed. Run the preview again.")
        if recipe == "eclipse_zip":
            status, detail = self._install_eclipse_zip(package)
            return self._result(name, status, detail)

        log_folder = self.report_folder / "logs"
        log_folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        safe_name = "".join(ch if ch.isalnum() else "_" for ch in name)
        log_path = log_folder / f"{safe_name}_{stamp}.log"
        command = self._build_command(item, log_path)
        try:
            # No shell=True, no GUI automation, no guessing EXE switches.
            done = subprocess.run(command, cwd=str(package.parent), check=False,
                                  capture_output=(recipe == "python_msix"), text=(recipe == "python_msix"))
        except OSError as error:
            return self._result(name, "Failed", f"Could not start unattended installer: {error}")
        code = done.returncode
        if code in (0, 3010, 1641):
            if code in (3010, 1641):
                return self._result(name, "Restart required", "Unattended installation completed; restart required.", code)
            if recipe == "python_msix":
                return self._result(name, "Installer succeeded", "Python install manager MSIX registered for current user. Verify Python runtime separately.", code)
            checker = InstalledAppChecker()
            checker.scan_installed_apps()
            if checker.scan_successful and checker.check_app(name):
                return self._result(name, "Installed", "Unattended installation finished; Windows app registration found.", code)
            return self._result(name, "Verification required",
                                "Installer exited successfully but no matching Windows Registry record was found; verify in Settings > Apps.", code)
        if code == 1618:
            detail = "Another MSI installation is running (1618)."
        elif code == 1603:
            detail = "MSI fatal error (1603); check installation log."
        else:
            detail = f"Installer returned {code}; see vendor logs or installation output."
        if recipe == "python_msix" and getattr(done, "stderr", ""):
            detail += " " + done.stderr.strip()[:300]
        return self._result(name, "Failed", detail, code)


if __name__ == "__main__":
    engine = ApplicationInstaller()
    plan = engine.prepare(APP_FOLDERS)
    print("STM: Unattended installation preview for all 13 applications. No changes made.\n")
    for item in plan:
        print(f"{item['name']}: {item['status']} — {item['note']}")
        if item["path"]:
            print("  ", item["path"])
    print("\nPreview finished. Launch STM_navigation_new.py and confirm to install READY packages.")
