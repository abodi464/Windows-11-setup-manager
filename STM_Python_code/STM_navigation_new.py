from tkinter import *
from tkinter import messagebox
from pathlib import Path
from zipfile import ZipFile, BadZipFile
import base64
import threading
from queue import Queue, Empty

from scan_test import InstallerScanner, get_project_folder
from installed_check import InstalledAppChecker
from installer_engine import ApplicationInstaller
from report_manager import ReportManager

# STM finds all folders beside its Python file (or its eventual .exe).
# This is independent of drive letters: C:, D:, and USB drives all work.
project_dir = get_project_folder()
scanner = InstallerScanner(project_dir)
checker = InstalledAppChecker()
installer = ApplicationInstaller(project_dir)
report = ReportManager(project_dir)
installation_queue = Queue()
installing = False


def find_asset(filename):
    
    candidates = (
        project_dir / filename,
        project_dir / "App_objects" / "app_icon" / filename,
        project_dir / "App_objects" / "app_install_logo" / filename,
        project_dir / "tick" / filename,
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"Cannot find required asset: {filename}")


windowX = Tk() #instantiate an instance of a window

windowX.geometry("820x620")
windowX.resizable(False,False)
windowX.title("STM")
icon = PhotoImage(file=str(find_asset('stm_logo.png')))
windowX.iconphoto(True,icon)
windowX.config(background="#222222")

photo_titel = PhotoImage(file=str(find_asset('stm_titel.png'))).subsample(2)  # half size
label = Label(windowX, image=photo_titel, bg="#222222", bd=0)
label.place(x=20, y=0)



BLUE = "#078BFF"
GRAY = "#393939"
DARK = "#222222"

#create the blue outline container
button_border = Frame(windowX, bg=DARK)
button_border.place(x=20, y=205, width=275, height=34)

#create the clickable button
install_button = Label(
    button_border,
    text="Install applications",
    font=("Segoe UI", 13),
    fg=BLUE,
    bg=GRAY,
    anchor="w",
    padx=5,
    cursor="hand2"
)

install_button.pack(
    fill="both",
    expand=True,
    padx=2,
    pady=2
)

#mouse enters the button
def mouse_enter(event):
    button_border.config(bg=BLUE)

#mouse leaves the button
def mouse_leave(event):
    button_border.config(bg=DARK)
    install_button.config(bg=GRAY)

#mouse holds down left click
def mouse_press(event):
    install_button.config(bg="white")

#mouse releases left click
def mouse_release(event):
    install_button.config(bg=GRAY)
    # Opening the next screen happens only after a valid click is released.
    if 0 <= event.x < install_button.winfo_width() and 0 <= event.y < install_button.winfo_height():
        show_profile_menu()

#connect mouse actions to functions
install_button.bind("<Enter>", mouse_enter)
install_button.bind("<Leave>", mouse_leave)
install_button.bind("<ButtonPress-1>", mouse_press)
install_button.bind("<ButtonRelease-1>", mouse_release)

#View installation report button

report_border = Frame(windowX, bg="#222222")
report_border.place(x=20, y=250, width=275, height=34)

report_button = Label(
    report_border,
    text="View installation report",
    font=("Segoe UI", 13),
    fg="#078BFF",
    bg="#393939",
    anchor="w",
    padx=5,
    cursor="hand2"
)

report_button.pack(
    fill="both",
    expand=True,
    padx=2,
    pady=2
)

# Mouse effects
def report_enter(event):
    report_border.config(bg="#078BFF")

def report_leave(event):
    report_border.config(bg="#222222")
    report_button.config(bg="#393939")

def report_press(event):
    report_button.config(bg="white")

def report_release(event):
    report_button.config(bg="#393939")
    if 0 <= event.x < report_button.winfo_width() and 0 <= event.y < report_button.winfo_height():
        show_installation_report()

report_button.bind("<Enter>", report_enter)
report_button.bind("<Leave>", report_leave)
report_button.bind("<ButtonPress-1>", report_press)
report_button.bind("<ButtonRelease-1>", report_release)



#save data button

save_border = Frame(windowX, bg="#222222")
save_border.place(x=20, y=295, width=105, height=34)

save_button = Label(
    save_border,
    text="Save data",
    font=("Segoe UI", 13),
    fg="#078BFF",
    bg="#393939",
    anchor="w",
    padx=5,
    cursor="hand2"
)

