
from kivy.app import App
from kivy.lang import Builder
from kivy.core.audio import SoundLoader
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.uix.popup import Popup
from kivy.uix.label import Label
from random import shuffle, sample
from kivy.uix.screenmanager import ScreenManager, Screen
import json
from kivy.resources import resource_find
from kivy.utils import platform
from kivy.storage.jsonstore import JsonStore
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button

# Definimos la ruta del archivo progreso.json según la plataforma
if platform == 'android':
    from android.storage import app_storage_path
    ruta_progreso = f"{app_storage_path()}/progreso.json"
    store = JsonStore(ruta_progreso)
else:
    ruta_progreso = 'progreso.json'
    store = JsonStore(ruta_progreso)


class RetoLiterario(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.juego_reiniciado = False
        self.preguntas = []
        self.puntaje = 0
        self.errores = 0
        self.tomos = 5
        self.indice_pregunta = 0
        self.continuar = 0
        self.nombre_coleccion = ""
        self.puntaje_total = 0

    def cargar_sonido(self, nombre_archivo):
        ruta = resource_find(f'sounds/{nombre_archivo}')
        if ruta:
            sonido = SoundLoader.load(ruta)
            return sonido
        print(f"Error: No se pudo cargar el sonido {nombre_archivo}.")
        return None

    def build(self):
        print("Build: Inicializando aplicación y cargando sonidos...")
        Builder.load_file('retoliterario.kv')
        self.sonido_puntaje = self.cargar_sonido('aplausos.wav')
        self.sonido_correcto = self.cargar_sonido('bonus.wav')
        self.sonido_incorrecto = self.cargar_sonido('pedo.wav')
        self.sonido_presentacion = self.cargar_sonido('presentacion.wav')
        return self.root

    def on_start(self):
        print("on_start: Cargando el sonido de presentación...")
        Clock.schedule_once(self.reproducir_sonido_presentacion, 0.5)

    def guardar_progreso(self):
        clave_progreso = f'progreso_{self.nombre_coleccion}'
        store.put(
            clave_progreso,
            puntaje=self.puntaje,
            errores=self.errores,
            indice_pregunta=self.indice_pregunta,
            continuar=self.continuar,
            coleccion=self.nombre_coleccion,
            tomos=self.tomos
        )
        self.actualizar_puntaje_total()

    def cargar_progreso(self):
        clave_progreso = f'progreso_{self.nombre_coleccion}'
        if store.exists(clave_progreso):
            progreso = store.get(clave_progreso)
            self.puntaje = progreso.get('puntaje', 0)
            self.errores = progreso.get('errores', 0)
            self.indice_pregunta = progreso.get('indice_pregunta', 0)
            self.continuar = progreso.get('continuar', 0)
            self.tomos = progreso.get('tomos', 5)
        else:
            self.inicializar_progreso()
        self.actualizar_puntaje_total()

    def inicializar_progreso(self):
        self.puntaje = 0
        self.errores = 0
        self.indice_pregunta = 0
        self.continuar = 0

    def actualizar_puntaje_total(self):
        self.puntaje_total = sum(
            store.get(clave).get('puntaje', 0) for clave in store.keys()
        )

    def verificar_victoria(self):
        completadas = all(
            store.get(clave).get('continuar', 0) == store.get(
                clave).get('total_preguntas', 0)
            for clave in store.keys()
        )
        if completadas:
            self.mostrar_juego_terminado(ganador=True)

    def reiniciar_todo(self):
        print("Reiniciando todo el progreso...")
        for clave in store.keys():
            store.delete(clave)
        self.tomos = 5
        self.puntaje = 0
        self.errores = 0
        self.actualizar_tomos_visuales()
        self.actualizar_puntaje_total()
        self.cambiar_a_pantalla_inicio()

    def verificar_respuesta(self, button):
        if button.text == self.respuesta_correcta:
            self.sonido_correcto.play()
            self.puntaje += 1
            self.guardar_progreso()
            self.mostrar_mensaje_correcto(button)
            self.verificar_victoria()
        else:
            self.sonido_incorrecto.play()
            self.errores += 1
            if self.errores >= 5:
                self.errores = 0
                self.tomos -= 1
                self.actualizar_tomos_visuales()
                if self.tomos == 0:
                    self.reiniciar_todo()
            self.mostrar_mensaje_erroneo(button)

    def siguiente_reto(self, dt):
        self.indice_pregunta += 1
        self.continuar += 1
        if self.indice_pregunta >= len(self.preguntas):
            self.reproducir_sonido_puntaje()
            self.guardar_progreso()
            self.verificar_victoria()
        else:
            self.guardar_progreso()
            self.actualizar_progreso()
            self.cargar_pregunta()


def mostrar_juego_terminado(self, ganador=False):
    if ganador:
        mensaje = (
            "¡Felicidades, has completado todas las colecciones!\n\n"
            f"Puntaje final: {self.puntaje_total}\n"
        )
    else:
        mensaje = (
            "¡Has perdido!\n"
            "Se te han acabado los tomos.\n"
            "Inténtalo de nuevo."
        )
    layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
    label = Label(text=mensaje, halign='center', valign='middle')
    label.bind(size=label.setter('text_size'))
    layout.add_widget(label)

    boton_reiniciar = Button(
        text='Reiniciar Juego', on_release=lambda x: self.reiniciar_todo())
    boton_salir = Button(
        text='Salir', on_release=lambda x: App.get_running_app().stop())
    layout.add_widget(boton_reiniciar)
    layout.add_widget(boton_salir)

    popup = Popup(title='Juego Terminado',
                  content=layout, size_hint=(0.8, 0.6))
    popup.open()

    # El resto de tu código permanece sin cambios...


if __name__ == '__main__':
    RetoLiterario().run()
