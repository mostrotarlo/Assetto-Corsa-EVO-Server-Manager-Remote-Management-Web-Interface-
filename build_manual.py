"""Build the v1.6.1 user manual PDF."""

from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "dist" / "EVO-Web-Server-Manager-v1.6.1" / "EVO Web Server Manager Manual.pdf"


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(18 * mm, 12 * mm, "EVO Web Server Manager v1.6.1")
    canvas.drawRightString(192 * mm, 12 * mm, f"Page {doc.page}")
    canvas.restoreState()


styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="TitleCenter", parent=styles["Title"], alignment=TA_CENTER, textColor=colors.HexColor("#b90000"), spaceAfter=12))
styles.add(ParagraphStyle(name="Subtitle", parent=styles["Heading2"], alignment=TA_CENTER, textColor=colors.HexColor("#444444"), spaceAfter=18))
styles.add(ParagraphStyle(name="H1Red", parent=styles["Heading1"], textColor=colors.HexColor("#b90000"), spaceBefore=8, spaceAfter=9))
styles.add(ParagraphStyle(name="H2Dark", parent=styles["Heading2"], textColor=colors.HexColor("#292929"), spaceBefore=7, spaceAfter=6))
styles.add(ParagraphStyle(name="BodyRoomy", parent=styles["BodyText"], leading=14, spaceAfter=7))
styles.add(ParagraphStyle(name="Note", parent=styles["BodyText"], backColor=colors.HexColor("#f2f2f2"), borderColor=colors.HexColor("#bbbbbb"), borderWidth=0.5, borderPadding=7, leading=13, spaceBefore=5, spaceAfter=9))


def p(text, style="BodyRoomy"):
    return Paragraph(text, styles[style])


def bullets(items):
    return [Paragraph(f"• {item}", styles["BodyRoomy"]) for item in items]

def numbered(items):
    return [p(f"<b>{i}.</b> {item}") for i, item in enumerate(items, 1)]