save_button.pack(
    fill="both",
    expand=True,
    padx=2,
    pady=2
)

# Mouse effects
def save_enter(event):
    save_border.config(bg="#078BFF")

def save_leave(event):
    save_border.config(bg="#222222")
    save_button.config(bg="#393939")

def save_press(event):
    save_button.config(bg="white")

def save_release(event):
    save_button.config(bg="#393939")

    if 0 <= event.x < save_button.winfo_width() and 0 <= event.y < save_button.winfo_height():
        save_report()

save_button.bind("<Enter>", save_enter)
save_button.bind("<Leave>", save_leave)
save_button.bind("<ButtonPress-1>", save_press)
save_button.bind("<ButtonRelease-1>", save_release)



#load data button


load_border = Frame(windowX, bg="#222222")
load_border.place(x=140, y=295, width=105, height=34)

load_button = Label(
    load_border,
    text="Load data",
    font=("Segoe UI", 13),
    fg="#078BFF",
    bg="#393939",
    anchor="w",
    padx=5,
    cursor="hand2"
)

load_button.pack(
    fill="both",
    expand=True,
    padx=2,
    pady=2
)

# Mouse effects
def load_enter(event):
    load_border.config(bg="#078BFF")

def load_leave(event):
    load_border.config(bg="#222222")
    load_button.config(bg="#393939")

def load_press(event):
    load_button.config(bg="white")

def load_release(event):
    load_button.config(bg="#393939")

    if 0 <= event.x < load_button.winfo_width() and 0 <= event.y < load_button.winfo_height():
        load_report()

load_button.bind("<Enter>", load_enter)
load_button.bind("<Leave>", load_leave)
load_button.bind("<ButtonPress-1>", load_press)
load_button.bind("<ButtonRelease-1>", load_release)







# ------------------------------- SCREEN NAVIGATION -------------------------------


EMPLOYEE_APPS = ["Google Chrome", "Webex", "AnyDesk", "Zoom", "VLC", "Adobe Acrobat"]
STUDENT_APPS = ["Google Chrome", "Webex", "LockDown Browser", "Zoom", "VLC"]

# Arrange the custom applications in the same three columns as the design.
CUSTOM_APP_COLUMNS = [
    ["Google Chrome", "Webex", "Zoom", "AnyDesk", "VLC"],
    ["Python", "Java", "PyCharm", "Eclipse Java", "Adobe Acrobat"],
    ["Blender", "FreeCAD", "LockDown Browser"],
]


class STMButton:
    """Reusable button that matches the blue-hover/white-press STM design."""

    def __init__(self, parent, text, x, y, width, height, action):
        self.parent = parent
        self.action = action
        self.x, self.y, self.width, self.height = x, y, width, height
        self.is_pressed = False

        self.border = Frame(parent, bg=DARK)
        self.text = Label(
            self.border,
            text=text,
            font=("Segoe UI", 13),
            fg=BLUE,
            bg=GRAY,
            anchor="w",
            padx=5,
            cursor="hand2",
        )
        self.text.pack(fill="both", expand=True, padx=2, pady=2)
        self.text.bind("<Enter>", self.mouse_enter)
        self.text.bind("<Leave>", self.mouse_leave)
        self.text.bind("<ButtonPress-1>", self.mouse_press)
        self.text.bind("<ButtonRelease-1>", self.mouse_release)

    def show(self, x=None, y=None):
        if x is not None:
            self.x = x
        if y is not None:
            self.y = y
        self.border.place(x=self.x, y=self.y, width=self.width, height=self.height)

    def hide(self):
        self.border.place_forget()
        self.border.config(bg=DARK)
        self.text.config(bg=GRAY)
        self.is_pressed = False

    def mouse_enter(self, event):
        self.border.config(bg=BLUE)

    def mouse_leave(self, event):
        self.border.config(bg=DARK)
        self.text.config(bg=GRAY)

    def mouse_press(self, event):
        self.is_pressed = True
        self.text.config(bg="white")

    def mouse_release(self, event):
        self.text.config(bg=GRAY)
        inside = (0 <= event.x < self.text.winfo_width() and
                  0 <= event.y < self.text.winfo_height())
        if self.is_pressed and inside and self.action is not None:
            self.action()
        self.is_pressed = False


main_borders = [button_border, report_border, save_border, load_border]

