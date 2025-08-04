[app]

# Application title
title = SteganoSecret

# Package name (reverse domain format)
package.name = steganosecret
package.domain = org.crypto

# Source configuration
source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,txt,ttf
source.exclude_dirs = tests, bin, venv, docs

# Version
version = 1.0

# Requirements
requirements = 
    python3,
    kivy,
    pillow,
    numpy,
    opencv-python-headless,
    cryptography

# Orientation
orientation = portrait

# Android specific
[app:android]

# Permissions
android.permissions = 
    INTERNET,
    READ_EXTERNAL_STORAGE,
    WRITE_EXTERNAL_STORAGE,
    CAMERA

# Target API
android.api = 33
android.minapi = 21

# Architecture
android.archs = arm64-v8a, armeabi-v7a

# Presplash and icon (uncomment when you have these files)
#presplash.filename = %(source.dir)s/data/presplash.png
#icon.filename = %(source.dir)s/data/icon.png

# Build configuration
[buildozer]
log_level = 2
warn_on_root = 1