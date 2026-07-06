#!/usr/bin/env python3
"""
daemon.py

A lightweight download manager daemon that monitors a directory (e.g. ~/Downloads)
for new or modified files using the watchdog library and moves them to organized
folders based on file extensions.

Author: OpenAI ChatGPT (Refactored)
"""

import argparse
import logging
import os
import shutil
import sys
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional, Set

# Watchdog imports
try:
    from watchdog.events import FileSystemEventHandler, FileSystemEvent
    from watchdog.observers import Observer
except ImportError as exc:
    sys.exit(
        "watchdog library is required to run this daemon.\n"
        "Install it with 'pip install watchdog' and try again."
    )


class DaemonConfig:
    """Configuration manager for the file organizer daemon"""
    
    DEFAULT_RULES = {
        # Documents
        "pdf": "Documents/PDFs",
        "doc": "Documents/Word",
        "docx": "Documents/Word",
        "txt": "Documents/Text",
        "rtf": "Documents/Text",
        "odt": "Documents/OpenOffice",
        "pages": "Documents/Pages",
        # Spreadsheets
        "xlsx": "Documents/Excel",
        "xls": "Documents/Excel",
        "csv": "Documents/CSV",
        "numbers": "Documents/Numbers",
        # Presentations
        "ppt": "Documents/PowerPoint",
        "pptx": "Documents/PowerPoint",
        "key": "Documents/Keynote",
        # Images
        "jpg": "Images/Photos",
        "jpeg": "Images/Photos",
        "png": "Images/Graphics",
        "gif": "Images/Graphics",
        "bmp": "Images/Graphics",
        "svg": "Images/Vectors",
        "webp": "Images/Graphics",
        "ico": "Images/Icons",
        "heic": "Images/Photos",
        "raw": "Images/RAW",
        "cr2": "Images/RAW",
        "nef": "Images/RAW",
        # Design
        "psd": "Design/Photoshop",
        "ai": "Design/Illustrator",
        "sketch": "Design/Sketch",
        "fig": "Design/Figma",
        "xd": "Design/AdobeXD",
        # Videos
        "mp4": "Videos/MP4",
        "avi": "Videos/AVI",
        "mkv": "Videos/MKV",
        "mov": "Videos/QuickTime",
        "wmv": "Videos/Windows",
        "flv": "Videos/Flash",
        "webm": "Videos/WebM",
        "m4v": "Videos/M4V",
        # Audio
        "mp3": "Audio/Music",
        "wav": "Audio/WAV",
        "flac": "Audio/FLAC",
        "aac": "Audio/AAC",
        "ogg": "Audio/OGG",
        "m4a": "Audio/M4A",
        "wma": "Audio/WMA",
        # Archives
        "zip": "Archives/ZIP",
        "rar": "Archives/RAR",
        "7z": "Archives/7Z",
        "tar": "Archives/TAR",
        "gz": "Archives/GZIP",
        "bz2": "Archives/BZIP2",
        # Code
        "py": "Code/Python",
        "js": "Code/JavaScript",
        "ts": "Code/TypeScript",
        "jsx": "Code/React",
        "tsx": "Code/React",
        "html": "Code/Web",
        "css": "Code/Web",
        "scss": "Code/Web",
        "java": "Code/Java",
        "cpp": "Code/CPP",
        "c": "Code/C",
        "h": "Code/Headers",
        "sh": "Code/Scripts",
        "bash": "Code/Scripts",
        "ps1": "Code/PowerShell",
        "rb": "Code/Ruby",
        "go": "Code/Go",
        "rs": "Code/Rust",
        "swift": "Code/Swift",
        "kt": "Code/Kotlin",
        "php": "Code/PHP",
        "sql": "Code/SQL",
        "json": "Code/Data",
        "xml": "Code/Data",
        "yaml": "Code/Data",
        "yml": "Code/Data",
        # Executables
        "exe": "Programs/Windows",
        "msi": "Programs/Installers",
        "dmg": "Programs/macOS",
        "pkg": "Programs/macOS",
        "deb": "Programs/Linux",
        "rpm": "Programs/Linux",
        "appimage": "Programs/Linux",
        "apk": "Programs/Android",
        # Fonts
        "ttf": "Fonts/TrueType",
        "otf": "Fonts/OpenType",
        "woff": "Fonts/Web",
        "woff2": "Fonts/Web",
        # 3D
        "obj": "3D/Models",
        "fbx": "3D/Models",
        "blend": "3D/Blender",
        "stl": "3D/Printing",
        "3ds": "3D/Models",
        # Ebooks
        "epub": "Books/EPUB",
        "mobi": "Books/Kindle",
        "azw": "Books/Kindle",
        "azw3": "Books/Kindle",
        # Disk Images
        "iso": "DiskImages/ISO",
        "img": "DiskImages/IMG",
        "vdi": "DiskImages/VirtualBox",
        "vmdk": "DiskImages/VMware",
        # Database
        "db": "Database/SQLite",
        "sqlite": "Database/SQLite",
        "mdb": "Database/Access",
        # Torrents
        "torrent": "Torrents"
    }

    def __init__(self, config_path: Optional[Path] = None):
        import json
        self.config_path = config_path or Path.home() / ".download_manager_config.json"
        self.rules = self.load_config()

    def load_config(self) -> Dict[str, str]:
        import json
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    custom_rules = json.load(f)
                logging.info(f"Loaded custom configuration from {self.config_path}")
                # Filter out comments/descriptions
                rules = {k: v for k, v in custom_rules.items() if not k.startswith('_') and isinstance(v, str)}
                return rules
            except json.JSONDecodeError as e:
                logging.error(f"Invalid config file: {e}. Using defaults.")
                return self.DEFAULT_RULES
        else:
            self.save_config(self.DEFAULT_RULES)
            return self.DEFAULT_RULES

    def save_config(self, rules: Dict[str, str]):
        import json
        with open(self.config_path, 'w') as f:
            json.dump(rules, f, indent=4)
        logging.info(f"Configuration saved to {self.config_path}")