story = [
    Spacer(1, 35 * mm), p("EVO Web Server Manager", "TitleCenter"),
    p("User Manual - Version 1.6.1", "Subtitle"), Spacer(1, 12 * mm),
    p("Remote management and Windows service launcher for Assetto Corsa EVO Dedicated Server.", "Note"),
    Spacer(1, 35 * mm), p("Developed by Fabio Lombardi", "Subtitle"), PageBreak(),
    p("1. What is new in version 1.6.1", "H1Red"),
    p("Version 1.6.1 supports EVO 0.10.2: Free Roam, traffic, rolling starts, driver assists and local servers. The separate background Engine keeps running when the desktop window is closed."),
    *bullets([
        "Control Panel: edits application settings and starts, stops or restarts the Engine.",
        "Engine: runs the web interface, watchdog and dedicated-server processes without a desktop window.",
        "Windows service mode: starts the Engine during Windows boot, before a user signs in.",
        "Direct mode and start-at-sign-in mode remain available.",
        "Existing app_config.json and servers folders are compatible and preserved by the installer.",
    ]),
    p("Important", "H2Dark"),
    p("Keep both executable files in the same permanent folder. Do not move or rename the Engine after installing it as a Windows service.", "Note"),
    p("2. Updating from a previous version", "H1Red"),
    *bullets([
        "Stop all dedicated servers and close the old manager.",
        "For an in-place update run the v1.6.1 Installer. For a new folder open the Control Panel and select Yes to import a previous installation.",
        "Select the folder containing the previous installation.",
        "Confirm the summary. The installer copies the two new executables and this manual.",
        "app_config.json, servers, logs and results are not deleted or overwritten.",
        "Old executables are retained for rollback. To migrate to a new folder, remove the old Windows service first, then re-enable it in the new Control Panel.",
    ]), PageBreak(),
    p("2A. Riavvio dopo l'aggiornamento alla 1.6.1", "H1Red"),
    p("Dopo aver completato l'installazione, segui questa sequenza nell'ordine indicato."),
    *numbered([
        "Apri soltanto <b>EVO Web Server Manager Control Panel.exe</b>.",
        "Conferma il mantenimento delle impostazioni esistenti. Se hai scelto una nuova cartella, completa prima l'importazione.",
        "Verifica la modalità di avvio. Se usavi il servizio Windows, lascia attiva la relativa spunta. Nella stessa cartella il servizio rimane registrato; in una nuova cartella va reinstallato dopo la rimozione di quello precedente.",
        "Premi <b>Save Settings</b>.",
        "Premi <b>Start / Restart Engine</b>.",
        "Conferma l'eventuale richiesta di amministratore. Attendi che il motore o il servizio risulti attivo.",
        "Premi <b>Open Web Interface</b> e accedi alla Dashboard.",
        "Aggiorna il Dedicated Server Kunos tramite Steam, se necessario. Verifica che tutti i server di gioco siano fermi.",
        "Premi <b>Sync Dedicated Server Files</b> nella Dashboard. Attendi il completamento; i server ancora attivi vengono saltati.",
        "Premi <b>Start</b> sui server desiderati e verifica lo stato RUNNING. Per il ripristino automatico ai successivi avvii, lascia attiva Restore previously running servers on startup.",
    ]),
    p("<b>IMPORTANTE: non aprire manualmente Engine.exe.</b> Il Control Panel avvia il motore nella modalità corretta. Puoi chiudere il Control Panel dopo l'avvio: il pannello web e i server rimarranno attivi. Non occorre riavviare Windows.", "Note"),
    PageBreak(),
    p("2B. Restart after upgrading to 1.6.1", "H1Red"),
    p("After installation is complete, follow these steps in order."),
    *numbered([
        "Open only <b>EVO Web Server Manager Control Panel.exe</b>.",
        "Confirm that you want to keep existing settings. If using a new folder, complete the import first.",
        "Check your startup mode. Keep Windows Service mode enabled if previously used. In the same folder the service remains registered; in a new folder reinstall it after removing the old service.",
        "Press <b>Save Settings</b>.",
        "Press <b>Start / Restart Engine</b>.",
        "Approve the administrator prompt if displayed. Wait for the Engine or service to show that it is running.",
        "Press <b>Open Web Interface</b> and log in to the Dashboard.",
        "Update the Kunos Dedicated Server through Steam if necessary. Make sure all game servers are stopped.",
        "Press <b>Sync Dedicated Server Files</b> in the Dashboard. Wait for completion; running servers are skipped.",
        "Press <b>Start</b> on the desired servers and check their RUNNING status. Keep Restore previously running servers on startup enabled for automatic recovery on future starts.",
    ]),
    p("<b>IMPORTANT: do not launch Engine.exe manually.</b> Control Panel starts the Engine in the correct mode. Once started, you may close Control Panel: the web interface and game servers remain active. No Windows reboot is required.", "Note"),
    PageBreak(),
    p("3. Control Panel", "H1Red"),
    p("Open EVO Web Server Manager Control Panel.exe. Opening it while the Engine is already running does not start a duplicate process."),
]

