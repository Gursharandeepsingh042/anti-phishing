import time
from kivy.clock import Clock

class CalculatorLogic:
    def __init__(self):
        self.reset_calculator()
        self.combo_buttons = {'+': False, '×': False}
        self.combo_timeout = None

    def reset_calculator(self):
        """Reset all calculator state"""
        self.current_input = '0'
        self.previous_input = ''
        self.operation = None
        self.reset_next_input = False
        self.memory = 0

    def process_input(self, button):
        """Process calculator button presses"""
        # Check for secret combo first
        if button in ('+', '×'):
            self._handle_combo_button(button)
            if self._check_combo():
                return "secret"

        # Handle calculator operations
        if button == 'AC':
            self.reset_calculator()
        elif button == '⌫':
            self._backspace()
        elif button == '%':
            self._percentage()
        elif button in ('÷', '×', '-', '+'):
            self._handle_operation(button)
        elif button == '=':
            self._calculate()
        elif button == '.':
            self._add_decimal()
        elif button.isdigit():
            self._handle_digit(button)
        
        return self.current_input

    def _handle_combo_button(self, button):
        """Track combo button states"""
        self.combo_buttons[button] = True
        if not self.combo_timeout:
            self.combo_timeout = Clock.schedule_once(
                self._reset_combo_buttons, 
                5  # 5 second combo timeout
            )

    def _reset_combo_buttons(self, *args):
        """Reset combo tracking"""
        self.combo_buttons = {'+': False, '×': False}
        self.combo_timeout = None

    def _check_combo(self):
        """Check if combo conditions are met"""
        return all(self.combo_buttons.values())

    def _backspace(self):
        """Handle backspace operation"""
        if len(self.current_input) > 1:
            self.current_input = self.current_input[:-1]
        else:
            self.current_input = '0'
        self.reset_next_input = False

    def _percentage(self):
        """Convert current value to percentage"""
        try:
            value = float(self.current_input) / 100
            self.current_input = self._format_result(value)
            self.reset_next_input = True
        except:
            self.current_input = 'Error'

    def _handle_digit(self, digit):
        """Handle digit input"""
        if self.current_input == '0' or self.reset_next_input:
            self.current_input = digit
            self.reset_next_input = False
        else:
            self.current_input += digit

    def _add_decimal(self):
        """Add decimal point if appropriate"""
        if self.reset_next_input:
            self.current_input = '0.'
            self.reset_next_input = False
        elif '.' not in self.current_input:
            self.current_input += '.'

    def _handle_operation(self, operation):
        """Prepare for a new operation"""
        if self.operation and not self.reset_next_input:
            self._calculate()
        self.previous_input = self.current_input
        self.operation = operation
        self.reset_next_input = True

    def _calculate(self):
        """Perform the calculation"""
        try:
            a = float(self.previous_input)
            b = float(self.current_input)
            
            if self.operation == '+':
                result = a + b
            elif self.operation == '-':
                result = a - b
            elif self.operation == '×':
                result = a * b
            elif self.operation == '÷':
                result = a / b if b != 0 else float('inf')
            
            self.current_input = self._format_result(result)
            self.reset_next_input = True
            
        except:
            self.current_input = 'Error'
        finally:
            self.operation = None

    def _format_result(self, value):
        """Format numeric results nicely"""
        if isinstance(value, float):
            if value.is_integer():
                return str(int(value))
            return str(value)
        return str(value)