class FileOrganizer(FileSystemEventHandler):
    """
    Event handler that processes file system events and organizes files
    based on their extensions.
    """

    def __init__(self, source_dir: Path, config: DaemonConfig):
        super().__init__()
        self.source_dir = Path(source_dir)
        self.config = config
        self.processing_files: Set[Path] = set()

    def on_created(self, event: FileSystemEvent):
        """Called when a file or directory is created."""
        if event.is_directory:
            return
        
        file_path = Path(event.src_path)
        
        # Avoid processing files in subdirectories (already organized)
        if file_path.parent != self.source_dir:
            return
        
        # Wait for file to be completely written
        if self._is_file_busy(file_path):
            logging.debug(f"File {file_path.name} is still being written, waiting...")
            time.sleep(2)
        
        self._organize_file(file_path)

    def on_modified(self, event: FileSystemEvent):
        """Called when a file is modified."""
        if event.is_directory:
            return
        
        file_path = Path(event.src_path)
        
        # Only process files in the root of source directory
        if file_path.parent != self.source_dir:
            return
        
        # If file exists and is not being processed, organize it
        if file_path.exists() and file_path not in self.processing_files:
            if not self._is_file_busy(file_path):
                self._organize_file(file_path)

    def _is_file_busy(self, file_path: Path) -> bool:
        """Check if a file is still being written to."""
        if not file_path.exists():
            return True
        
        try:
            size1 = file_path.stat().st_size
            time.sleep(0.5)
            size2 = file_path.stat().st_size
            return size1 != size2
        except (OSError, PermissionError):
            return True

    def _organize_file(self, file_path: Path):
        """Organize a file by moving it to the appropriate folder based on extension."""
        if file_path in self.processing_files:
            return
        self.processing_files.add(file_path)
        try:
            extension = file_path.suffix.lstrip('.').lower()
            if not extension:
                logging.warning(f"File {file_path.name} has no extension, skipping.")
                return

            # Determine target folder
            if extension in self.config.rules:
                relative_folder = self.config.rules[extension]
                target_dir = self.source_dir / relative_folder
            else:
                relative_folder = "Other"
                target_dir = self.source_dir / "Other"

            target_dir.mkdir(parents=True, exist_ok=True)
            target_path = target_dir / file_path.name

            # Handle naming collisions
            if target_path.exists():
                target_path = self._get_unique_filename(target_path)

            shutil.move(str(file_path), str(target_path))
            logging.info(f"Moved: {file_path.name} → {relative_folder}")
        except PermissionError:
            logging.error(f"Permission denied: Cannot move {file_path.name}")
        except FileNotFoundError:
            logging.debug(f"File {file_path.name} no longer exists")
        except Exception as e:
            logging.error(f"Error organizing {file_path.name}: {e}")
        finally:
            self.processing_files.discard(file_path)

    def _get_unique_filename(self, target_path: Path) -> Path:
        """Generate a unique filename by appending a number if file exists."""
        counter = 1
        stem = target_path.stem
        suffix = target_path.suffix
        parent = target_path.parent
        
        while target_path.exists():
            new_name = f"{stem} ({counter}){suffix}"
            target_path = parent / new_name
            counter += 1
        return target_path


