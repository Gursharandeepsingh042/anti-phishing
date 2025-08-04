from PIL import Image, ImageFile
import numpy as np
import os
import time
import logging
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from Crypto.Random import get_random_bytes
import hashlib
import binascii

ImageFile.LOAD_TRUNCATED_IMAGES = True

class SteganographyLogic:
    def __init__(self):
        self.AES_BLOCK_SIZE = 16
        self.DELIMITER = b'%%STEG_END%%'
        self.DESTRUCTION_TIME = 600
        self.temp_files = []
        self.logger = logging.getLogger(__name__)

    def _validate_image(self, image_path):
        try:
            with Image.open(image_path) as img:
                img.verify()
            
            img = Image.open(image_path)
            if img.format not in ('PNG', 'JPEG'):
                raise ValueError(f"Unsupported format: {img.format}")
            
            if img.mode != 'RGB':
                img = img.convert('RGB')
                
            return img
            
        except Exception as e:
            raise ValueError(f"Invalid image: {str(e)}")

    def encode_message(self, image_path, message, password=None, output_path=None, progress_callback=None):
        try:
            if progress_callback:
                progress_callback(0.0)
                
            if not message or not isinstance(message, str):
                raise ValueError("Message must be a non-empty string")
                
            img = self._validate_image(image_path)
            pixels = np.array(img)
            
            if progress_callback:
                progress_callback(0.1)
                
            message_bytes = message.encode('utf-8')
            if password:
                if len(password) < 4:
                    raise ValueError("Password must be at least 4 characters")
                message_bytes = self._encrypt_aes(message_bytes, password)
                
            binary_data = self._bytes_to_binary(message_bytes + self.DELIMITER)
            self._check_capacity(pixels, binary_data)
            
            if progress_callback:
                progress_callback(0.3)
                
            encoded_pixels = self._encode_lsb(pixels, binary_data)
            
            if progress_callback:
                progress_callback(0.8)
                
            if not output_path:
                output_path = os.path.join(
                    os.path.dirname(image_path),
                    f"encoded_{os.path.basename(image_path)}"
                )
                
            self._save_as_png(encoded_pixels, output_path)
            
            if progress_callback:
                progress_callback(1.0)
                
            return output_path
            
        except Exception as e:
            if progress_callback:
                progress_callback(-1)
            self.logger.error(f"Encoding failed: {str(e)}", exc_info=True)
            raise

    def decode_message(self, image_path, password=None, progress_callback=None):
        try:
            if progress_callback:
                progress_callback(0.0)
            
            img = self._validate_image(image_path)
            pixels = np.array(img)
            
            if progress_callback:
                progress_callback(0.2)
            
            binary_data = self._decode_lsb(pixels)
            if not binary_data:
                raise ValueError("No hidden data found in image")
                
            message_bytes = self._binary_to_bytes(binary_data)
            
            if progress_callback:
                progress_callback(0.5)
            
            delimiter_pos = message_bytes.find(self.DELIMITER)
            if delimiter_pos == -1:
                raise ValueError("No message delimiter found")
                
            message_bytes = message_bytes[:delimiter_pos]
            
            if password:
                try:
                    message_bytes = self._decrypt_aes(message_bytes, password)
                except (ValueError, binascii.Error) as e:
                    if "Invalid" in str(e) or "Padding" in str(e):
                        raise ValueError("Incorrect password")
                    raise ValueError("Corrupted message data")
            
            if progress_callback:
                progress_callback(1.0)
            
            try:
                return message_bytes.decode('utf-8')
            except UnicodeDecodeError:
                return message_bytes.decode('utf-8', errors='replace')
                
        except Exception as e:
            if progress_callback:
                progress_callback(-1)
            self.logger.error(f"Decoding failed: {str(e)}", exc_info=True)
            raise ValueError(f"Could not extract message: {str(e)}")
        finally:
            if 'img' in locals():
                img.close()

    def _decode_lsb(self, pixels):
        binary_str = []
        height, width, _ = pixels.shape
        
        # Read length (first 32 bits)
        length_bits = []
        for i in range(32):
            row = i // (width * 3)
            col = (i % (width * 3)) // 3
            channel = (i % (width * 3)) % 3
            length_bits.append(str(pixels[row, col, channel] & 1))
        
        try:
            message_length = int(''.join(length_bits), 2) * 8
        except:
            return None
            
        # Read message data
        total_bits = 32 + message_length
        for i in range(32, min(total_bits, height * width * 3)):
            row = i // (width * 3)
            col = (i % (width * 3)) // 3
            channel = (i % (width * 3)) % 3
            binary_str.append(str(pixels[row, col, channel] & 1))
        
        return ''.join(binary_str)

    def _encode_lsb(self, pixels, binary_data):
        pixels = pixels.copy()
        binary_length = len(binary_data)
        
        # Encode length
        length_bytes = binary_length.to_bytes(4, 'big')
        length_bits = self._bytes_to_binary(length_bytes)
        
        for i in range(32):
            row = i // (pixels.shape[1] * 3)
            col = (i % (pixels.shape[1] * 3)) // 3
            channel = (i % (pixels.shape[1] * 3)) % 3
            pixels[row, col, channel] = (pixels[row, col, channel] & 0xFE) | int(length_bits[i])
        
        # Encode message
        for i in range(32, 32 + binary_length):
            row = i // (pixels.shape[1] * 3)
            col = (i % (pixels.shape[1] * 3)) // 3
            channel = (i % (pixels.shape[1] * 3)) % 3
            if (i - 32) < len(binary_data):
                pixels[row, col, channel] = (pixels[row, col, channel] & 0xFE) | int(binary_data[i - 32])
        
        return pixels

    def _save_as_png(self, pixels, output_path):
        try:
            img = Image.fromarray(pixels)
            if not output_path.lower().endswith('.png'):
                output_path = os.path.splitext(output_path)[0] + '.png'
            img.save(output_path, format='PNG', optimize=True)
            return True
        except Exception as e:
            raise ValueError(f"Failed to save PNG: {str(e)}")
        finally:
            if 'img' in locals():
                img.close()

    def _encrypt_aes(self, data, password):
        key = self._derive_key(password)
        iv = get_random_bytes(AES.block_size)
        cipher = AES.new(key, AES.MODE_CBC, iv)
        ct_bytes = cipher.encrypt(pad(data, AES.block_size))
        return iv + ct_bytes

    def _decrypt_aes(self, data, password):
        try:
            if len(data) < AES.block_size * 2:
                raise ValueError("Data too short for decryption")
                
            key = self._derive_key(password)
            iv = data[:AES.block_size]
            cipher = AES.new(key, AES.MODE_CBC, iv=iv)
            return unpad(cipher.decrypt(data[AES.block_size:]), AES.block_size)
        except (ValueError, binascii.Error) as e:
            if "Padding" in str(e) or "Invalid" in str(e):
                raise ValueError("Incorrect password")
            raise ValueError("Corrupted data")
        except Exception as e:
            self.logger.error(f"Decryption error: {str(e)}", exc_info=True)
            raise ValueError("Decryption failed")

    def _derive_key(self, password):
        salt = b'fixed_salt_'
        return hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt,
            100000,
            dklen=32
        )

    def _check_capacity(self, pixels, binary_data):
        required_bits = len(binary_data) + 32
        available_bits = pixels.shape[0] * pixels.shape[1] * 3
        if required_bits > available_bits:
            raise ValueError(f"Message too large. Max capacity: {(available_bits-32)//8} bytes")

    def _bytes_to_binary(self, data):
        return ''.join(format(byte, '08b') for byte in data)

    def _binary_to_bytes(self, binary_str):
        chunks = [binary_str[i:i+8] for i in range(0, len(binary_str), 8)]
        return bytes(int(chunk, 2) for chunk in chunks if len(chunk) == 8)

    def _schedule_destruction(self, file_path):
        self.temp_files.append((file_path, time.time() + self.DESTRUCTION_TIME))

    def cleanup(self):
        current_time = time.time()
        for path, destruction_time in self.temp_files[:]:
            if destruction_time <= current_time and os.path.exists(path):
                try:
                    os.remove(path)
                    self.temp_files.remove((path, destruction_time))
                except:
                    pass