"""
Terminal handling for raw input mode
"""
import sys
import tty
import termios


class Terminal:
    """Handle terminal raw input mode"""
    
    def __init__(self):
        self.fd = sys.stdin.fileno()
        self.old_settings = None
    
    def set_raw_mode(self):
        """Set terminal to raw mode"""
        try:
            self.old_settings = termios.tcgetattr(self.fd)
            tty.setraw(self.fd)
        except Exception as e:
            print(f"Warning: Could not set raw mode: {e}")
            self.old_settings = None
    
    def restore(self):
        """Restore terminal to normal mode"""
        if self.old_settings:
            try:
                termios.tcsetattr(self.fd, termios.TCSADRAIN, self.old_settings)
                self.old_settings = None
            except:
                pass
    
    def read_char(self):
        """Read a single character"""
        return sys.stdin.read(1)