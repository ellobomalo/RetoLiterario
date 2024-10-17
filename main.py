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


class RetoLiterario(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.puntaje = 0
        self.capitulo = 1
        self.sonido_puntaje = SoundLoader.load('sounds/nuevocapitulo.mp3')  # Carga del sonido

    def build(self):
        Builder.load_file('retoliterario.kv')

        # Inicializa las variables importantes
        #self.puntaje = 0
        self.preguntas = []  # Inicializa como una lista vacía por defecto

        # Cargar preguntas desde el archivo JSON con manejo de errores
        try:
            with open('libros.json', 'r', encoding='utf-8') as f:
                self.libros = json.load(f)
                # print("Archivo JSON cargado correctamente:", self.libros)  # Debug
                self.preguntas = self.generar_preguntas(self.libros)
        except Exception as e:
            print(f"Error cargando libros.json: {e}")
            # Aquí podrías optar por cargar un conjunto de preguntas por defecto o manejarlo de otra forma
            self.libros = []

        return self.root

    def generar_preguntas(self, libros):
        preguntas = []
        for libro in libros:
            autor_correcto = libro['autor']
            otros_autores = [l['autor']
                             for l in libros if l['autor'] != autor_correcto]
            opciones = sample(otros_autores, 2) + [autor_correcto]
            shuffle(opciones)  # Mezclar las opciones

            pregunta = {
                "pregunta": f"¿Quién es el autor de:\n {libro['titulo']}?",
                "opciones": opciones,
                "correcta": autor_correcto
            }
            preguntas.append(pregunta)
        return preguntas

    def cargar_pregunta(self):
        if self.preguntas:
            pregunta_actual = self.preguntas[0]
            self.root.ids.pregunta_label.text = pregunta_actual["pregunta"]
            opciones = pregunta_actual["opciones"]
            shuffle(opciones)
            self.root.ids.btn_opcion_1.text = opciones[0]
            self.root.ids.btn_opcion_2.text = opciones[1]
            self.root.ids.btn_opcion_3.text = opciones[2]

            for btn_id in ['btn_opcion_1', 'btn_opcion_2', 'btn_opcion_3']:
                boton = self.root.ids[btn_id]
                boton.background_color = (1, 1, 1, 1)
                boton.size = (boton.width, boton.height)

            self.respuesta_correcta = pregunta_actual["correcta"]
        else:
            self.mostrar_juego_terminado()

    def cambiar_a_juego(self):
        self.root.current = 'juego'
        self.cargar_pregunta()

    def verificar_respuesta(self, button):
        if button.text == self.respuesta_correcta:
            self.puntaje += 1
            self.mostrar_mensaje_correcto(button)

            if self.puntaje % 3 == 0:
                self.capitulo += 1
                self.animar_pase_de_pagina()
                self.reproducir_sonido_puntaje()  # Reproducir sonido

        else:
            self.mostrar_mensaje_erroneo(button)
    def reproducir_sonido_puntaje(self):
        if self.sonido_puntaje:
            self.sonido_puntaje.play()  # Reproducir sonido
            
    def animar_pase_de_pagina(self):
        anim = Animation(opacity=0, duration=1) + Animation(opacity=1, duration=1)
        anim.start(self.root.ids.libro_abierto)

        # Actualizar el número de capítulo
        self.root.ids.label_capitulo.text = f'Capítulo {self.capitulo}'

    def mostrar_mensaje_correcto(self, button):
        # Incrementar el puntaje en 10 por cada respuesta correcta
        #self.puntaje += 10

        anim = Animation(size=(button.width * 1.2, button.height * 1.2), duration=0.2) + \
            Animation(size=(button.width, button.height), duration=0.2)
        anim.start(button)
        button.background_color = (0, 1, 0, 1)  # Verde
        button.text = 'Correcto ✅'
        Clock.schedule_once(self.siguiente_reto, 2)

    def mostrar_mensaje_erroneo(self, button):
        button.background_color = (1, 0, 0, 1)  # Rojo
        button.text = 'Incorrecto ❌'
        for btn_id in ['btn_opcion_1', 'btn_opcion_2', 'btn_opcion_3']:
            boton = self.root.ids[btn_id]
            if boton.text == self.respuesta_correcta:
                boton.background_color = (0, 1, 0, 1)  # Verde
                boton.text = f'{self.respuesta_correcta} ✅'
        Clock.schedule_once(self.siguiente_reto, 2)

    def siguiente_reto(self, dt):
        if self.preguntas:
            self.preguntas.pop(0)
            if self.preguntas:
                self.cargar_pregunta()
            else:
                self.mostrar_juego_terminado()

    def mostrar_juego_terminado(self):
        popup = Popup(title='Juego Terminado',
                      content=Label(
                          text=f'¡Felicidades, has terminado el juego! \nTu puntaje final es: {self.puntaje}'),
                      size_hint=(None, None), size=(300, 200))
        popup.open()

    def mostrar_puntaje(self):
        # Crear un Popup para mostrar el puntaje actual
        popup = Popup(title='Puntaje Actual',
                      content=Label(
                          text=f'Tu puntaje actual es: {self.puntaje}'),
                      size_hint=(None, None), size=(300, 200))
        popup.open()

    def continuar_juego(self):
        print("Continuando al siguiente nivel.")

    def salir_app(self):
        App.get_running_app().stop()


if __name__ == '__main__':
    RetoLiterario().run()