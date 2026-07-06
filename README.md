# 📥 Download Manager Daemon

A lightweight, high-performance background service (daemon) written in Python that automatically monitors a directory (like your `Downloads` folder) and organizes newly arrived or modified files into structured subfolders based on their file extensions.

## ✨ Features

- **Event-Driven Architecture**: Built using the `watchdog` library, utilizing native operating system filesystem event APIs (`FSEvents` on macOS, `inotify` on Linux, `ReadDirectoryChangesW` on Windows) for near-zero CPU usage when idle.
- **Customizable Rules**: Easily map file extensions to custom folder paths via a simple JSON configuration file.
- **Robust Move Logic**: Checks if files are still being written to (e.g., active browser downloads) before attempting to move them.
- **Auto-Rename Collision Handling**: Appends numbered suffixes (e.g. `report (1).pdf`) to avoid overwriting files with identical names.
- **Bulk Organizer Mode**: Option to organize all existing files in the directory on startup.
- **Comprehensive Logging**: Outputs logs to both console and a log file (`~/.daemon.log`) to keep track of operations.

---

## 🚀 Quick Start

### 1. Install Dependencies
This project requires Python 3.7+ and has only one external dependency:

```bash
pip install watchdog
```

Alternatively, install via the requirements file:
```bash
pip install -r requirements.txt
```

### 2. Run the Daemon
Start monitoring your default downloads folder:

```bash
python daemon.py
```

To monitor a different folder:
```bash
python daemon.py --source ~/Desktop
```

To organize all existing files inside the monitored directory before starting the monitoring service:
```bash
python daemon.py --organize-existing
```

---

## ⚙️ Configuration

On its first run, the daemon creates a default configuration file at `~/.download_manager_config.json`. 

You can customize the folder structure by editing this file. The format is a simple JSON object mapping file extensions to target subfolders (relative to the monitored source directory):

```json
{
    "pdf": "Documents/PDFs",
    "docx": "Documents/Word",
    "jpg": "Images/Photos",
    "png": "Images/Graphics",
    "mp3": "Audio/Music",
    "zip": "Archives/ZIP",
    "py": "Code/Python",
    "dmg": "Programs/macOS",
    "exe": "Programs/Windows"
}
```

If the daemon encounters an extension not listed in your config, it will place the file in the `Other` directory.

---

## 🛠️ Command-Line Arguments

| Flag | Argument | Description |
|------|----------|-------------|
| `--source` | `Path` | Source directory to monitor (defaults to `~/Downloads`) |
| `--config` | `Path` | Path to a custom configuration JSON file |
| `--organize-existing` | None | Organize all files currently in the source folder before beginning to monitor |

---

## 🧪 Running Tests

A comprehensive test suite is included to verify configuration loading, extension detection, organization logic, collision handling, and unknown extension handling.

To run the tests:
```bash
python test_daemon.py
```