class Daemon:
    """Main daemon class that sets up and runs the file monitoring service."""

    def __init__(self, source_dir: Optional[Path] = None, config_path: Optional[Path] = None):
        if source_dir:
            self.source_dir = Path(source_dir)
        else:
            self.source_dir = Path.home() / "Downloads"

        if not self.source_dir.exists():
            raise FileNotFoundError(f"Source directory does not exist: {self.source_dir}")

        self.config = DaemonConfig(config_path)
        self.event_handler = FileOrganizer(self.source_dir, self.config)
        self.observer = Observer()
        self._setup_logging()

    def _setup_logging(self):
        """Configure logging for the daemon"""
        log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        logging.basicConfig(
            level=logging.INFO,
            format=log_format,
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler(Path.home() / '.daemon.log')
            ]
        )

    def start(self):
        """Start the daemon"""
        logging.info("=" * 60)
        logging.info("Download Manager Daemon")
        logging.info("=" * 60)
        logging.info(f"Monitoring: {self.source_dir}")
        logging.info(f"Config: {self.config.config_path}")
        logging.info(f"Log file: {Path.home() / '.daemon.log'}")
        logging.info("Press Ctrl+C to stop")
        logging.info("=" * 60)

        # Schedule observer with event handler
        self.observer.schedule(self.event_handler, str(self.source_dir), recursive=False)
        self.observer.start()

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop()

    def stop(self):
        """Stop the daemon gracefully"""
        logging.info("Stopping daemon...")
        self.observer.stop()
        self.observer.join()
        logging.info("Daemon stopped successfully")

    def organize_existing_files(self):
        """Organize all existing files in the source directory immediately"""
        logging.info(f"Organizing existing files in {self.source_dir}...")
        for item in self.source_dir.iterdir():
            # Skip hidden files and directories
            if item.is_file() and not item.name.startswith('.'):
                self.event_handler._organize_file(item)


def main():
    """Main entry point for the daemon"""
    parser = argparse.ArgumentParser(
        description="Download Manager Daemon - Smart File Organizer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python daemon.py
  python daemon.py --source ~/Downloads
  python daemon.py --config my_rules.json
  python daemon.py --organize-existing
"""
    )
    parser.add_argument(
        '--source',
        type=Path,
        help='Source directory to monitor (default: ~/Downloads)'
    )
    parser.add_argument(
        '--config',
        type=Path,
        help='Path to custom configuration JSON file'
    )
    parser.add_argument(
        '--organize-existing',
        action='store_true',
        help='Organize existing files in the source directory on startup'
    )

    args = parser.parse_args()

    try:
        daemon = Daemon(source_dir=args.source, config_path=args.config)
        
        if args.organize_existing:
            daemon.organize_existing_files()
            
        daemon.start()
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
