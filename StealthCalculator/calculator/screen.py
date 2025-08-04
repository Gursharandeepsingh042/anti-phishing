from kivy.uix.screenmanager import Screen
from kivy.uix.button import Button 
from kivy.properties import StringProperty, NumericProperty
from kivy.clock import Clock
from kivy.config import Config
from kivy.lang import Builder
from kivy.metrics import dp
from plyer import vibrator
from calculator.logic import CalculatorLogic
from kivy.properties import ListProperty
import time

class CalculatorButton(Button):
    bg_color = ListProperty([1, 1, 1, 1])  # Default white background



Builder.load_file('calculator/calc.kv')

# Enable resizing for landscape/portrait
Config.set('graphics', 'resizable', '1')

class CalculatorScreen(Screen):
    display_text = StringProperty('0')
    button_font_size = NumericProperty(dp(30))
    combo_vibration_pattern = [0.05, 0.1, 0.05]  # Vibrate pattern when combo active
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.logic = CalculatorLogic()
        self.combo_buttons = {'+': False, '×': False}
        self.combo_timeout = None
        self.swipe_start = None

    def on_button_press(self, button):
        # Vibrate on press
        try:
            vibrator.vibrate(0.02)  # Short 20ms vibration
        except:
            pass
        
        result = self.logic.process_input(button)
        if result == "secret":
            self.reveal_secret()
        else:
            self.display_text = result

    def on_touch_down(self, touch):
        self.swipe_start = (touch.x, touch.y, time.time())
        
        for child in self.walk():
            if isinstance(child, Button) and child.collide_point(*touch.pos):
                if child.text in ['+', '×']:
                    self.combo_buttons[child.text] = True
                    self.check_combo_start()
                child.state = 'down'
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if self.swipe_start:
            dx = touch.x - self.swipe_start[0]
            if abs(dx) > dp(50):  # Minimum swipe distance
                if dx > 0:  # Right swipe
                    self.show_history()
                else:  # Left swipe
                    self.clear_history()
                self.swipe_start = None
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        for child in self.walk():
            if isinstance(child,Button) and child.collide_point(*touch.pos):
                if child.text in ['+', '×']:
                    self.combo_buttons[child.text] = False
                    self.cancel_combo_check()
                child.state = 'normal'
        self.swipe_start = None
        return super().on_touch_up(touch)

    def check_combo_start(self):
        if all(self.combo_buttons.values()) and not self.combo_timeout:
            # Start combo vibration pattern
            self.play_combo_vibration()
            
            self.combo_timeout = Clock.schedule_interval(
                self.check_combo_hold, 
                0.1  # Check every 100ms
            )

    def play_combo_vibration(self):
        try:
            vibrator.vibrate(self.combo_vibration_pattern)
        except:
            pass

    def check_combo_hold(self, dt):
        if all(self.combo_buttons.values()):
            if not hasattr(self, 'combo_start_time'):
                self.combo_start_time = time.time()
            elif time.time() - self.combo_start_time >= 3:  # 3 second hold
                self.reveal_secret()
        else:
            self.cancel_combo_check()

    def cancel_combo_check(self):
        if self.combo_timeout:
            self.combo_timeout.cancel()
            self.combo_timeout = None
        if hasattr(self, 'combo_start_time'):
            del self.combo_start_time

    def reveal_secret(self):
        # Long vibration for success
        try:
            vibrator.vibrate(0.3)
        except:
            pass
        
        self.cancel_combo_check()
        self.manager.current = 'secret'

    def show_history(self):
        # Add your history implementation
        try:
            vibrator.vibrate(0.05)
        except:
            pass
        print("Show history")

    def clear_history(self):
        # Add your history clear implementation
        try:
            vibrator.vibrate(0.05)
        except:
            pass
        print("Clear history")

    def on_leave(self):
        self.cancel_combo_check()