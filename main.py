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
from kivy.uix.image import Image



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
        self.juego_reiniciado = False  # Definimos la variable aquí
        self.puntaje = 0
        self.capitulo = 1
        self.indice_pregunta = 0
        # self.sonido_puntaje = SoundLoader.load(resource_find('sounds/aplausos.wav'))
        ruta_sonido = resource_find('sounds/aplausos.wav')
        print(f"Ruta encontrada: {ruta_sonido}")
        if ruta_sonido:
            self.sonido_puntaje = SoundLoader.load(ruta_sonido)
            if not self.sonido_puntaje:
                print("Error: No se pudo cargar el sonido.")
            else:
                #self.sonido_puntaje.play()
                print("Todo bien")  
        else:
            print("Error: No se encontró la ruta del sonido.")
            
    def cargar_progreso(self):
        """Carga el progreso guardado o inicia desde cero si no existe o el juego fue reiniciado."""
        if self.juego_reiniciado:
            self.inicializar_progreso()
            self.juego_reiniciado = False
        else:
            try:
                if store and store.exists('progreso'):
                    datos = store.get('progreso')
                    self.puntaje = datos.get('puntaje', 0)
                    self.capitulo = datos.get('capitulo', 1)
                    self.indice_pregunta = datos.get('indice_pregunta', 0)
                    print(f"Progreso cargado: {datos}")
                else:
                    self.inicializar_progreso()
            except Exception as e:
                print(f"Error al cargar progreso: {e}")
                self.inicializar_progreso()


    def inicializar_progreso(self):
        """Inicializa el progreso desde cero."""
        self.puntaje = 0
        self.capitulo = 1
        self.indice_pregunta = 0
        print("Progreso inicializado desde cero.")

    def guardar_progreso(self):
        store.put('progreso', puntaje=self.puntaje, capitulo=self.capitulo, indice_pregunta=self.indice_pregunta)

    def build(self):
        self.cargar_progreso()
        Builder.load_file('retoliterario.kv')
        
        try:
            with open('20MuyConocidos.json', 'r', encoding='utf-8') as f:
                self.libros = json.load(f)
                self.preguntas = self.generar_preguntas(self.libros)
        except Exception as e:
            print(f"Error cargando 20MuyConocidos.json: {e}")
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
            # Reiniciar los botones a su color y tamaño iniciales
            for btn_id in ['btn_opcion_1', 'btn_opcion_2', 'btn_opcion_3']:
                boton = self.root.ids[btn_id]
                boton.background_color = (1, 1, 1, 1)  # Color blanco por defecto
                boton.size = (boton.width, boton.height)  # Restablece el tamaño original    
            self.respuesta_correcta = pregunta_actual["correcta"]
        else:
            self.mostrar_juego_terminado()

    def cambiar_a_juego(self):
        self.root.current = 'juego'
        self.root.ids.label_capitulo.text = f'Capítulo {self.capitulo}'
        self.cargar_pregunta()

    def verificar_respuesta(self, button):
        #self.desactivar_botones()
        if button.text == self.respuesta_correcta:
            self.puntaje += 1
            self.guardar_progreso()
            self.mostrar_mensaje_correcto(button)

            if self.puntaje % 5 == 0:
                self.capitulo += 1
                self.guardar_progreso()
                self.animar_pase_de_pagina()
                #self.reproducir_sonido_puntaje()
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
            self.mostrar_juego_terminado()  # Llama directamente a mostrar_juego_terminado
        else:
            self.guardar_progreso()
            self.cargar_pregunta()
            #self.activar_botones()

    def mostrar_juego_terminado(self):
        layout = BoxLayout(orientation='vertical')
        layout.add_widget(Label(text=f'¡Felicidades, has terminado el juego!\nPuntaje final: {self.puntaje}\nTotal de capítulos: {self.capitulo}'))

        # Botones de opciones
        boton_reiniciar = Button(text='Reiniciar Juego')
        boton_salir = Button(text='Salir')
        
        # Acciones al presionar los botones
        #boton_reiniciar.bind(on_release=lambda x: (self.inicializar_progreso(), store.delete('progreso'), setattr(self, 'juego_reiniciado', True), popup.dismiss()))
        #boton_reiniciar.bind(on_release=lambda x: (self.inicializar_progreso(), self.cargar_pregunta(), self.cambiar_a_pantalla_inicio(), popup.dismiss()))
        boton_reiniciar.bind(on_release=lambda x: (self.reiniciar_juego(), popup.dismiss()))
        boton_salir.bind(on_release=lambda x: App.get_running_app().stop())
        boton_salir.bind(on_release=lambda x: App.get_running_app().stop())
        
        layout.add_widget(boton_reiniciar)
        layout.add_widget(boton_salir)

        popup = Popup(title='Juego Terminado', title_align='center', content=layout, size_hint=(None, None), size=(400, 300))
        popup.open()

    def actualizar_visualizacion_capitulo(self):
        """Actualiza la visualización del capítulo en la interfaz."""
        self.root.ids.label_capitulo.text = f'Capítulo {self.capitulo}'
       
    def reiniciar_juego(self):
        """Restablece el juego al estado inicial."""
        self.capitulo = 1
        self.indice_pregunta = 0
        self.puntaje = 0
        self.guardar_progreso()  # Guarda el progreso reiniciado
        self.cargar_pregunta()
        self.actualizar_visualizacion_capitulo()  # Asegura que el capítulo se muestre correctamente
        self.cambiar_a_pantalla_inicio()

    def cambiar_a_pantalla_inicio(self):
        # Cambia a la pantalla de inicio, asumiendo que la pantalla de inicio tiene el nombre 'inicio'
        self.root.current = 'presentacion'
        # Luego de un pequeño tiempo de espera, vuelve a cargar la pantalla de juego
        Clock.schedule_once(lambda dt: setattr(self.root, 'current', 'juego'), 0.2)

    def mostrar_puntaje(self):
        layout = BoxLayout(orientation='vertical')
        layout.add_widget(Label(text=f'Tu puntaje actual es: {self.puntaje}\n Estas en el capítulo {self.capitulo}'))

        imagen = Image(source='img/puntaje.png')
        layout.add_widget(imagen)

        popup = Popup(title='Puntaje',
                       content=layout,
                       title_align='center',
                       size_hint=(None, None), size=(300, 200))
        popup.open()

    def continuar_juego(self):
        popup = Popup(title='Instrucciones',title_align='center',
                    background_color=(0.9, 0.9, 0.9, 1),  # Gris claro
                    content=Label(text=f'Tu puntaje actual es: {self.puntaje}\n'
                    f'Estás en el capítulo {self.capitulo}\n'
                    f'Si tienes 5 preguntas correctas \navanzas de capítulo\n'
                    f'Si pierdes 10 veces seguidas \nretrocedes al capítulo anterior'),
                 size_hint=(None, None), size=(300, 200))
        popup.open()
    def salir_app(self):
        App.get_running_app().stop()

if __name__ == '__main__':
    RetoLiterario().run()