rows = [
    [p("Control", "H2Dark"), p("Purpose", "H2Dark")],
    [p("Save Settings"), p("Stores network, paths, authentication, watchdog and startup preferences.")],
    [p("Start / Restart Engine"), p("Starts direct mode or restarts the configured Windows service.")],
    [p("Stop Engine"), p("Stops the direct Engine or the Windows service.")],
    [p("Open Web Interface"), p("Opens the public URL when configured, otherwise the local address.")],
]
table = Table(rows, colWidths=[55 * mm, 112 * mm], repeatRows=1)
table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d9d9d9")),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#999999")),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
]))
story.extend([
    table, Spacer(1, 5 * mm),
    p("Closing the Control Panel does not stop the Engine or the web interface.", "Note"),
    p("4. Startup modes", "H1Red"),
    p("Direct", "H2Dark"), p("The Engine starts only when Start / Restart Engine is pressed. Use this for initial testing."),
    p("Start after user sign-in", "H2Dark"), p("Windows launches the Engine after the configured user signs in. This mode does not run before the sign-in screen."),
    p("Windows service", "H2Dark"), p("The Engine starts automatically with Windows under the LocalSystem account. Administrator approval is required when installing, removing, starting or stopping the service."),
    p("The two automatic startup checkboxes are mutually exclusive.", "Note"), PageBreak(),
    p("5. Web interface", "H1Red"),
    p("The dashboard lists servers in numerical order. From each server card you can open its live page, edit settings, start or stop it, copy its command, clone its race configuration or delete it."),
    p("Creating and cloning servers", "H2Dark"),
    *bullets([
        "Add Server creates a clean configuration with automatically assigned network ports.",
        "Clone copies race, track, car, session and weather settings from the selected server.",
        "Ports, server identity, runtime state and log path are regenerated for the new server.",
    ]),
    p("Dedicated log files", "H2Dark"),
    p("Every server has a Dedicated log file path. The default is servers/server_X/serverConfig/Assetto Corsa EVO Server.txt. The Engine automatically passes -log_file when it launches the official server."),
    p("Additional dedicated server arguments", "H2Dark"),
    p("Use this field only for arguments supported by the current Kunos dedicated server. Invalid or duplicated arguments can prevent the server from starting."),
    p("Mandatory pit stop", "H2Dark"),
    p("Mandatory pit stop options are available only for timed races longer than 20 minutes (more than 1200 seconds), matching the current dedicated-server limitation."),
    p("6. Watchdog", "H1Red"),
    p("When enabled, the watchdog checks servers that should be running. After an unexpected crash it attempts no more than two automatic restarts inside the configured time window. Intentional stops are not restarted."), PageBreak(),
    p("7. Remote access", "H1Red"),
    p("The default local address is http://127.0.0.1:5000. For Internet access, forward the application through a reverse proxy such as Caddy and set Public URL in the Control Panel."),
    p("Example Caddy configuration", "H2Dark"), p("yourdomain.example {<br/>    reverse_proxy localhost:5000<br/>}", "Note"),
    p("Protect the web interface with a strong password. Do not expose the management interface without authentication.", "Note"),
    p("8. Troubleshooting", "H1Red"),
    *bullets([
        "Web page unavailable: confirm Engine status and verify that the configured port is free.",
        "Service does not start: keep the application in its original folder and accept the administrator prompt.",
        "Server immediately crashes: inspect its dedicated log file and verify ports, race rules and extra arguments.",
        "Tracker misses data: verify that it reads the same Dedicated log file path configured for that server.",
        "Update reports a file in use: close the old application and Control Panel, then run the installer again.",
    ]),
    p("9. Removing service mode safely", "H1Red"),
    p("Open the Control Panel, clear Run Engine as a Windows service, and press Save Settings. Approve the administrator request. Do this before moving or deleting the application folder."),
    PageBreak(),
    p("10. EVO 0.10 features", "H1Red"),
    *bullets([
        "Stop the game servers, update Kunos Dedicated Server through Steam and select Sync Dedicated Server Files. Existing server settings, results, logs and custom car catalogue entries are preserved. Changed files are backed up.",
        "For Free Roam select Eifel, a starting location, time, traffic behaviour and quantity. Choose whether traffic collisions are enabled. Choose Random spawn point on 0.10.2+ to spread arrivals. Set Max Players separately: up to 500 on supported builds, experimental above 24.",
        "For a Race Weekend choose Standing Grid, Rolling Start Short or Rolling Start Full, when the event supports it.",
        "Driving Assists lets you set driver aid permissions, stability control and damage rate. Free permits driver choice.",
        "Local server prevents registration in the online lobby. Use it for LAN testing.",
        "Import Car Mod reads an installed .kspkg from the Engine account's mods folder and registers mechanical presets. Select the car and save; drivers need matching packages.",
    ]),
    p("Consult the bilingual easy guide included in the package for detailed steps and troubleshooting.", "Note"),
    p("Support", "H1Red"),
    p("GitHub: github.com/mostrotarlo/Assetto-Corsa-EVO-Server-Manager-Remote-Management-Web-Interface-<br/>Discord: mostrotarlo"),
])

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
doc = SimpleDocTemplate(str(OUTPUT), pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm,
                        topMargin=18 * mm, bottomMargin=20 * mm,
                        title="EVO Web Server Manager v1.6.1 User Manual", author="Fabio Lombardi")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(OUTPUT)
