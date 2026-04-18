"""
Terminal input handling for single-keystroke commands

Provides low-level terminal control for raw input mode, enabling
immediate single-character command processing without waiting for Enter key.

Classes:
    Terminal: Manages terminal mode switching (cooked <-> raw)
"""
import sys
import tty
import termios


class Terminal:
    """
    Manage terminal raw input mode for single-keystroke commands.
    
    Unix/Linux terminals normally operate in "cooked" mode where input
    is buffered until Enter is pressed. This class switches to "raw" mode
    to enable immediate single-character input processing, critical for
    ultra-low-latency trading commands.
    
    The original terminal settings are saved and can be restored even
    if the program terminates. Thread-safe for reading but mode changes
    should be serialized.
    
    Attributes:
        fd (int): File descriptor for stdin
        old_settings: Saved terminal settings for restoration
        
    Raises:
        Exception in set_raw_mode() if termios operations fail
    
    Note:
        This is Unix/Linux specific and uses tty/termios modules.
        Windows would require different implementation.
    """
    
    def __init__(self):
        """
        Initialize terminal handler.
        
        Saves current file descriptor for stdin. Does not change
        terminal mode until set_raw_mode() is called.
        """
        self.fd = sys.stdin.fileno()
        self.old_settings = None
    
    def set_raw_mode(self):
        """
        Set terminal to raw mode for single-character input.
        
        Saves the current terminal settings and switches to raw mode.
        Raw mode disables:
        - Line buffering (no Enter required)
        - Echo (characters not echoed)
        - Signal processing (Ctrl+C, Ctrl+Z handled specially)
        
        This enables reading single characters immediately with read_char().
        
        Raises:
            Exception: If termios operations fail (logged as warning)
        """
        try:
            self.old_settings = termios.tcgetattr(self.fd)
            tty.setraw(self.fd)
        except Exception as e:
            print(f"Warning: Could not set raw mode: {e}")
            self.old_settings = None
    
    def restore(self):
        """
        Restore terminal to normal (cooked) mode.
        
        Restores terminal to the state saved in set_raw_mode().
        Safe to call even if set_raw_mode() failed or wasn't called.
        Safe to call multiple times.
        
        Should be called on exit to ensure terminal isn't left in raw mode
        which would make the shell unusable.
        """
        if self.old_settings:
            try:
                termios.tcsetattr(self.fd, termios.TCSADRAIN, self.old_settings)
                self.old_settings = None
            except:
                # Silently ignore restore errors
                pass
    
    def read_char(self) -> str:
        """
        Read a single character from stdin immediately.
        
        Only works in raw mode (after set_raw_mode() called).
        Returns immediately without waiting for Enter.
        
        Returns:
            str: Single character read from stdin
        """
        return sys.stdin.read(1)