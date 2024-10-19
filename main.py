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
from kivy.storage.jsonstore import JsonStore

store = JsonStore('progreso.json')  # Crear o abrir progreso.json

class RetoLiterario(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.puntaje = 0
        self.capitulo = 1
        self.sonido_puntaje = SoundLoader.load(resource_find('sounds/aplausos.wav'))

    def cargar_progreso(self):
        """Carga el progreso guardado, incluyendo puntaje, capítulo e índice de pregunta."""
        if store.exists('progreso'):
            datos = store.get('progreso')
            self.puntaje = datos.get('puntaje', 0)
            self.capitulo = datos.get('capitulo', 1)
            self.indice_pregunta = datos.get('indice_pregunta', 0)
            print(f"Progreso cargado: Puntaje={self.puntaje}, Capítulo={self.capitulo}, Índice={self.indice_pregunta}")
        else:
            # Valores iniciales si no hay progreso guardado
            self.puntaje = 0
            self.capitulo = 1
            self.indice_pregunta = 0
            print("No se encontró progreso guardado, iniciando desde cero.")

    def guardar_progreso(self):
        """Guarda el progreso actual, incluyendo puntaje, capítulo e índice de pregunta."""
        store.put('progreso', 
                  puntaje=self.puntaje, 
                  capitulo=self.capitulo, 
                  indice_pregunta=self.indice_pregunta)
        print(f"Progreso guardado: Puntaje={self.puntaje}, Capítulo={self.capitulo}, Índice={self.indice_pregunta}")

    def build(self):
        self.cargar_progreso()
        Builder.load_file('retoliterario.kv')
        
        try:
            with open('libros.json', 'r', encoding='utf-8') as f:
                self.libros = json.load(f)
                self.preguntas = self.generar_preguntas(self.libros)
        except Exception as e:
            print(f"Error cargando libros.json: {e}")
            self.libros = []

        self.cargar_pregunta()
        return self.root

    def generar_preguntas(self, libros):
        preguntas = []
        for libro in libros:
            autor_correcto = libro['autor']
            otros_autores = [l['autor'] for l in libros if l['autor'] != autor_correcto]
            opciones = sample(otros_autores, 2) + [autor_correcto]
            shuffle(opciones)

            pregunta = {
                "pregunta": f"¿Quién es el autor de:\n {libro['titulo']}?",
                "opciones": opciones,
                "correcta": autor_correcto
            }
            preguntas.append(pregunta)
        return preguntas

    def cargar_pregunta(self):
        if self.indice_pregunta < len(self.preguntas):
            pregunta_actual = self.preguntas[self.indice_pregunta]
            self.root.ids.pregunta_label.text = pregunta_actual["pregunta"]

            opciones = pregunta_actual["opciones"]
            shuffle(opciones)

            self.root.ids.btn_opcion_1.text = opciones[0]
            self.root.ids.btn_opcion_2.text = opciones[1]
            self.root.ids.btn_opcion_3.text = opciones[2]

            self.respuesta_correcta = pregunta_actual["correcta"]
        else:
            self.mostrar_juego_terminado()

    def cambiar_a_juego(self):
        self.root.current = 'juego'
        self.root.ids.label_capitulo.text = f'Capítulo {self.capitulo}'
        self.cargar_pregunta()

    def verificar_respuesta(self, button):
        self.desactivar_botones()
        if button.text == self.respuesta_correcta:
            self.puntaje += 1
            self.guardar_progreso()
            self.mostrar_mensaje_correcto(button)

            if self.puntaje % 3 == 0:
                self.capitulo += 1
                self.guardar_progreso()
                self.animar_pase_de_pagina()
                self.reproducir_sonido_puntaje()
        else:
            self.mostrar_mensaje_erroneo(button)
   

    def desactivar_botones(self):
        for btn_id in ['btn_opcion_1', 'btn_opcion_2', 'btn_opcion_3']:
            self.root.ids[btn_id].disabled = True

    def activar_botones(self):
        for btn_id in ['btn_opcion_1', 'btn_opcion_2', 'btn_opcion_3']:
            boton = self.root.ids[btn_id]  # Accedemos correctamente al botón
            boton.disabled = False  # Activamos el botón
            boton.background_color = (1, 1, 1, 1)  # Cambiamos el color de fondo


    def reproducir_sonido_puntaje(self):
        if self.sonido_puntaje:
            self.sonido_puntaje.play()

    def animar_pase_de_pagina(self):
        anim = Animation(opacity=0, duration=1) + Animation(opacity=1, duration=1)
        anim.start(self.root.ids.libro_abierto)
        self.root.ids.label_capitulo.text = f'Capítulo {self.capitulo}'

    def mostrar_mensaje_correcto(self, button):
        anim = Animation(size=(button.width * 1.2, button.height * 1.2), duration=0.2) + \
               Animation(size=(button.width, button.height), duration=0.2)
        anim.start(button)
        button.background_color = (0, 1, 0, 1)
        button.text = 'Correcto ✅'
        Clock.schedule_once(self.siguiente_reto, 2)

    def mostrar_mensaje_erroneo(self, button):
        button.background_color = (1, 0, 0, 1)
        button.text = 'Incorrecto ❌'
        for btn_id in ['btn_opcion_1', 'btn_opcion_2', 'btn_opcion_3']:
            boton = self.root.ids[btn_id]
            if boton.text == self.respuesta_correcta:
                boton.background_color = (0, 1, 0, 1)
                boton.text = f'{self.respuesta_correcta} ✅'
        Clock.schedule_once(self.siguiente_reto, 2)

    def siguiente_reto(self, dt):
        self.indice_pregunta += 1
        if self.indice_pregunta >= len(self.preguntas):
            self.indice_pregunta = 0
            self.capitulo += 1
            self.guardar_progreso()

        self.guardar_progreso()
        self.cargar_pregunta()
        self.activar_botones()

    def mostrar_juego_terminado(self):
        popup = Popup(title='Juego Terminado',
                      content=Label(text=f'¡Felicidades, has terminado el juego! \nTu puntaje final es: {self.puntaje}'),
                      size_hint=(None, None), size=(300, 200))
        popup.open()

    def mostrar_puntaje(self):
        popup = Popup(title='Puntaje',
                      content=Label(text=f'Tu puntaje actual es: {self.puntaje}\n Estas en el capítulo {self.capitulo}'),
                      size_hint=(None, None), size=(300, 200))
        popup.open()

    def continuar_juego(self):
        print("Continuando al siguiente nivel.")

    def salir_app(self):
        App.get_running_app().stop()

if __name__ == '__main__':
    RetoLiterario().run()
