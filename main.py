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
from threading import Thread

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
        self.total_preguntas = 0
        self.root = None  # Asegúrate de inicializar root

    def cargar_sonido(self, nombre_archivo):
        ruta = resource_find(f'sounds/{nombre_archivo}')
        if ruta:
            sonido = SoundLoader.load(ruta)
            return sonido
        print(f"Error: No se pudo cargar el sonido {nombre_archivo}.")
        return None

    def cargar_sonidos_en_fondo(self):
        """Carga los sonidos en segundo plano."""
        def cargar():
            self.sonido_puntaje = self.cargar_sonido('aplausos.wav')
            self.sonido_correcto = self.cargar_sonido('bonus.wav')
            self.sonido_incorrecto = self.cargar_sonido('pedo.wav')
            print("Sonidos cargados correctamente.")

        hilo = Thread(target=cargar)
        hilo.start()

    def build(self):
        Builder.load_file('retoliterario.kv')
        self.root = Builder.load_file(
            'retoliterario.kv')  # Cargar el archivo .kv
        print("Ya cargue la interfaz")
        # Cargar sonidos en segundo plano
        self.cargar_sonidos_en_fondo()
        print("Cargando sonidos en segundo plano...")
        # Cambiar a la pantalla de inicio después de una breve pausa
        Clock.schedule_once(self.cambiar_a_pantalla_inicio, 0.1)
        return self.root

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
            total_preguntas=self.total_preguntas
        )
        self.actualizar_puntaje_total()
        self.actualizar_progreso()  # Actualizar el progreso en la pantalla de juego

    def seleccionar_json(self, nombre_json):
        """
        Actualiza la colección JSON seleccionada por el usuario y gestiona el progreso.
        Si existe progreso guardado para la colección, se carga automáticamente.
        """
        # Actualiza los atributos relacionados con la colección
        self.nombre_json = nombre_json
        self.nombre_coleccion = nombre_json.replace(".json", "")

        # Genera la clave específica para la colección
        clave_progreso = f'progreso_{self.nombre_coleccion}'

        # Verifica si existe progreso guardado para la colección seleccionada
        if store.exists(clave_progreso):
            progreso = store.get(clave_progreso)
            self.puntaje = progreso.get('puntaje', 0)
            self.errores = progreso.get('errores', 0)
            self.indice_pregunta = progreso.get('indice_pregunta', 0)
            self.continuar = progreso.get('continuar', 0)
            self.total_preguntas = progreso.get(
                'total_preguntas', len(self.preguntas))
            # Asegurarse de cargar los tomos
            self.tomos = progreso.get('tomos', 5)
        else:
            # Si no hay progreso guardado, inicializa los valores
            self.inicializar_progreso()
            self.total_preguntas = len(self.preguntas)
            print("No se encontró progreso guardado. Inicializando desde cero.")

        # Carga las preguntas desde el archivo JSON
        self.cargar_libros()

        # Verifica si la colección ya fue completada
        if self.continuar >= self.total_preguntas:
            print(
                f"La colección {self.nombre_coleccion} ya ha sido completada.")
            self.mostrar_mensaje(
                "Colección completada", f"La colección {self.nombre_coleccion} ya ha sido completada.")
            self.cambiar_a_pantalla_inicio()  # Redirigir a la pantalla de inicio
            self.actualizar_puntaje_total()  # Asegurarse de actualizar el puntaje total
            self.verificar_victoria()  # Verificar si todas las colecciones están completadas
            return

        # Actualiza la interfaz del juego y muestra la pregunta correspondiente
        self.actualizar_progreso()
        self.cambiar_a_juego()

    def actualizar_tomos_visuales(self):
        total_tomos = 5  # Número total de tomos
        tomos_visibles = self.tomos  # Número de tomos restantes

        for i in range(1, total_tomos + 1):
            tomo = self.root.ids.get(f'tomo_{i}')
            if tomo:
                # Muestra u oculta los tomos restantes
                tomo.opacity = 1 if i <= tomos_visibles else 0

        # Calcular el espacio total que queda alrededor de los tomos visibles
        espacio_total = (total_tomos - tomos_visibles) / total_tomos

        # Distribuir espacio equitativamente entre ambos lados
        espacio_lateral = espacio_total / 2

        # Ajustar los espaciadores
        self.root.ids.espaciador_izquierdo.size_hint_x = espacio_lateral
        self.root.ids.espaciador_derecho.size_hint_x = espacio_lateral

    def cargar_libros(self):
        try:
            with open(self.nombre_json, 'r', encoding='utf-8') as f:
                self.libros = json.load(f)
                self.preguntas = self.generar_preguntas(self.libros)
                self.total_preguntas = len(self.preguntas)
                self.actualizar_progreso()
            self.cargar_pregunta()
        except FileNotFoundError:
            print(f"El archivo {self.nombre_json} no fue encontrado.")
        except json.JSONDecodeError:
            print(f"El archivo {self.nombre_json} no contiene un JSON válido.")
        except Exception as e:
            print(f"Error al cargar los libros: {e}")

    def actualizar_progreso(self):
        if not hasattr(self, 'total_preguntas') or self.total_preguntas == 0:
            self.total_preguntas = len(self.preguntas) if self.preguntas else 0
        self.root.ids.nombre_json.text = f'{self.nombre_coleccion} ({self.continuar}/{self.total_preguntas})'

    def generar_preguntas(self, libros):
        preguntas = []
        for libro in libros:
            autor_correcto = libro['autor']
            otros_autores = [l['autor']
                             for l in libros if l['autor'] != autor_correcto]

            # Seleccionar dos autores incorrectos y mezclarlos con el correcto
            opciones = sample(otros_autores, 2) + [autor_correcto]
            shuffle(opciones)

            pregunta = {
                "pregunta": f"¿Quién es el autor de:\n{libro['titulo']}?",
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

            # Reiniciar los botones a su estado inicial
            for btn_id in ['btn_opcion_1', 'btn_opcion_2', 'btn_opcion_3']:
                boton = self.root.ids[btn_id]
                boton.background_color = (1, 1, 1, 1)
            self.respuesta_correcta = pregunta_actual["correcta"]
        else:
            self.mostrar_juego_terminado()
            self.verificar_victoria()  # Verificar si todas las colecciones están completadas

    def mostrar_mensaje_correcto(self, button):
        anim = Animation(size=(button.width * 1.2, button.height * 1.2), duration=0.2) + \
            Animation(size=(button.width, button.height), duration=0.2)
        anim.start(button)

        # Cambiar el color del botón a verde y mostrar un mensaje
        button.background_color = (0, 1, 0, 1)  # Color verde
        button.text = 'Correcto ✅'

        Clock.schedule_once(self.siguiente_reto, 2)

    def mostrar_mensaje_erroneo(self, button):
        # Cambiar el color del botón a rojo y mostrar un mensaje de incorrecto
        button.background_color = (1, 0, 0, 1)  # Rojo
        button.text = 'Incorrecto ❌'

        # Resaltar la respuesta correcta
        for btn_id in ['btn_opcion_1', 'btn_opcion_2', 'btn_opcion_3']:
            boton = self.root.ids[btn_id]
            if boton.text == self.respuesta_correcta:
                boton.background_color = (0, 1, 0, 1)  # Verde
                boton.text = f'{self.respuesta_correcta} ✅'

        Clock.schedule_once(self.siguiente_reto, 2)

    def cambiar_a_juego(self):
        self.root.current = 'juego'
        self.cargar_pregunta()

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
        print("Verificando progreso de todas las colecciones...")
        todas_completadas = True
        puntaje_total = 0  # Inicializar puntaje total
        total_preguntas_global = 0  # Inicializar total de preguntas global

        # Lista de todas las colecciones disponibles
        colecciones = ['Literatura_universal', 'Latinoamericana',
                       'Literatura_argentina']  # Añadir todas las colecciones aquí

        for coleccion in colecciones:
            clave_progreso = f'progreso_{coleccion}'
            if store.exists(clave_progreso):
                progreso = store.get(clave_progreso)
                continuar = progreso.get('continuar', 0)
                total_preguntas = progreso.get('total_preguntas', 0)
                # Sumar puntaje de cada colección
                puntaje_total += progreso.get('puntaje', 0)
                # Sumar total de preguntas de cada colección
                total_preguntas_global += total_preguntas

                # Depuración: Mostrar estado de cada colección
                print(
                    f"Clave: {clave_progreso}, Continuar: {continuar}, Total Preguntas: {total_preguntas}")

                if continuar < total_preguntas:
                    todas_completadas = False
                    print(
                        f"La colección {progreso.get('coleccion')} aún no ha sido completada.")
                    break
            else:
                # Si no hay progreso guardado, considerar la colección como no completada
                todas_completadas = False
                print(
                    f"No se encontró progreso guardado para la colección {coleccion}.")
                break

        self.puntaje_total = puntaje_total  # Actualizar puntaje total

        if todas_completadas and puntaje_total == total_preguntas_global:
            print("¡Todas las colecciones han sido completadas!")
            self.mostrar_mensaje_victoria()
            return True
        return False

    def mostrar_mensaje_victoria(self):
        mensaje = (
            "¡Felicidades, has completado todas las colecciones!\n\n"
            f"Puntaje final: {self.puntaje_total}\n"
            f"Errores totales: {self.errores}\n"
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

        popup = Popup(title='¡Victoria!',
                      content=layout, size_hint=(0.8, 0.6))
        popup.open()

    def reiniciar_todo(self):
        print("Reiniciando todo el progreso...")
        for clave in store.keys():
            store.delete(clave)
        self.tomos = 5
        self.puntaje = 0
        self.errores = 0
        self.indice_pregunta = 0
        self.continuar = 0
        self.actualizar_tomos_visuales()
        self.actualizar_puntaje_total()
        self.cambiar_a_pantalla_inicio()

    def verificar_respuesta(self, button):
        if self.continuar >= self.total_preguntas:
            # Si la colección ya ha sido completada, no hacer nada
            return

        if button.text == self.respuesta_correcta:
            self.sonido_correcto.play()
            self.puntaje += 1
            self.continuar += 1  # Aumentar continuar solo si la respuesta es correcta
            self.indice_pregunta += 1  # Aumentar indice_pregunta solo si la respuesta es correcta
            self.guardar_progreso()
            self.mostrar_mensaje_correcto(button)
            if self.verificar_victoria():
                self.mostrar_juego_terminado(ganador=True)
            else:
                Clock.schedule_once(self.siguiente_reto, 2)
        else:
            self.sonido_incorrecto.play()
            self.errores += 1
            if self.errores >= 5:
                self.errores = 0
                self.tomos -= 1
                self.actualizar_tomos_visuales()
                if self.tomos == 0:
                    # Verificar si la colección ya ha sido completada antes de mostrar el popup de "has perdido"
                    if self.continuar < self.total_preguntas:
                        self.mostrar_juego_terminado(ganador=False)
                    return
            self.mostrar_mensaje_erroneo(button)
            # No avanzar en las preguntas si la respuesta es incorrecta
            self.guardar_progreso()
            # Volver a cargar la misma pregunta sin aumentar el índice
            Clock.schedule_once(lambda dt: self.cargar_pregunta(), 2)

    def siguiente_reto(self, dt):
        if self.indice_pregunta < len(self.preguntas):
            self.cargar_pregunta()
        else:
            self.reproducir_sonido_puntaje()
            self.guardar_progreso()
            self.mostrar_mensaje_coleccion_completada()

    def reproducir_sonido_puntaje(self):
        if self.sonido_puntaje:
            self.sonido_puntaje.play()
        else:
            print("Error: El sonido de puntaje no está cargado.")

    def mostrar_mensaje_coleccion_completada(self):
        mensaje = (
            f"¡Felicidades! Has completado la colección {self.nombre_coleccion}.\n"
            "Puedes seleccionar otra colección para continuar."
        )
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        label = Label(text=mensaje, halign='center', valign='middle')
        label.bind(size=label.setter('text_size'))
        layout.add_widget(label)

        boton_cerrar = Button(
            text='Cerrar', on_release=lambda x: self.cerrar_popup_ir_inicio(popup))
        layout.add_widget(boton_cerrar)

        popup = Popup(title='Colección Completada',
                      content=layout, size_hint=(0.8, 0.6))
        popup.open()

        # Verificar si todas las colecciones están completadas
        if self.verificar_victoria():
            self.mostrar_mensaje_victoria()

    def cerrar_popup_ir_inicio(self, popup):
        popup.dismiss()
        self.cambiar_a_pantalla_inicio()

    def mostrar_juego_terminado(self, ganador=False):
        if not ganador and self.continuar >= self.total_preguntas:
            # Si la colección ya ha sido completada, no mostrar el mensaje de "has perdido"
            return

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

    def reiniciar_juego(self):
        self.tomos = 5
        self.errores = 0
        self.puntaje = 0
        self.guardar_progreso()
        self.actualizar_tomos_visuales()
        self.cambiar_a_pantalla_inicio()

    # dt none es opcional lo puedo llamar sin parametros
    def cambiar_a_pantalla_inicio(self, dt=None):
        self.root.current = 'presentacion'
        self.nombre_coleccion = ""
        if self.root.ids.get('nombre_json'):
            self.root.ids.nombre_json.text = ""

    def obtener_puntajes_desempeño(self):
        try:
            if not store.keys():
                print("No hay datos de progreso guardados.")
                return "No se encontró progreso guardado."

            resultados = []
            puntaje_total = 0
            errores_totales = 0

            for clave in store.keys():
                progreso = store.get(clave)
                coleccion = progreso.get('coleccion', 'Sin Nombre')
                puntaje = progreso.get('puntaje', 0)
                errores = progreso.get('errores', 0)

                resultados.append(
                    f"{coleccion}: {puntaje} puntos, {errores} errores"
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
        puntajes = self.obtener_puntajes_desempeño()
        print("Puntajes obtenidos:", puntajes)

        if not puntajes:
            print("Error: No se obtuvieron puntajes válidos.")
            return

        label_puntajes = Label(
            text=puntajes,
            color=(1, 1, 1, 1),
            halign='center',
            valign='middle',
            line_height=1.5
        )
        label_puntajes.bind(size=label_puntajes.setter('text_size'))

        ancho = 0.9
        alto = 0.6

        popup = Popup(
            title='Puntaje General',
            title_align='center',
            content=label_puntajes,
            size_hint=(ancho, alto),
            background='atlas://data/images/defaulttheme/button',
            separator_color=(0, 0, 0, 1),
        )
        popup.open()

    def instrucciones(self):
        instrucciones_texto = (
            "Bienvenido al juego 'Reto Literario'. Aquí están las instrucciones:\n\n"
            "1. Responde las preguntas correctamente para avanzar.\n"
            "2. Todas tus preguntas correctas de las distintas colecciones se acumulan.\n"
            "3. Si cometes 5 errores seguidos, perderás un tomo.\n"
            "4. Si te quedas sin ningún tomo, pierdes la partida y los puntos.\n\n"
            "¡Buena suerte y que empiece el desafío literario!"
        )

        label = Label(
            text=instrucciones_texto,
            color=(1, 1, 1, 1),
            halign='center',
            valign='middle',
            line_height=1.5
        )
        label.bind(size=label.setter('text_size'))

        ancho = 0.9
        alto = 0.6

        popup = Popup(
            title='Instrucciones',
            title_align='center',
            content=label,
            size_hint=(ancho, alto),
            background='atlas://data/images/defaulttheme/button',
            separator_color=(0, 0, 0, 1),
        )
        popup.open()

    def mostrar_mensaje(self, titulo, mensaje):
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        label = Label(text=mensaje, halign='center', valign='middle')
        label.bind(size=label.setter('text_size'))
        layout.add_widget(label)

        boton_cerrar = Button(
            text='Cerrar', on_release=lambda x: popup.dismiss())
        layout.add_widget(boton_cerrar)

        popup = Popup(title=titulo, content=layout, size_hint=(0.8, 0.6))
        popup.open()

    def salir_app(self):
        self.juego_reiniciado = False
        App.get_running_app().stop()


if __name__ == '__main__':
    RetoLiterario().run()
