"""
Logging system for trading application

Provides thread-safe logging with both file persistence and in-memory storage.
All log entries are stored in memory for web dashboard display and also
persisted to disk for historical reference.

Classes:
    LogEntry: Represents a single timestamped log entry
    Logger: Thread-safe logger with dual output (file + memory)
"""

import threading
from datetime import datetime
from typing import List, Dict


class LogEntry:
    """
    Represents a single log entry with timestamp, level, and message.
    
    Attributes:
        timestamp (datetime): When this log entry was created
        level (str): Log level ('DEBUG', 'INFO', 'WARN', 'ERROR')
        message (str): The log message content
    """

    def __init__(self, timestamp: datetime, level: str, message: str):
        """
        Initialize log entry.
        
        Args:
            timestamp: datetime when entry was created
            level: Log level string
            message: The log message
        """
        self.timestamp = timestamp
        self.level = level
        self.message = message

    def to_dict(self) -> Dict:
        """
        Convert log entry to dictionary for JSON serialization.
        
        Returns:
            dict: Dictionary with 'timestamp' (ISO format), 'level', 'message'
        """
        return {
            'timestamp': self.timestamp.isoformat(),
            'level': self.level,
            'message': self.message
        }


class Logger:
    """
    Thread-safe logger with file and in-memory storage.
    
    Logs all messages to both a file (for persistence) and in-memory
    storage (for web dashboard display). Maintains max_entries limit
    to prevent unbounded memory growth. All methods are thread-safe
    using locks.
    
    Attributes:
        filename (str): Path to log file
        max_entries (int): Maximum number of entries to keep in memory
        entries (List[LogEntry]): In-memory log entries
        file: File handle for log file (can be None if file error)
    """

    def __init__(self, filename: str, max_entries: int = 1000):
        """
        Initialize logger.
        
        Args:
            filename: Path to log file (created if doesn't exist)
            max_entries: Maximum in-memory entries before rolling (default 1000)
        """
        self.filename = filename
        self.max_entries = max_entries
        self.entries: List[LogEntry] = []
        self.lock = threading.Lock()

        # Open file handle in append mode
        try:
            self.file = open(filename, 'a')
        except Exception as e:
            print(f"Warning: Could not open log file {filename}: {e}")
            self.file = None

    def _log(self, level: str, message: str):
        """
        Internal logging method - writes to both file and memory.
        
        Called by public methods (debug, info, warn, error). Thread-safe.
        
        Args:
            level: Log level string
            message: Log message
        """
        timestamp = datetime.now()
        entry = LogEntry(timestamp, level, message)

        with self.lock:
            # Add to in-memory storage
            self.entries.append(entry)
            # Remove oldest if exceeds max entries
            if len(self.entries) > self.max_entries:
                self.entries.pop(0)

            # Write to file with formatted timestamp
            if self.file:
                log_line = f"[{timestamp.strftime('%Y-%m-%d %H:%M:%S')}] [{level}] {message}\n"
                self.file.write(log_line)
                self.file.flush()

    def debug(self, message: str):
        """Log debug message (lowest priority)."""
        self._log("DEBUG", message)

    def info(self, message: str):
        """Log info message (standard information)."""
        self._log("INFO", message)

    def warn(self, message: str):
        """Log warning message (potential issues)."""
        self._log("WARN", message)

    def error(self, message: str):
        """Log error message (highest priority)."""
        self._log("ERROR", message)

    def get_entries(self) -> List[Dict]:
        """
        Get all log entries as list of dictionaries.
        
        Thread-safe. Used by web server to display logs in UI.
        
        Returns:
            List[dict]: List of log entries in chronological order
        """
        with self.lock:
            return [entry.to_dict() for entry in self.entries]

    def close(self):
        """Close the file handle and flush remaining data."""
        if self.file:
            self.file.close()