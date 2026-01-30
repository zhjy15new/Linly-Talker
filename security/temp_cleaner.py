"""
Temp Cleaner
=============

Automatic cleanup of temporary files to prevent disk exhaustion.
"""

import os
import threading
import time
from pathlib import Path
from typing import List, Optional

from .interfaces import ITempCleaner
from .security_logger import get_security_logger


class TempCleaner(ITempCleaner):
    """
    Temporary file cleaner with background thread support.

    Features:
    - Configurable temp directory and file age
    - Background daemon thread for automatic cleanup
    - Graceful handling of in-use files
    - Thread-safe start/stop operations
    """

    def __init__(
        self,
        temp_dir: str = "temp",
        max_age_seconds: int = 3600,  # 1 hour
        interval_seconds: int = 1800,  # 30 minutes
        file_extensions: Optional[List[str]] = None,
        logger: Optional['SecurityLogger'] = None
    ):
        """
        Initialize TempCleaner.

        Args:
            temp_dir: Directory to clean
            max_age_seconds: Maximum file age before deletion
            interval_seconds: Cleanup interval for background thread
            file_extensions: Optional list of extensions to clean (e.g., ['.wav', '.mp4'])
                           If None, cleans all files
            logger: Optional SecurityLogger instance
        """
        self.temp_dir = Path(temp_dir)
        self.max_age = max_age_seconds
        self.interval = interval_seconds
        self.file_extensions = file_extensions
        self._logger = logger

        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

    @property
    def logger(self):
        """Lazy-load logger."""
        if self._logger is None:
            self._logger = get_security_logger()
        return self._logger

    def clean_once(self) -> int:
        """
        Execute a single cleanup pass.

        Returns:
            int: Number of files deleted
        """
        if not self.temp_dir.exists():
            return 0

        deleted = 0
        now = time.time()
        errors = []

        try:
            # Iterate over all files in temp directory
            for file_path in self.temp_dir.iterdir():
                if not file_path.is_file():
                    continue

                # Check file extension filter
                if self.file_extensions:
                    if file_path.suffix.lower() not in self.file_extensions:
                        continue

                # Check file age
                try:
                    mtime = file_path.stat().st_mtime
                    age = now - mtime

                    if age > self.max_age:
                        try:
                            file_path.unlink()
                            deleted += 1
                        except OSError as e:
                            # File might be in use
                            errors.append(f"{file_path.name}: {e}")
                except OSError:
                    # Could not stat file
                    continue

        except Exception as e:
            self.logger.log_error(f"Error during temp cleanup: {e}", e)

        # Log cleanup results
        if deleted > 0:
            self.logger.log_temp_cleaned(deleted, str(self.temp_dir))

        return deleted

    def start_background(self) -> None:
        """
        Start background cleanup thread.

        The thread runs as a daemon and will be automatically
        terminated when the main program exits.
        """
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return  # Already running

            self._stop_event.clear()
            self._thread = threading.Thread(
                target=self._background_loop,
                name="TempCleaner",
                daemon=True
            )
            self._thread.start()

    def stop(self) -> None:
        """
        Stop background cleanup thread.

        Waits for the thread to finish its current iteration.
        """
        with self._lock:
            if self._thread is None:
                return

            self._stop_event.set()

            if self._thread.is_alive():
                self._thread.join(timeout=5.0)

            self._thread = None

    def is_running(self) -> bool:
        """
        Check if background cleanup is running.

        Returns:
            bool: True if background thread is active
        """
        with self._lock:
            return self._thread is not None and self._thread.is_alive()

    def _background_loop(self) -> None:
        """Background thread main loop."""
        # Initial cleanup on start
        self.clean_once()

        while not self._stop_event.is_set():
            # Wait for interval or stop signal
            self._stop_event.wait(self.interval)

            if not self._stop_event.is_set():
                self.clean_once()

    def get_temp_files(self) -> List[Path]:
        """
        Get list of files in temp directory.

        Returns:
            List[Path]: List of file paths
        """
        if not self.temp_dir.exists():
            return []

        files = []
        for file_path in self.temp_dir.iterdir():
            if file_path.is_file():
                if self.file_extensions:
                    if file_path.suffix.lower() in self.file_extensions:
                        files.append(file_path)
                else:
                    files.append(file_path)

        return files

    def get_stats(self) -> dict:
        """
        Get statistics about temp directory.

        Returns:
            dict: Stats including file count, total size, oldest file age
        """
        files = self.get_temp_files()

        if not files:
            return {
                'file_count': 0,
                'total_size_mb': 0.0,
                'oldest_age_seconds': 0,
            }

        now = time.time()
        total_size = 0
        oldest_age = 0

        for f in files:
            try:
                stat = f.stat()
                total_size += stat.st_size
                age = now - stat.st_mtime
                oldest_age = max(oldest_age, age)
            except OSError:
                continue

        return {
            'file_count': len(files),
            'total_size_mb': total_size / (1024 * 1024),
            'oldest_age_seconds': int(oldest_age),
        }
