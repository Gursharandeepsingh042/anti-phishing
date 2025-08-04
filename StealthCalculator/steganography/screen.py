import os
import time
import logging
from threading import Thread
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.progressbar import ProgressBar
from kivy.uix.scrollview import ScrollView
from kivy.uix.checkbox import CheckBox
from kivy.metrics import dp, sp
from kivy.lang import Builder
from steganography.logic import SteganographyLogic

# Handle Plyer imports with fallbacks
try:
    from plyer import filechooser, storagepath, camera
    CAMERA_AVAILABLE = True
except ImportError:
    logging.warning("Plyer not available, using fallbacks")
    CAMERA_AVAILABLE = False
    class DummyFileChooser:
        def open_file(self, *args, **kwargs): return None
    filechooser = DummyFileChooser()
    storagepath = type('', (), {
        'get_documents_dir': lambda: os.path.expanduser('~'),
        'get_pictures_dir': lambda: os.path.join(os.path.expanduser('~'), 'Pictures')
    })()
    camera = type('', (), {'take_picture': lambda *args, **kwargs: None})()

Builder.load_file('steganography/stegano.kv')

class MobileFileChooser(BoxLayout):
    def __init__(self, callback, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.spacing = dp(15)
        self.padding = dp(15)
        self.callback = callback
        self.temp_photo = None
        
        self.add_widget(Label(
            text='Choose Image Source',
            size_hint=(1, None),
            height=dp(30),
            font_size=sp(18)))
        
        self.file_option = BoxLayout(
            orientation='vertical',
            spacing=dp(15),
            padding=dp(20))
        
        self.file_option.add_widget(self.create_option("Gallery", self.choose_file))
        if CAMERA_AVAILABLE:
            self.file_option.add_widget(self.create_option("Camera", self.take_photo))
        self.add_widget(self.file_option)

    def create_option(self, text, callback):
        btn = Button(
            text=text,
            size_hint_y=None,
            height=dp(60),
            background_normal='',
            background_color=(0.2, 0.6, 0.8, 1),
            font_size=sp(16))
        btn.bind(on_release=callback)
        return btn

    def choose_file(self, instance=None):
        try:
            result = filechooser.open_file(
                title="Select Image",
                filters=[("Images", "*.png", "*.jpg", "*.jpeg")],
                multiple=False
            )
            if result:
                self.handle_selection(result)
        except Exception as e:
            self.show_error(f"File chooser error: {str(e)}")

    def take_photo(self, instance=None):
        if not CAMERA_AVAILABLE:
            self.show_error("Camera not available")
            return
            
        try:
            photos_dir = storagepath.get_pictures_dir()
            if not os.path.exists(photos_dir):
                os.makedirs(photos_dir)
                
            self.temp_photo = os.path.join(photos_dir, f"stegano_{int(time.time())}.jpg")
            camera.take_picture(
                filename=self.temp_photo,
                on_complete=lambda filename: self.handle_selection([filename])
            )
        except Exception as e:
            self.show_error(f"Camera error: {str(e)}")

    def handle_selection(self, selection):
        if selection and selection[0]:
            path = selection[0]
            if os.path.exists(path):
                self.callback(path)
            else:
                self.show_error("File not found")

    def show_error(self, message):
        Clock.schedule_once(lambda dt: self.parent.parent.show_error(message))

class SteganographyScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.logic = SteganographyLogic()
        self.current_popup = None
        self.temp_photo = None
        self.decoded_message = ""
        Window.bind(on_keyboard=self.handle_back_button)
        Window.softinput_mode = 'below_target'
        self.logger = logging.getLogger(__name__)
        logging.basicConfig(level=logging.DEBUG)

    def handle_back_button(self, window, key, *args):
        if key == 27:  # Android back button
            self.go_back()
            return True
        return False

    def show_file_chooser(self, mode):
        self.mode = mode
        content = MobileFileChooser(
            lambda path: self.process_file(path, mode),
            size_hint=(0.9, None),
            height=dp(200))
        
        self.current_popup = Popup(
            title='Select Image',
            content=content,
            size_hint=(0.9, None),
            height=dp(300),
            overlay_color=(0, 0, 0, 0.7))
        self.current_popup.open()

    def process_file(self, file_path, mode):
        self._dismiss_popup()
        
        if not os.path.exists(file_path):
            self.show_error("File not accessible")
            return
            
        file_size = os.path.getsize(file_path) / (1024 * 1024)
        if file_size > 5:
            self.show_error("Image too large (max 5MB)")
            return
            
        if mode == 'encode':
            self.show_message_input(file_path)
        else:
            self.show_password_dialog(file_path, decode=True)

    def show_message_input(self, file_path):
        content = BoxLayout(orientation='vertical', spacing=dp(15), padding=dp(20))
        
        scroll = ScrollView(size_hint=(1, 0.7))
        self.message_input = TextInput(
            multiline=True,
            size_hint_y=None,
            height=max(dp(200), Window.height * 0.4),
            padding=dp(15),
            font_size=sp(16),
            hint_text="Enter your secret message here...")
        scroll.add_widget(self.message_input)
        content.add_widget(scroll)
        
        btn = Button(
            text='Continue',
            size_hint=(1, None),
            height=dp(60),
            background_normal='',
            background_color=(0.2, 0.6, 0.8, 1))
        btn.bind(on_release=lambda _: self.show_password_dialog(file_path))
        content.add_widget(btn)
        
        self.current_popup = Popup(
            title='Enter Secret Message',
            content=content,
            size_hint=(0.95, 0.7),
            overlay_color=(0, 0, 0, 0.7))
        self.current_popup.open()

    def show_password_dialog(self, file_path, decode=False):
        self._dismiss_popup()
        
        content = BoxLayout(orientation='vertical', spacing=dp(15), padding=dp(20))
        
        pass_layout = BoxLayout(size_hint=(1, None), height=dp(60), spacing=dp(10))
        self.password_input = TextInput(
            password=True,
            size_hint=(0.7, 1),
            font_size=sp(16),
            multiline=False,
            padding=dp(15),
            hint_text="Enter password...")
        
        toggle_layout = BoxLayout(size_hint=(0.3, 1), spacing=dp(5))
        self.toggle_check = CheckBox(size_hint=(None, 1), width=dp(50))
        self.toggle_check.bind(active=self.toggle_password)
        toggle_layout.add_widget(Label(text="Show", font_size=sp(16)))
        toggle_layout.add_widget(self.toggle_check)
        
        pass_layout.add_widget(self.password_input)
        pass_layout.add_widget(toggle_layout)
        content.add_widget(pass_layout)
        
        btn_text = "Decode" if decode else "Encode"
        btn = Button(
            text=btn_text,
            size_hint=(1, None),
            height=dp(60),
            background_normal='',
            background_color=(0.2, 0.6, 0.8, 1))
        
        if decode:
            btn.bind(on_release=lambda _: self.start_decoding(file_path))
        else:
            btn.bind(on_release=lambda _: self.start_encoding(file_path))
        
        content.add_widget(btn)
        
        self.current_popup = Popup(
            title='Enter Password',
            content=content,
            size_hint=(0.9, None),
            height=dp(250),
            overlay_color=(0, 0, 0, 0.7))
        self.current_popup.open()

    def toggle_password(self, instance, value):
        self.password_input.password = not value

    def start_encoding(self, image_path):
        password = self.password_input.text
        
        if len(password) < 4:
            self.show_error("Password must be 4+ characters")
            return
            
        if not hasattr(self, 'message_input') or not self.message_input.text.strip():
            self.show_error("Please enter a message")
            return
                
        self._dismiss_popup()
        self.show_progress("Encoding message...")
        
        Thread(
            target=self._encode_thread, 
            args=(image_path, self.message_input.text, password), 
            daemon=True
        ).start()

    def start_decoding(self, image_path):
        password = self.password_input.text
        
        if len(password) < 4:
            self.show_error("Password must be 4+ characters")
            return
                
        self._dismiss_popup()
        self.show_progress("Decoding message...")
        
        # Clear previous decoded message
        self.ids.decoded_message_label.text = ""
        self.ids.decoded_message_label.color = (0.2, 0.2, 0.2, 1)  # Reset color
        
        Thread(
            target=self._decode_thread, 
            args=(image_path, password), 
            daemon=True
        ).start()

    def _encode_thread(self, image_path, message, password):
        try:
            output_dir = storagepath.get_documents_dir()
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)
                
            output_path = os.path.join(output_dir, f"encoded_{os.path.basename(image_path)}")
            
            def progress_callback(progress):
                Clock.schedule_once(lambda dt: self.update_progress(progress))
            
            result_path = self.logic.encode_message(
                image_path,
                message,
                password,
                output_path,
                progress_callback)
            
            Clock.schedule_once(
                lambda dt: self._show_success(
                    f"Message encoded successfully!\nSaved to: {os.path.basename(result_path)}",
                    result_path)
            )
        except Exception as e:
            self.logger.error(f"Encoding error: {str(e)}", exc_info=True)
            Clock.schedule_once(lambda dt: self.show_error(f"Encoding failed: {str(e)}"))
        finally:
            Clock.schedule_once(lambda dt: self._dismiss_popup())

    def _decode_thread(self, image_path, password):
        error_msg = None
        try:
            def progress_callback(progress):
                Clock.schedule_once(lambda dt: self.update_progress(progress))
            
            secret = self.logic.decode_message(image_path, password, progress_callback)
            
            destruct_msg = ""
            if hasattr(self, 'temp_photo') and image_path == self.temp_photo:
                Clock.schedule_once(
                    lambda dt: self.logic._schedule_destruction(image_path), 
                    600
                )
                destruct_msg = "\n\nNote: This image will self-destruct in 10 minutes."
            
            # Update UI with decoded message
            Clock.schedule_once(
                lambda dt: self._update_decoded_message(secret, destruct_msg)
            )
        except Exception as e:
            error_msg = str(e)
            if "Incorrect password" in error_msg:
                error_msg = "The password you entered is incorrect"
            elif "Corrupted message data" in error_msg:
                error_msg = "The image appears to be corrupted or modified"
            elif "No hidden data" in error_msg:
                error_msg = "No hidden message found in this image"
            else:
                error_msg = f"Decoding failed: {error_msg}"
        finally:
            Clock.schedule_once(lambda dt: self._dismiss_popup())
            if error_msg:
                Clock.schedule_once(lambda dt: self.show_error(error_msg))
                # Update UI with error
                Clock.schedule_once(
                    lambda dt: self._update_decoded_message("", error_msg)
                )

    def _update_decoded_message(self, message, note=""):
        """Update the decoded message area in the main UI"""
        decoded_label = self.ids.decoded_message_label
        
        if message:
            decoded_label.text = f"Decoded Message:\n\n{message}\n\n{note}"
            decoded_label.color = (0, 0.6, 0, 1)  # Green for success
        elif note:
            decoded_label.text = f"Error: {note}"
            decoded_label.color = (0.8, 0, 0, 1)   # Red for error
        else:
            decoded_label.text = "No message decoded yet"
            decoded_label.color = (0.2, 0.2, 0.2, 1)  # Gray

    def _show_success(self, message, output_path):
        self._dismiss_popup()
        
        content = BoxLayout(orientation='vertical', spacing=dp(15), padding=dp(20))
        
        scroll = ScrollView(size_hint=(1, 0.7))
        label = Label(
            text=message,
            color=(0, 0.7, 0, 1),
            size_hint_y=None,
            text_size=(Window.width * 0.8 - dp(40), None),
            font_size=sp(18))
        label.bind(texture_size=lambda lbl, size: setattr(lbl, 'height', size[1]))
        scroll.add_widget(label)
        content.add_widget(scroll)
        
        btn_layout = BoxLayout(size_hint=(1, None), height=dp(60), spacing=dp(10))
        
        btn_ok = Button(
            text='OK',
            background_normal='',
            background_color=(0.2, 0.6, 0.8, 1))
        btn_ok.bind(on_release=lambda _: self._dismiss_popup())
        btn_layout.add_widget(btn_ok)
        
        btn_share = Button(
            text='Share',
            background_normal='',
            background_color=(0.3, 0.8, 0.3, 1))
        btn_share.bind(on_release=lambda _: self.share_file(output_path))
        btn_layout.add_widget(btn_share)
        
        content.add_widget(btn_layout)
        
        self.current_popup = Popup(
            title="Success",
            content=content,
            size_hint=(0.9, 0.7),
            overlay_color=(0, 0, 0, 0.7),
            auto_dismiss=False)
        self.current_popup.open()

    def show_progress(self, message):
        content = BoxLayout(orientation='vertical', spacing=dp(15), padding=dp(20))
        content.add_widget(Label(
            text=message,
            size_hint=(1, None),
            height=dp(30),
            font_size=sp(16)))
        
        self.progress_bar = ProgressBar(max=100, size_hint=(1, None), height=dp(20))
        content.add_widget(self.progress_bar)
        
        self.current_popup = Popup(
            title="Working...",
            content=content,
            size_hint=(0.8, None),
            height=dp(180),
            overlay_color=(0, 0, 0, 0.7))
        self.current_popup.open()

    def update_progress(self, value):
        if hasattr(self, 'progress_bar'):
            self.progress_bar.value = value * 100

    def show_error(self, message):
        content = BoxLayout(orientation='vertical', spacing=dp(15), padding=dp(20))
        
        scroll = ScrollView(size_hint=(1, 0.7))
        label = Label(
            text=message,
            color=(0.8, 0, 0, 1),
            size_hint_y=None,
            text_size=(Window.width * 0.8 - dp(40), None),
            font_size=sp(18))
        label.bind(texture_size=lambda lbl, size: setattr(lbl, 'height', size[1]))
        scroll.add_widget(label)
        content.add_widget(scroll)
        
        btn = Button(
            text='OK',
            size_hint=(1, None),
            height=dp(60),
            background_normal='',
            background_color=(0.2, 0.6, 0.8, 1))
        btn.bind(on_release=lambda _: self._dismiss_popup())
        content.add_widget(btn)
        
        self.current_popup = Popup(
            title="Error",
            content=content,
            size_hint=(0.9, 0.7),
            overlay_color=(0, 0, 0, 0.7))
        self.current_popup.open()

    def share_file(self, file_path):
        try:
            if os.path.exists(file_path):
                # Implement platform-specific sharing here
                pass
            else:
                self.show_error("File not found for sharing")
        except Exception as e:
            self.show_error(f"Couldn't share file: {str(e)}")

    def _dismiss_popup(self):
        if self.current_popup:
            self.current_popup.dismiss()
            self.current_popup = None

    def go_back(self):
        self.manager.current = 'calculator'