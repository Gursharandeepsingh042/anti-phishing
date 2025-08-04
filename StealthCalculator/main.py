from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, FadeTransition
from kivy.core.window import Window
from calculator.screen import CalculatorScreen
from steganography.screen import SteganographyScreen

class StealthCalculatorApp(App):
    def build(self):
        # Configure window settings for mobile
        self.configure_window()
        
        # Create screen manager with transition
        sm = ScreenManager(transition=FadeTransition())
        
        # Load screens
        self.load_screens(sm)
        
        return sm
    
    def configure_window(self):
        """Set up mobile-friendly window configuration"""
        from kivy.config import Config
        Config.set('graphics', 'resizable', '0')  # Disable resizing for mobile
        Config.set('graphics', 'width', '360')    # Default width
        Config.set('graphics', 'height', '640')   # Default height
        
        # Set background color
        from kivy.core.window import Window
        Window.clearcolor = (1, 1, 1, 1)  # White background
    
    def load_screens(self, screen_manager):
        """Initialize and add all screens to the manager"""
        # Calculator Screen
        calc_screen = CalculatorScreen(name='calculator')
        screen_manager.add_widget(calc_screen)
        
        # Secret Steganography Screen
        secret_screen = SteganographyScreen(name='secret')
        screen_manager.add_widget(secret_screen)
        
        # Set default screen
        screen_manager.current = 'calculator'

    def on_pause(self):
        """Mobile-specific pause handler"""
        return True  # Required for Android

    def on_resume(self):
        """Mobile-specific resume handler"""
        pass

if __name__ == '__main__':
    # Set minimum window size for desktop testing
    from kivy.config import Config
    Config.set('graphics', 'minimum_width', '360')
    Config.set('graphics', 'minimum_height', '640')
    
    StealthCalculatorApp().run()