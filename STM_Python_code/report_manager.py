"""Step 5: save and load the report as TXT plus restorable JSON records."""
from datetime import datetime
from pathlib import Path
import json
from scan_test import get_project_folder


class InstallationRecord:
    def __init__(self, name, status, detail="", return_code=None, timestamp=None):
        self.name = str(name)
        self.status = str(status)
        self.detail = str(detail)
        self.return_code = return_code
        self.timestamp = timestamp or datetime.now().isoformat(timespec="seconds")

    def as_dict(self):
        return {"name": self.name, "status": self.status, "detail": self.detail,
                "return_code": self.return_code, "timestamp": self.timestamp}

    def format_line(self):
        
        line = f"{self.name}: {self.status}"
        if self.detail:
            line += f"\n    {self.detail}"
        if self.return_code is not None:
            line += f"\n    Exit code: {self.return_code}"
        return line


class ReportManager:
    def __init__(self, project_folder=None):
        self.project_folder = Path(project_folder or get_project_folder()).resolve()
        self.folder = self.project_folder / "Installation_report"
        self.records = []
        self.loaded_text = ""

    def clear(self):
        self.records = []
        self.loaded_text = ""

    def add_result(self, result):
        """Convert an installation-result dictionary to a stored object."""
        self.loaded_text = ""
        record = InstallationRecord(
            name=result.get("name", "Unknown"),
            status=result.get("status", "Unknown"),
            detail=result.get("detail", ""),
            return_code=result.get("return_code"),
            timestamp=result.get("timestamp"),
        )
        self.records.append(record)
        return record

    def format_report(self):
        if not self.records:
            return self.loaded_text or "No installation report available."
        total = len(self.records)
        success = sum(rec.status in ("Installed", "Installer succeeded", "Restart required") for rec in self.records)
        failed = sum(rec.status == "Failed" for rec in self.records)
        lines = ["STM 0.1 — Installation report", "=" * 32,
                 f"Processed: {total} | Succeeded/restart: {success} | Failed: {failed}", ""]
        for record in self.records:
            lines.append(record.format_line())
            lines.append("")
        return "\n".join(lines).rstrip() + "\n"

    def save(self):
        """Save a human-readable TXT and a JSON file that restores record objects."""
        if not self.records:
            return False, "No new installation results to save."
        self.folder.mkdir(parents=True, exist_ok=True)
        text_file = self.folder / "installation_report.txt"
        json_file = self.folder / "installation_report.json"
        try:
            text_file.write_text(self.format_report(), encoding="utf-8")
            json_file.write_text(
                json.dumps([r.as_dict() for r in self.records], indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError as error:
            return False, f"Could not save report: {error}"
        return True, f"Report saved to {text_file}"

    def load(self):
        """Load JSON records when present, or display the TXT report if only TXT exists."""
        json_file = self.folder / "installation_report.json"
        text_file = self.folder / "installation_report.txt"
        if json_file.is_file():
            try:
                data = json.loads(json_file.read_text(encoding="utf-8"))
                if not isinstance(data, list):
                    raise ValueError("Expected a list of saved records")
                restored = []
                for item in data:
                    if not isinstance(item, dict) or "name" not in item or "status" not in item:
                        raise ValueError("Invalid report entry")
                    restored.append(InstallationRecord(
                        item["name"], item["status"], item.get("detail", ""),
                        item.get("return_code"), item.get("timestamp"),
                    ))
                self.records = restored
                self.loaded_text = ""
                return True, f"Loaded {len(restored)} installation records."
            except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
                return False, f"Could not load saved report: {error}"
        if text_file.is_file():
            try:
                loaded_text = text_file.read_text(encoding="utf-8")
            except OSError as error:
                return False, f"Could not read report: {error}"
            self.records = []
            self.loaded_text = loaded_text
            return True, "Loaded text report (historical results only)."
        return False, "No saved report found in Installation_report."
