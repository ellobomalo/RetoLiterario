[app]
# (str) Title of your application
title = Reto Literario

# (str) Package name
package.name = retoliterario

# (str) Package domain
package.domain = org.test

# (str) Source code where the main.py live
source.dir = .

presplash.filename = img/splash_screen.png

icon.filename = img/icono_app.png


# (list) Source files to include (let empty to include all the files)
source.include_exts = py,png,jpg,kv,atlas,json,wav,mp3  # Añadimos wav y mp3
source.include_files = Literatura_universal.json, Latinoamericana.json, Planeta.json, # Si tienes más archivos específicos, inclúyelos aquí
source.include_dirs = sounds

# (list) Permissions
android.permissions = AUDIO, WRITE_INTERNAL_STORAGE, WRITE_EXTERNAL_STORAGE, READ_EXTERNAL_STORAGE



# (str) Application versioning
version = 3.1

# (list) Application requirements
requirements = python3,kivy

# (list) Supported orientations
orientation = portrait

# (bool) Es 1 para no mostrar la hora ni el menu de abajo con 0 se muestra
fullscreen = 1

# (list) The Android architectures to build for
android.archs = arm64-v8a, armeabi-v7a

# (bool) Enable Android auto backup feature (Android API >=23)
android.allow_backup = True

# (str) The format used to package the app for debug mode
android.debug_artifact = apk
