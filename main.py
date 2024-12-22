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
from kivy.uix.widget import Widget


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

    def cargar_sonido(self, nombre_archivo):
        ruta = resource_find(f'sounds/{nombre_archivo}')
        if ruta:
            sonido = SoundLoader.load(ruta)
            if sonido:
                return sonido
            else:
                print(f"Error: No se pudo cargar el sonido {nombre_archivo}.")
        else:
            print(
                f"Error: No se encontró la ruta del sonido {nombre_archivo}.")
        return None

    def build(self):
        print("Build: Inicializando aplicación y cargando sonidos...")

        # Cargar el archivo KV para definir la interfaz
        Builder.load_file('retoliterario.kv')

        # Cargar sonidos de forma centralizada
        self.sonido_puntaje = self.cargar_sonido('aplausos.wav')
        self.sonido_correcto = self.cargar_sonido('bonus.wav')
        self.sonido_incorrecto = self.cargar_sonido('pedo.wav')
        self.sonido_presentacion = self.cargar_sonido('presentacion.wav')

        # Devolver la raíz del archivo KV
        return self.root

    def on_start(self):
        # Cargar el sonido después de que la pantalla se haya inicializado
        print("on_start: Cargando el sonido de presentación...")
        Clock.schedule_once(self.reproducir_sonido_presentacion, 0.5)

    def reproducir_sonido(self, sonido):
        if sonido and sonido.state != 'play':
            sonido.play()
        else:
            print("Advertencia: Sonido no disponible o ya está reproduciéndose.")

    def reproducir_sonido_presentacion(self, *args):
        if self.sonido_presentacion:  # Verificar que el sonido ya esté cargado
            print("Reproduciendo sonido de presentación...")
            self.sonido_presentacion.play()
        else:
            print("Error: El sonido de presentación no está cargado.")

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

    def guardar_progreso(self):
        clave_progreso = f'progreso_{self.nombre_coleccion}'
        store.put(
            clave_progreso,
            puntaje=self.puntaje,
            errores=self.errores,
            indice_pregunta=self.indice_pregunta,
            continuar=self.continuar,
            coleccion=self.nombre_coleccion,
            tomos=self.tomos,
            total_preguntas=self.total_preguntas  # Agregamos total_preguntas
        )
        self.actualizar_puntaje_total()


    def seleccionar_json(self, nombre_json):
        """
        Actualiza la colección JSON seleccionada por el usuario y gestiona el progreso.
        Si existe progreso guardado para la colección, se carga automáticamente.
        """
        # Actualiza los atributos relacionados con la colección
        self.nombre_json = nombre_json
        self.nombre_coleccion = nombre_json.replace(".json", "")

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
        else:
            # Si no hay progreso guardado, inicializa los valores
            self.inicializar_progreso()
            print("No se encontró progreso guardado. Inicializando desde cero.")

        # Actualiza la interfaz del juego y muestra la pregunta correspondiente
        self.actualizar_progreso()
        self.cargar_pregunta()

    def cargar_libros(self):
        try:
            with open(self.nombre_json, 'r', encoding='utf-8') as f:
                self.libros = json.load(f)
                self.preguntas = self.generar_preguntas(self.libros)
                self.total_preguntas = len(self.preguntas)

                # Actualizar el progreso en la interfaz
                self.actualizar_progreso()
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
        # Detener el sonido al cambiar de pantalla
        if self.sonido_presentacion and self.sonido_presentacion.state == 'play':
            self.sonido_presentacion.stop()
        self.root.current = 'juego'
        self.root.ids.label_capitulo.text = f'Capítulo {self.capitulo}'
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
        # Crear el layout
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)

        # Mensaje de felicitaciones
        mensaje = Label(
            text=(
                f'¡Felicidades, has terminado el juego!\n\n'
                f'Puntaje final: {self.puntaje}\n'
                f'Total de errores: {self.errores}\n'
                f'Total de capítulos: {self.capitulo}'
            ),
            halign='center',
            valign='middle',
            color=(1, 1, 1, 1),  # Letras blancas
            font_size='15sp',  # Ajusta el tamaño de la letra
            line_height=1.1  # Espaciado entre líneas
        )
        mensaje.bind(size=mensaje.setter('text_size'))
        layout.add_widget(mensaje)

        # Botón Reiniciar Juego
        boton_reiniciar = Button(
            text='Reiniciar Juego',
            size_hint_y=None,
            height=50,  # Altura ajustada
            font_size='16sp',  # Fuente ajustada
            background_normal='',
            background_color=(0.3, 0.6, 0.3, 1)  # Color verde
        )
        boton_reiniciar.bind(on_release=lambda x: (
            popup.dismiss(),  # Cerrar el popup
            self.reiniciar_juego()
        ))

        # Botón Salir
        boton_salir = Button(
            text='Salir',
            size_hint_y=None,
            height=50,  # Altura ajustada
            font_size='16sp',  # Fuente ajustada
            background_normal='',
            # Color de los botones de presentacion
            background_color=(0.5, 0.3, 0.2, 1)
        )
        boton_salir.bind(on_release=lambda x: (
            popup.dismiss(),  # Cerrar el popup
            App.get_running_app().stop()  # Detener la app
        ))

        # Añadir botones al layout
        layout.add_widget(boton_reiniciar)
        layout.add_widget(boton_salir)

        # Crear el Popup
        popup = Popup(
            title='Juego Terminado',
            title_align='center',
            title_size='20sp',  # Tamaño ajustado del título
            content=layout,
            size_hint=(0.90, 0.65),  # Ajustar proporciones del popup
            background='atlas://data/images/defaulttheme/button',  # Fondo estilo botón
            separator_color=(0, 0, 0, 1)  # Línea del título negra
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
        self.cambiar_a_pantalla_inicio()

    def cambiar_a_pantalla_inicio(self):
        # Cambia a la pantalla de inicpresentacion
        self.root.current = 'presentacion'
        self.reproducir_sonido_presentacion()
        # Luego de un pequeño tiempo de espera, vuelve a cargar la pantalla de
        # juego

    def obtener_puntajes_desempeño(self):
        try:
            # Verifica si hay datos en el store
            if not store.keys():
                print("No hay datos de progreso guardados.")
                return "No se encontró progreso guardado."

            # Extraer y formatear datos
            resultados = []
            puntaje_total = 0
            errores_totales = 0

            for clave in store.keys():
                progreso = store.get(clave)
                coleccion = progreso.get('coleccion', 'Sin Nombre')
                puntaje = progreso.get('puntaje', 0)
                errores = progreso.get('errores', 0)
                capitulo = progreso.get('capitulo', 1)

                resultados.append(
                    f"{coleccion}: {puntaje} puntos, {errores} errores, Capítulo {capitulo}"
                )
                puntaje_total += puntaje
                errores_totales += errores

            resultados.append(f"\nPuntaje Total: {puntaje_total}")
            resultados.append(f"Errores Totales: {errores_totales}")

            return "\n".join(resultados)
        except Exception as e:
            print(f"Error al obtener puntajes: {e}")
            return "Error al obtener puntajes."

    def mostrar_puntaje(self):
        puntajes = self.obtener_puntajes_desempeño()  # Llama correctamente a la función
        print("Puntajes obtenidos:", puntajes)

        # Verifica si puntajes es vacío o no es válido
        if not puntajes:
            print("Error: No se obtuvieron puntajes válidos.")
            return

        # Crear una etiqueta con los puntajes obtenidos
        label_puntajes = Label(
            text=puntajes,
            color=(1, 1, 1, 1),  # Letras blancas
            halign='center',
            valign='middle',
            line_height=1.5  # Mejora la legibilidad
        )
        label_puntajes.bind(size=label_puntajes.setter('text_size'))

        # Definir tamaño proporcional a la pantalla
        ancho = 0.9  # 90% del ancho de la pantalla
        alto = 0.6  # 60% del alto de la pantalla

        # Crear el Popup con estilo unificado
        popup = Popup(
            title='Puntaje General',
            title_align='center',
            content=label_puntajes,
            size_hint=(ancho, alto),  # Tamaño proporcional a la pantalla
            background='atlas://data/images/defaulttheme/button',  # Fondo estilo botón
            separator_color=(0, 0, 0, 1),  # Línea del título negra
        )
        popup.open()

    def instrucciones(self):
        # Detalle de instrucciones personalizadas para el juego
        instrucciones_texto = (
            "Bienvenido al juego 'Reto Literario'. Aquí están las instrucciones:\n\n"
            "1. Responde las preguntas correctamente para avanzar.\n"
            "2. Si respondes 5 preguntas correctas seguidas, avanzarás al siguiente capítulo.\n"
            "3. Si cometes 10 errores seguidos, retrocederás al capítulo anterior.\n\n"
            "¡Buena suerte y que empiece el desafío literario!"
        )

        # Crear la etiqueta con las instrucciones
        label = Label(
            text=instrucciones_texto,
            color=(1, 1, 1, 1),  # Letras blancas
            halign='center',
            valign='middle',
            line_height=1.5  # Mejorar la visualización con mayor espacio entre líneas
        )

        # Ajustar texto para alinear correctamente
        label.bind(size=label.setter('text_size'))

        # Determinar tamaño dinámico del popup en función del texto
        ancho = 0.9  # 90% del ancho de la pantalla
        alto = 0.6  # 60% del alto de la pantalla

        # Crear el Popup
        popup = Popup(
            title='Instrucciones',
            title_align='center',
            content=label,
            size_hint=(ancho, alto),  # Tamaño proporcional a la pantalla
            background='atlas://data/images/defaulttheme/button',  # Fondo estilo botón
            separator_color=(0, 0, 0, 1),  # Línea del título negra
        )
        popup.open()

    def on_stop(self):
        print("App se está cerrando...")
        if self.sonido_presentacion and self.sonido_presentacion.state == 'play':
            self.sonido_presentacion.stop()

    def salir_app(self):
        # Detener el sonido antes de salir
        if self.sonido_presentacion and self.sonido_presentacion.state == 'play':
            self.sonido_presentacion.stop()
        self.juego_reiniciado = False
        App.get_running_app().stop()  # Detener la app


if __name__ == '__main__':
    RetoLiterario().run()