# The extra screens share a fixed title area and a Back button.
install_heading = Label(
    windowX, text="Install applications", bg=GRAY, fg=BLUE,
    font=("Segoe UI", 13), anchor="w", padx=5,
)

profile_names = ["Employee", "Student", "Other"]
profile_buttons = {}
for index, profile_name in enumerate(profile_names):
    profile_buttons[profile_name] = STMButton(
        windowX, profile_name.capitalize(), 20, 290 + index * 45, 275, 34,
        lambda name=profile_name: choose_profile(name),
    )

selected_profile = None
screen = "main"

install_profile_button = STMButton(
    windowX, "Install", 310, 290, 98, 34,
    lambda: preview_installation(),
)

back_button = STMButton(
    windowX, "Back", 20, 570, 105, 34,
    lambda: go_back(),
)

custom_heading = Label(
    windowX, text="Applications", font=("Segoe UI", 13),
    fg=BLUE, bg=DARK,
)
custom_selection = {}
custom_widgets = []

# Load the custom blue tick from the script folder or App_objects.
tick_path = find_asset("tick.png")

original_tick = PhotoImage(file=str(tick_path))
# Shrink the uploaded 650px artwork so it fits in the 28x28 checkbox.
tick_scale = max(1, (max(original_tick.width(), original_tick.height()) + 23) // 24)
tick_image = original_tick.subsample(tick_scale, tick_scale)


APP_LOGO_FILES = {
    "Google Chrome": "google_logo.png",
    "Webex": "webex_logo.png",
    "Zoom": "zoom_logo.png",
    "AnyDesk": "anydesk_logo.png",
    "VLC": "VLC_logo.png",
    "Python": "python_logo.png",
    "Java": "java_logo.png",
    "PyCharm": "pycharm_logo.png",
    "Eclipse Java": "eclipse_logo.png",
    "Adobe Acrobat": "adobe_acrobat_logo.png",
    "Blender": "blender_logo.png",
    "FreeCAD": "freecad_logo.png",
    "LockDown Browser": "lockdown_browser_logo.png",
}


def find_app_logo(filename):
    
    paths = [
        project_dir / filename,
        project_dir / "app_install_logo" / filename,
        project_dir / "app_install_logo" / "app_install_logo" / filename,
        project_dir / "App_objects" / "app_install_logo" / filename,
    ]
    for path in paths:
        if path.is_file():
            return PhotoImage(file=str(path))

    
    for archive_name in ("app_install_logo.zip", "STM_navigation_logos_bundle.zip"):
        archive_path = project_dir / archive_name
        if not archive_path.is_file():
            continue
        try:
            with ZipFile(archive_path) as archive:
                for member in archive.namelist():
                    if Path(member).name.lower() == filename.lower():
                        png_data = archive.read(member)
                        encoded_png = base64.b64encode(png_data).decode("ascii")
                        return PhotoImage(data=encoded_png)
        except (BadZipFile, OSError) as error:
            print(f"Could not read {archive_name}: {error}")

    
    print(f"Warning: logo not found: {filename}. The application name will still display.")
    return None


# Keep PhotoImage references: Tkinter images otherwise disappear.
app_logo_images = {}
for app_name, filename in APP_LOGO_FILES.items():
    original_logo = find_app_logo(filename)
    if original_logo is None:
        app_logo_images[app_name] = None
        continue
    # Approx. 35 px: slightly larger than the 28x28 tick boxes.
    scale = max(1, (max(original_logo.width(), original_logo.height()) + 34) // 35)
    app_logo_images[app_name] = original_logo.subsample(scale, scale)


def create_custom_choices():
    """Create app logos, names and tick boxes in three aligned columns."""
    column_x_positions = [20, 284, 548]
    for column, app_names in enumerate(CUSTOM_APP_COLUMNS):
        for row, app_name in enumerate(app_names):
            x = column_x_positions[column]
            y = 375 + row * 37
            custom_selection[app_name] = False

            logo_label = Label(
                windowX, image=app_logo_images[app_name],
                bg=DARK, bd=0, cursor="hand2",
            )
            name_label = Label(
                windowX, text=app_name, font=("Segoe UI", 12),
                bg=DARK, fg=BLUE, anchor="w", cursor="hand2",
            )
            checkbox = Label(
                windowX, image="", bg="#171717", cursor="hand2",
            )

            # All three parts of a row can toggle the same application.
            # The default name=name is needed because these rows use a loop.
            for widget in (logo_label, name_label, checkbox):
                widget.bind("<ButtonRelease-1>",
                            lambda event, name=app_name: toggle_custom_app(name))
            custom_widgets.append((logo_label, name_label, checkbox, x, y))


def toggle_custom_app(app_name):
    """Include or exclude an application in the Other profile."""
    custom_selection[app_name] = not custom_selection[app_name]
    for logo_label, name_label, checkbox, x, y in custom_widgets:
        if name_label.cget("text") == app_name:
            # Preserve the user's custom PNG tick icon from the last update.
            checkbox.config(image=tick_image if custom_selection[app_name] else "")
            break


def hide_custom_choices():
    custom_heading.place_forget()
    for logo_label, name_label, checkbox, x, y in custom_widgets:
        logo_label.place_forget()
        name_label.place_forget()
        checkbox.place_forget()


def show_custom_choices():
    custom_heading.place(x=25, y=340)
    for logo_label, name_label, checkbox, x, y in custom_widgets:
        logo_label.place(x=x, y=y, width=36, height=36)
        name_label.place(x=x + 42, y=y, width=182, height=34)
        checkbox.place(x=x + 232, y=y + 3, width=28, height=28)


def hide_secondary_screen():
    install_heading.place_forget()
    for profile_button in profile_buttons.values():
        profile_button.hide()
    install_profile_button.hide()
    back_button.hide()
    hide_custom_choices()


def show_main_menu():
    """Restore the original four STM main-menu buttons."""
    global screen, selected_profile
    screen = "main"
    selected_profile = None
    hide_secondary_screen()
    # Reset the original buttons to their non-hover colors when returning.
    for original_border, original_label in [
        (button_border, install_button),
        (report_border, report_button),
        (save_border, save_button),
        (load_border, load_button),
    ]:
        original_border.config(bg=DARK)
        original_label.config(bg=GRAY)
    # Restore original coordinates without rebuilding your existing buttons.
    main_borders[0].place(x=20, y=205, width=275, height=34)
    main_borders[1].place(x=20, y=250, width=275, height=34)
    main_borders[2].place(x=20, y=295, width=105, height=34)
    main_borders[3].place(x=140, y=295, width=105, height=34)


def show_profile_menu():
    """Main menu -> Employee / Student / Other."""
    global screen, selected_profile
    screen = "profiles"
    selected_profile = None
    hide_report_panel()
    for main_border in main_borders:
        main_border.place_forget()
    hide_secondary_screen()
    install_heading.place(x=20, y=205, width=275, height=34)
    for index, name in enumerate(profile_names):
        profile_buttons[name].show(x=20, y=290 + 45 * index)
    back_button.show()


def choose_profile(profile_name):
    """Keep the chosen profile visible; reveal Install beside it."""
    global screen, selected_profile
    screen = "selected"
    selected_profile = profile_name
    for profile_button in profile_buttons.values():
        profile_button.hide()
    profile_buttons[profile_name].show(x=20, y=290)
    install_profile_button.show()
    hide_custom_choices()
    if profile_name == "Other":
        show_custom_choices()


# ------------------------------- INSTALLATION REPORT -------------------------------
report_panel = Frame(windowX, bg=GRAY)
report_title = Label(report_panel, text="Installation report", fg=BLUE,
                     bg=GRAY, font=("Segoe UI", 13), anchor="w")
report_title.pack(fill="x", padx=8, pady=(6, 3))
report_scroll = Scrollbar(report_panel, orient=VERTICAL)
report_scroll.pack(side=RIGHT, fill="y")
report_text = Text(report_panel, bg=GRAY, fg=BLUE, font=("Consolas", 10),
                   wrap="word", relief="flat", bd=0, highlightthickness=0,
                   insertbackground=BLUE, padx=8, pady=4,
                   yscrollcommand=report_scroll.set)
report_text.pack(side=LEFT, fill="both", expand=True)
report_scroll.config(command=report_text.yview)
report_text.config(state="disabled")


def refresh_report_text():
    """Only called from Tkinter's main thread."""
    report_text.config(state="normal")
    report_text.delete("1.0", END)
    report_text.insert("1.0", report.format_report())
    report_text.config(state="disabled")


def hide_report_panel():
    report_panel.place_forget()


def show_installation_report():
    """Display the last batch (or loaded historical report) on the right."""
    refresh_report_text()
    report_panel.place(x=385, y=185, width=415, height=400)


def save_report():
    if installing:
        messagebox.showwarning("STM", "Installation is still running. Save after it finishes.")
        return
    ok, description = report.save()
    if ok:
        messagebox.showinfo("STM — Save data", description)
    else:
        messagebox.showwarning("STM — Save data", description)


def load_report():
    if installing:
        messagebox.showwarning("STM", "Installation is still running. Load after it finishes.")
        return
    ok, description = report.load()
    if ok:
        show_installation_report()
        messagebox.showinfo("STM — Load data", description)
    else:
        # Missing files are expected on a brand-new computer, not a crash.
        messagebox.showwarning("STM — Load data", description)


def installer_worker(ready_items):
    """Run sequential installers off the Tkinter thread."""
    for item in ready_items:
        try:
            result = installer.install_one(item, confirmed=True)
        except Exception as error:
            result = {"name": item["name"], "status": "Failed",
                      "detail": f"Installer error: {error}"}
        installation_queue.put(result)
    installation_queue.put(None)  # None indicates that all packages finished.


def poll_installation_results():
    """Process thread results inside the main GUI thread, never from worker."""
    global installing
    completed = False
    while True:
        try:
            result = installation_queue.get_nowait()
        except Empty:
            break
        if result is None:
            completed = True
        else:
            report.add_result(result)
            if report_panel.winfo_manager():
                refresh_report_text()

    if completed:
        installing = False
        show_main_menu()
        show_installation_report()
        messagebox.showinfo("STM", "Finished processing the selected software. Review the report and choose Save data.")
    else:
        windowX.after(150, poll_installation_results)


def preview_installation():
    """Build a plan, ask for confirmation, then install supported packages."""
    global installing
    if installing:
        messagebox.showwarning("STM", "An installation is already in progress.")
        return

    # Preserve  original Employee / Student / Other selections.
    if selected_profile == "Employee":
        apps = EMPLOYEE_APPS
    elif selected_profile == "Student":
        apps = STUDENT_APPS
    else:
        apps = [name for name, selected in custom_selection.items() if selected]

    if not apps:
        messagebox.showwarning("STM", "Select at least one application first.")
        return

    try:
        plan = installer.prepare(apps, scanner=scanner, checker=checker)
    except Exception as error:
        messagebox.showerror("STM", f"Could not prepare installer list: {error}")
        return

    ready = [item for item in plan if item["status"] == "Ready"]
    overview = "\n".join(f"{item['name']}: {item['status']}" for item in plan)
    if not ready:
        report.clear()
        for item in plan:
            report.add_result({"name": item["name"], "status": item["status"],
                               "detail": item["note"]})
        show_main_menu()
        show_installation_report()
        messagebox.showinfo("STM", "No installers are ready. Check the installation report.")
        return

    approved = messagebox.askyesno(
        "STM — Confirm installation",
        "Application check:\n\n" + overview +
        "\n\nOnly READY applications will be installed.\n"
        "READY items use unattended, package-specific methods.\n"
        "Unrecognized EXEs/downloaders are not launched.\n"
        "Some packages require approved MSI/ZIP replacements.\n"
        "No Registry match does not guarantee an app is absent.\n\n"
        "Proceed on this authorized Windows 11 computer?"
    )
    if not approved:
        return

    report.clear()
    for item in plan:
        if item["status"] != "Ready":
            report.add_result({"name": item["name"], "status": item["status"],
                               "detail": item["note"]})
    installing = True
    threading.Thread(target=installer_worker, args=(ready,), daemon=True).start()
    windowX.after(150, poll_installation_results)


def go_back():
    """From the selected profile go to profiles; from profiles go home."""
    if screen == "selected":
        show_profile_menu()
    else:
        show_main_menu()


def on_close():
    if installing:
        messagebox.showwarning("STM", "Installation in progress. Wait for the installers to finish before closing STM.")
        return
    windowX.destroy()


create_custom_choices()
# Initially hide the additional screens. Your existing main menu remains visible.
hide_secondary_screen()
windowX.protocol("WM_DELETE_WINDOW", on_close)



windowX.mainloop()  # Main Tkinter event loop