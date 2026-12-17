# 🚀 EVO Web Server Manager

A simple and powerful web interface to manage **Assetto Corsa EVO Dedicated Servers**.

## Version 1.6.1 — EVO 0.10.2

- Free Roam: choose Random spawn point on Dedicated Server 0.10.2+ or keep a fixed parking area. Max Players is separate (up to 500 where supported, experimental above 24).
- The dashboard reads each installed dedicated server version directly from its executable.
- Rolling starts, driving assists, stability and damage settings.
- Local server (LAN) mode and JSON result export.
- First launch can import a previous installation into an empty folder.
- Safe dedicated-server synchronization preserves custom car entries and user data.
- Previous dedicated logs are archived in each server's log_history before restart.
- Import Car Mod registers mechanical presets from installed KSPKG packages.

Stop all old servers and the old Engine before upgrading. If migrating to a
different folder, remove the old service first and enable it again from the new
Control Panel. Keep the original folder as a backup. Do not run two managers
against the same game ports.

For an in-place update, the installer preserves settings, servers, results,
logs and mods. Old executables are backed up.

The application consists of two programs that must
remain in the same folder:

- `EVO Web Server Manager Control Panel.exe` contains the Windows configuration
  interface. Closing it does not stop the web interface or dedicated servers.
- `EVO Web Server Manager Engine.exe` runs the web interface, watchdog and
  dedicated-server management without a desktop window.

The Control Panel offers three operating modes:

1. Direct: press **Start / Restart Engine** when needed.
2. Start after user sign-in: Engine starts automatically through the user's
   Windows Startup shortcut.
3. Windows service: only Engine starts during system boot, before any user signs
   in. Enabling or removing this mode requires Windows administrator approval.

Opening Control Panel while Engine is already running only displays the settings
and service controls; it never starts a duplicate Engine instance.

Keep the application in a permanent writable folder before installing the
service. Moving or renaming the Engine executable afterwards will break the
registered service path.

### Update from v1.4.x, v1.5.x or v1.6.0

Run `EVO Web Server Manager v1.6.1 Installer.exe`, select the folder containing
the previous version and confirm the migration. The installer preserves
`app_config.json`, `servers`, logs and results; it copies the new Control Panel,
Engine and PDF manual, retaining existing executables for rollback.

👉 No configuration needed  
👉 Just run the `.exe` and start your server  

---

## 📥 Download

👉 **[Download latest version](https://github.com/mostrotarlo/Assetto-Corsa-EVO-Server-Manager-Remote-Management-Web-Interface-/releases/latest)**

✔ No installation required  
✔ Just run the `.exe`  
✔ Works locally and remotely  

---

## 📸 Preview

![Dashboard](Screenshot%201.png)
![Server](Screenshot%202.png)

---

## ⚡ Quick Start

1. Download the `.exe`
2. Run it
3. Open your browser:

http://127.0.0.1:5000

4. Login and start managing your servers

### Easy setup guide / Guida facile

For a very simple, step-by-step setup guide in Italian and English, see:

**[EVO WEB SERVER MANAGER - GUIDA FACILE IT-EN.md](EVO%20WEB%20SERVER%20MANAGER%20-%20GUIDA%20FACILE%20IT-EN.md)**

---

## ✨ Features

- Create and manage multiple EVO dedicated servers  
- Remote web interface  
- Start / stop single server  
- Start / stop all servers  
- Automatic server folder setup  

### Configuration:
- Tracks  
- Cars  
- Weather  
- Grip  
- Sessions  

### Automation:
- Auto-generate `-serverconfig`  
- Auto-generate `-seasondefinition`  

✔ Remote access via IP or domain (Caddy supported)

---

## 🌐 Remote Access (Caddy example)

```caddy
yourdomain.com {
    reverse_proxy localhost:5000
}
```

---

## 🧠 How it works

The application generates encoded configuration strings required by Assetto Corsa EVO:

- `-serverconfig`
- `-seasondefinition`

Then launches the official dedicated server automatically.

---

## ⚠️ Requirements (DEV only)

```bash
pip install -r requirements.txt
python main.py
```

---

## 📦 Build EXE

```bash
python -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --onefile ^
  --windowed ^
  --name "EVO Web Server Manager" ^
  --add-data "templates;templates" ^
  main.py
```

---

## ❤️ Support

💰 [Donate via PayPal](https://www.paypal.com/donate/?business=7AVK9RRTQHSNJ&no_recurring=1&currency_code=EUR)

Every contribution helps improve the project and add new features 🚀

---

## 📬 Contact

Discord: `mostrotarlo`

---

## 📜 License

MIT License

---

## 👤 Author

Developed by **Fabio Lombardi**

---

## 🔥 Roadmap

- Multi-server dashboard improvements  
- Better UI/UX  
- Auto-detect EVO installation  
- Discord integration  
- Server monitoring  

---

## ⚠️ Disclaimer

This project is **not affiliated with Kunos Simulazioni**.
