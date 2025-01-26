[app]
# (str) Title of your application
title = Reto Literario

# (str) Package name
package.name = retoliterario

# (str) Package domain
package.domain = org.test

# (str) Source code where the main.py live
source.dir = .

source.include_patterns = sounds/*.wav,fonts/*.ttf,*.json

# (str) Presplash screen used for loading the application
presplash.filename = img/splash_screen.png

# (str) Icon of the application
icon.filename = img/icono_app.png

# (str) Presplash color (for example: #ff0000)
#presplash.color = #FFFFFF

# (list) List of inclusions using pattern matching
source.include_files = Latinoamericana.json,Literatura_argentina.json,Literatura_universal.json,retoliterario.kv

# (list) List of directories to include (let empty to include all the directories)
source.include_dirs = sounds,fonts


# (list) Permissions
android.permissions = AUDIO, WRITE_INTERNAL_STORAGE, WRITE_EXTERNAL_STORAGE, READ_EXTERNAL_STORAGE

# (bool) Indicate if the application should be fullscreen or not
fullscreen = 1

# (str) Application versioning
version = 4.0

# (list) Application requirements
requirements = python3,kivy

# (list) Supported orientations
orientation = portrait

# Tamaño mínimo de SDK de Android
android.minapi = 21

# Deshabilitar logs de depuración para producción
log_level = 2

# (list) The Android architectures to build for
android.archs = arm64-v8a, armeabi-v7a

# (bool) Enable Android auto backup feature (Android API >=23)
android.allow_backup = True

# (str) The format used to package the app for debug mode
android.debug_artifact = apk

# (bool) Use ccache to speed up the build process (yes/no)
use_ccache = True
