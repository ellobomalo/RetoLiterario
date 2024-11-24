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
        self.preguntas = []  # Inicializar como lista vacía
        self.puntaje = 0
        self.errores = 0
        self.capitulo = 1
        self.indice_pregunta = 0
        self.continuar = 0
        self.nombre_coleccion = ""  # Inicializamos como cadena vacía

        # Cargamos el sonido de puntaje
        ruta_sonido_puntaje = resource_find('sounds/aplausos.wav')
        if ruta_sonido_puntaje:
            self.sonido_puntaje = SoundLoader.load(ruta_sonido_puntaje)
            if not self.sonido_puntaje:
                print("Error: No se pudo cargar el sonido aplausos.wav.")
        else:
            self.sonido_puntaje = None
            print("Error: No se encontró la ruta del sonido aplausos.wav.")

        # Cargamos los sonidos correcto e incorrecto
        self.sonido_correcto = SoundLoader.load(
            resource_find('sounds/bien.wav'))
        if not self.sonido_correcto:
            print("Error: No se pudo cargar el sonido bien.wav.")

        self.sonido_incorrecto = SoundLoader.load(
            resource_find('sounds/mal.wav'))
        if not self.sonido_incorrecto:
            print("Error: No se pudo cargar el sonido mal.wav.")

    def build(self):
        print("Build: Inicializando aplicación...")
        # self.cargar_progreso()
        Builder.load_file('retoliterario.kv')
        # Variable para almacenar el nombre del archivo JSON seleccionado
        # Valor predeterminado por si el usuario no selecciona uno
        # self.nombre_json = 'MuyConocidos.json'
        # Carga el JSON por primera vez
        # self.cargar_libros()
        return self.root

    def reproducir_sonido_correcto(self):
        if self.sonido_correcto:
            self.sonido_correcto.play()
        else:
            sprint("Error: Sonido correcto no cargado.")

    def reproducir_sonido_incorrecto(self):
        if self.sonido_incorrecto:
            self.sonido_incorrecto.play()
        else:
            print("Error: Sonido incorrecto no cargado.")

    def cargar_progreso(self):
        # Clave específica por colección
        clave_progreso = f'progreso_{self.nombre_coleccion}'
        if self.juego_reiniciado:
            self.inicializar_progreso()  # Reinicia todo el progreso
            self.juego_reiniciado = False
        else:
            try:
                # Verifica si hay progreso guardado
                if store and store.exists(clave_progreso):
                    datos = store.get(clave_progreso)
                    self.puntaje = datos.get('puntaje', 0)
                    self.errores = datos.get('errores', 0)
                    self.capitulo = datos.get('capitulo', 1)
                    self.indice_pregunta = datos.get('indice_pregunta', 0)
                    self.continuar = datos.get('continuar', 0)
                    print(
                        f"Progreso cargado para la colección {self.nombre_coleccion}: {datos}"
                    )
                else:
                    self.inicializar_progreso()
            except Exception as e:
                print(f"Error al cargar progreso: {e}")
                self.inicializar_progreso()

            self.cargar_pregunta()  # Actualiza la interfaz con la pregunta actual

    def inicializar_progreso(self):
        """Inicializa el progreso desde cero."""
        self.puntaje = 0
        self.errores = 0
        self.capitulo = 1
        self.indice_pregunta = 0
        self.continuar = 0
        print("Progreso inicializado desde cero.")

    def guardar_progreso(self):
        # Clave específica por colección
        clave_progreso = f'progreso_{self.nombre_coleccion}'
        store.put(
            clave_progreso,
            puntaje=self.puntaje,
            errores=self.errores,
            capitulo=self.capitulo,
            indice_pregunta=self.indice_pregunta,
            continuar=self.continuar,
            coleccion=self.nombre_coleccion
        )  # Guarda el nombre de la colección actual
        print(f"Progreso guardado para la colección {self.nombre_coleccion}")

    def seleccionar_json(self, nombre_json):
        """
        Actualiza la colección JSON seleccionada por el usuario y gestiona el progreso.
        Si existe progreso guardado para la colección, se carga automáticamente.
        """
        # Actualiza los atributos relacionados con la colección
        self.nombre_json = nombre_json
        self.nombre_coleccion = nombre_json.replace(".json", "")
        print(f"Seleccionada la colección: {self.nombre_coleccion}")

        # Carga las preguntas desde el archivo JSON
        self.cargar_libros()

        # Genera la clave específica para la colección
        clave_progreso = f'progreso_{self.nombre_coleccion}'

        # Verifica si existe progreso guardado para la colección seleccionada
        if store.exists(clave_progreso):
            progreso = store.get(clave_progreso)
            self.puntaje = progreso.get('puntaje', 0)
            self.errores = progreso.get('errores', 0)
            self.capitulo = progreso.get('capitulo', 1)
            self.indice_pregunta = progreso.get('indice_pregunta', 0)
            self.continuar = progreso.get('continuar', 0)
            print(f"Progreso cargado: {progreso}")
        else:
            # Si no hay progreso guardado, inicializa los valores
            self.inicializar_progreso()
            print("No se encontró progreso guardado. Inicializando desde cero.")

        # Actualiza la interfaz del juego y muestra la pregunta correspondiente
        self.actualizar_progreso()
        self.cargar_pregunta()

    def cargar_libros(self):
        try:
            print(f"Cargando libros desde {self.nombre_json}")
            with open(self.nombre_json, 'r', encoding='utf-8') as f:
                self.libros = json.load(f)
                self.preguntas = self.generar_preguntas(self.libros)
                self.total_preguntas = len(self.preguntas)
                print(f"Total de preguntas generadas: {self.total_preguntas}")
                print(f"Que dice la colección: {self.nombre_json}")

                # Actualizar el progreso en la interfaz
                self.actualizar_progreso()

                print(
                    f"Esto muestra el juego: {self.nombre_coleccion} ({self.continuar}/{self.total_preguntas})"
                )

            # Verifica si hay preguntas cargadas
            self.cargar_pregunta()
        except FileNotFoundError:
            print(f"El archivo {self.nombre_json} no fue encontrado.")
        except json.JSONDecodeError:
            print(f"El archivo {self.nombre_json} no contiene un JSON válido.")
        except Exception as e:
            print(f"Error al cargar los libros: {e}")

    def actualizar_progreso(self):
        # Actualiza el Label con el progreso actual
        self.root.ids.nombre_json.text = f'{self.nombre_coleccion} ({self.continuar}/{self.total_preguntas})'

    def generar_preguntas(self, libros):
        preguntas = []
        for libro in libros:
            autor_correcto = libro['autor']
            otros_autores = [l['autor']
                             for l in libros if l['autor'] != autor_correcto]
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
        print(f"Indice actual: {self.indice_pregunta}")
        print(f"Total preguntas disponibles: {len(self.preguntas)}")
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
                # Color blanco por defecto
                boton.background_color = (1, 1, 1, 1)
                # Restablece el tamaño original
                boton.size = (boton.width, boton.height)
            self.respuesta_correcta = pregunta_actual["correcta"]
        else:
            self.mostrar_juego_terminado()

    def cambiar_a_juego(self):
        self.root.current = 'juego'
        self.root.ids.label_capitulo.text = f'Capítulo {self.capitulo}'
        # Elimina la extensión .json del nombre
        # self.nombre_coleccion = self.nombre_json.split(".json")[0]
        # self.root.ids.nombre_json.text = f"Preguntas: {nombre_sin_extension}"
        self.cargar_pregunta()

    def verificar_respuesta(self, button):
        # self.desactivar_botones()
        if button.text == self.respuesta_correcta:
            self.sonido_correcto.play()
            self.puntaje += 1
            self.guardar_progreso()
            self.mostrar_mensaje_correcto(button)

            if self.puntaje % 5 == 0:
                self.capitulo += 1
                self.guardar_progreso()
                self.animar_pase_de_pagina()
        else:
            self.sonido_incorrecto.play()
            self.errores += 1
            self.mostrar_mensaje_erroneo(button)

    def desactivar_botones(self):
        for btn_id in ['btn_opcion_1', 'btn_opcion_2', 'btn_opcion_3']:
            self.root.ids[btn_id].disabled = True

    def activar_botones(self):
        for btn_id in ['btn_opcion_1', 'btn_opcion_2', 'btn_opcion_3']:
            boton = self.root.ids[btn_id]  # Accedemos correctamente al botón
            boton.disabled = False  # Activamos el botón
            # Cambiamos el color de fondo
            boton.background_color = (1, 1, 1, 1)

    def reproducir_sonido_puntaje(self):
        if self.sonido_puntaje:
            self.sonido_puntaje.play()

    def animar_pase_de_pagina(self):
        anim = Animation(opacity=0, duration=1) + \
            Animation(opacity=1, duration=1)
        anim.start(self.root.ids.libro_abierto)
        self.root.ids.label_capitulo.text = f'Capítulo {self.capitulo}'

    def mostrar_mensaje_correcto(self, button):
        anim = Animation(size=(button.width * 1.2,
                               button.height * 1.2),
                         duration=0.2) + Animation(size=(button.width,
                                                         button.height),
                                                   duration=0.2)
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
        self.continuar += 1
        if self.indice_pregunta >= len(self.preguntas):
            self.reproducir_sonido_puntaje()
            self.mostrar_juego_terminado()  # Llama directamente a mostrar_juego_terminado
        else:
            self.guardar_progreso()
            self.actualizar_progreso()  # Sin pasar argumentos
            self.cargar_pregunta()

    def mostrar_juego_terminado(self):
        print("Se llamó a mostrar_juego_terminado. Verificando estado...")
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        background_color = [1, 1, 1, 1]

        # Mensaje de felicitaciones
        layout.add_widget(
            Label(
                text=f'¡Felicidades, has terminado el juego!\nPuntaje final: {self.puntaje}\nTotal de errores: {self.errores}\nTotal de capítulos: {self.capitulo}',
                halign='center',
                valign='middle'))

        # Botón Reiniciar Juego
        boton_reiniciar = Button(
            text='Reiniciar Juego',
            size_hint_y=None,
            height=50,
            font_size=18,
            background_normal='',
            background_color=[0.5, 0.3, 0.2, 1]
        )
        boton_reiniciar.bind(on_release=lambda x: (
            self.reiniciar_juego(), popup.dismiss()))

        # Botón Salir
        boton_salir = Button(
            text='Salir',
            size_hint_y=None,
            height=50,
            font_size=18,
            background_normal='',
            background_color=[0.5, 0.3, 0.2, 1]
        )
        boton_salir.bind(on_release=lambda x: (
            self.reiniciar_juego(), App.get_running_app().stop()))

        # Añadir botones al layout
        layout.add_widget(boton_reiniciar)
        layout.add_widget(boton_salir)

        # Crear el popup
        popup = Popup(
            title='Juego Terminado',
            title_align='center',
            content=layout,
            size_hint=(None, None),
            size=(400, 300)
        )

        # Abrir el popup
        popup.open()

    def actualizar_visualizacion_capitulo(self):
        """Actualiza la visualización del capítulo en la interfaz."""
        self.root.ids.label_capitulo.text = f'Capítulo {self.capitulo}'

    def reiniciar_juego(self):
        """Restablece el juego al estado inicial."""
        self.capitulo = 1
        self.indice_pregunta = 0
        self.continuar = 0
        self.puntaje = 0
        self.errores = 0
        self.guardar_progreso()  # Guarda el progreso reiniciado
        # self.cargar_pregunta()
        # Asegura que el capítulo se muestre correctamente
        # self.actualizar_visualizacion_capitulo()
        self.cambiar_a_pantalla_inicio()

    def cambiar_a_pantalla_inicio(self):
        # Cambia a la pantalla de inicio, asumiendo que la pantalla de inicio
        # tiene el nombre 'inicio'
        self.root.current = 'presentacion'
        # Luego de un pequeño tiempo de espera, vuelve a cargar la pantalla de
        # juego
        Clock.schedule_once(lambda dt: setattr(
            self.root, 'current', 'presentacion'), 0.2)

    def mostrar_puntaje(self):
        layout = BoxLayout(orientation='vertical', padding=10, spacing=10)

        # Label con texto negro
        label = Label(
            text=f'Tu puntaje actual es: {self.puntaje}\nTotal de errores: {self.errores}\nEstás en el capítulo {self.capitulo}',
            color=(0, 0, 0, 1),  # Letras negras
            halign='center',
            valign='middle'
        )
        # Ajusta texto para que se alinee bien
        label.bind(size=label.setter('text_size'))
        layout.add_widget(label)

        # Popup con fondo blanco
        popup = Popup(
            title='Puntaje',
            content=layout,
            title_align='center',
            size_hint=(None, None),
            size=(300, 200),
            background='atlas://data/images/defaulttheme/button',  # Fondo blanco del popup
            separator_color=(0, 0, 0, 1),  # Línea del título negra
        )
        popup.open()

    def instrucciones(self):
        # Contenido del popup con estilo
        label = Label(
            text=f'Tu puntaje actual es: {self.puntaje}\n'
            f'Total de errores: {self.errores}\n'
            f'Estás en el capítulo {self.capitulo}\n\n'
            f'Si tienes 5 preguntas correctas \navanzas de capítulo\n'
            f'Si pierdes 10 veces seguidas \nretrocedes al capítulo anterior',
            color=(0, 0, 0, 1),  # Letras negras
            halign='center',
            valign='middle',
        )
        # Ajustar texto para alinear correctamente
        label.bind(size=label.setter('text_size'))

        # Popup con estilo
        popup = Popup(
            title='Instrucciones',
            title_align='center',
            content=label,
            size_hint=(None, None),
            size=(300, 250),
            background='atlas://data/images/defaulttheme/button',  # Fondo blanco
            separator_color=(0, 0, 0, 1),  # Línea del título negra
        )
        popup.open()

    def salir_app(self):
        self.juego_reiniciado = False
        App.get_running_app().stop()


if __name__ == '__main__':
    RetoLiterario().run()
