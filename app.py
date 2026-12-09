# -*- coding: utf-8 -*-
"""
Libro de Fiados - Carniceria El Buen Corte
Aplicacion de escritorio. No necesita internet ni servidor.

    python app.py
"""

import os
import subprocess
import sys
import threading
import time
import traceback
import urllib.parse
import webbrowser
from datetime import date, datetime

import tkinter as tk
from tkinter import ttk, messagebox, filedialog

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import actualizador
import nucleo as N
import instancia
import estado_cuenta
import sincronizador

# Paleta del logo del local
ROJO = "#C8202D"          # las letras
ROJO_OSCURO = "#A60D2B"   # las cintas
VERDE = "#1F7A3D"         # el anillo
VERDE_OSCURO = "#165E2E"
VERDE_CLARO = "#E3F1E7"
AMBAR = "#8A5A00"
AMBAR_CLARO = "#FBF0DC"
TINTA = "#1B1715"
PAPEL = "#F4F1EC"
BLANCO = "#FFFFFF"
LINEA = "#DED7CF"
SUAVE = "#6C625C"
PISTA = "#A39B94"

VERSION = "2.5.0"

# Las filas del mes viven en el mismo arbol que las compras. Las compras se
# identifican con su uuid, asi que al mes se le pone este prefijo adelante y
# no hay forma de confundirlos.
MES = "mes:"

# Lo que trae cada versión, contado para el dueño del local. Al actualizar se
# muestra lo que salió desde la versión que tenía, no la lista entera.
NOVEDADES = [
    ("2.0.0", ["El mismo libro se ve y se anota desde el celular.",
               "Lo que se anota en un lado aparece en el otro en unos segundos.",
               "Sin internet el programa sigue igual: sube lo pendiente después."]),
    ("2.1.0", ["Se puede poner una CLAVE DE ADMINISTRADOR: con ella puesta, se pide "
               "antes de marcar pagado, abonar, corregir, borrar o quitar un cliente.",
               "Anotar lo que lleva la gente nunca pide clave."]),
    ("2.2.0", ["El programa avisa a quién hay que cobrarle: primer recordatorio a los "
               "30 días y el segundo 10 días después, con el mensaje de WhatsApp listo.",
               "Cada cliente tiene un interruptor «no mandarle recordatorios».",
               "Se actualiza solo: avisa cuando hay versión nueva y se instala con un "
               "clic."]),
    ("2.3.0", ["El logo gira como una moneda al abrir, igual que en los demás "
               "programas del local."]),
    ("2.4.0", ["La clave de administrador se pide CADA VEZ que se marca algo como "
               "pagado, se abona, se corrige o se borra. Antes quedaba suelta unos "
               "minutos; ya no.",
               "En el celular, «¿Olvidaste tu clave?» manda un correo para poner una "
               "clave nueva."]),
    ("2.5.0", ["La cuenta de cada cliente ahora va SEPARADA POR MES, como la libreta "
               "de papel: enero por un lado, febrero por otro, con lo que debe cada "
               "mes. Ya no hace falta anotar «Pedrito enero» y «Pedrito febrero» "
               "como si fueran dos clientes distintos.",
               "Se puede pagar un mes entero de una vez: clic en el ☐ de la fila del "
               "mes. Queda como un solo pago, así que si fue un error se deshace "
               "completo desde «Pagos y abonos».",
               "Lo mismo en el celular."]),
]
AUTOR = "Macoem"
TITULO = "Libro de Fiados  -  El Buen Corte   |   by %s" % AUTOR

FUENTE = "Segoe UI" if sys.platform.startswith("win") else "Helvetica"

# Cuantos pixeles reales es un pixel "de diseno". En Windows con la pantalla
# al 125 % o 150 % las letras crecen solas; esto hace crecer tambien anchos
# de columnas y altos de filas, para que nada quede cortado.
ESCALA = 1.0


def px(n):
    return int(round(n * ESCALA))


# ================================================================ controles
class Boton(tk.Label):
    """
    Boton plano con los colores del local. Se hace con una etiqueta para que
    se vea igual en cualquier Windows (y en el Mac donde se programa).
    """
    ESTILOS = {
        #          fondo     letra   fondo al pasar  borde
        "rojo":   (ROJO,     BLANCO, ROJO_OSCURO,    ROJO),
        "verde":  (VERDE,    BLANCO, VERDE_OSCURO,   VERDE),
        "oscuro": (TINTA,    BLANCO, "#3B332F",      TINTA),
        "claro":  (BLANCO,   TINTA,  "#EFEAE4",      LINEA),
        "elegido": (TINTA,   BLANCO, TINTA,          TINTA),
        "link":   (None,     ROJO,   None,           None),
    }

    def __init__(self, padre, texto, comando=None, estilo="claro", tam="normal"):
        self.comando = comando
        self.activo = True
        self._fondo_padre = padre.cget("bg")
        fuente = {"grande": (FUENTE, 12, "bold"), "normal": (FUENTE, 10, "bold"),
                  "chico": (FUENTE, 9, "bold")}[tam]
        relleno = {"grande": (24, 10), "normal": (14, 6), "chico": (10, 3)}[tam]
        tk.Label.__init__(self, padre, text=texto, font=fuente, padx=relleno[0],
                          pady=relleno[1], cursor="hand2", takefocus=1,
                          highlightthickness=1)
        self.estilo(estilo)
        self.bind("<Enter>", lambda e: self._pintar(True))
        self.bind("<Leave>", lambda e: self._pintar(False))
        self.bind("<ButtonRelease-1>", self._clic)
        self.bind("<Return>", self._clic)
        self.bind("<space>", self._clic)

    def estilo(self, nombre):
        self._estilo = nombre
        self._pintar(False)

    def _pintar(self, encima):
        fondo, letra, fondo_h, borde = self.ESTILOS[self._estilo]
        if fondo is None:
            fondo = fondo_h = borde = self._fondo_padre
        if not self.activo:
            fondo_h = fondo
            letra = PISTA if self._estilo in ("claro", "link") else "#EDE7E2"
            if self._estilo not in ("claro", "link"):
                fondo = fondo_h = borde = "#BDB5AE"
        self.config(bg=fondo_h if encima else fondo, fg=letra,
                    highlightbackground=borde, highlightcolor=TINTA,
                    activebackground=fondo_h, cursor="hand2" if self.activo else "arrow")

    def _clic(self, evento=None):
        if evento is not None and evento.type == tk.EventType.ButtonRelease:
            # Soltar fuera del boton no cuenta como clic.
            if not (0 <= evento.x < self.winfo_width() and 0 <= evento.y < self.winfo_height()):
                return
        if self.activo and self.comando:
            self.comando()
        return "break"

    def activar(self, si=True):
        self.activo = bool(si)
        self._pintar(False)


class Campo(tk.Entry):
    """
    Casilla de texto plana, con una pista gris cuando esta vacia.

    tipo="monto": solo deja escribir numeros, y va marcando los puntos de los
    miles mientras se escribe: 1 - 10 - 100 - 1.000 - 10.000.
    tipo="telefono": numeros, espacios, + y guion.
    Cualquier otro: texto libre, pero con un largo maximo.
    """
    PERMITIDOS = {"monto": set("0123456789. $"),
                  "telefono": set("0123456789 +-()")}
    LARGOS = {"monto": 11, "telefono": 20, "texto": 100}

    def __init__(self, padre, pista="", ancho=20, tam=11, tipo="texto", largo=None):
        tk.Entry.__init__(self, padre, relief="flat", bd=0, bg=BLANCO, fg=TINTA,
                          insertbackground=TINTA, highlightthickness=1,
                          highlightbackground=LINEA, highlightcolor=ROJO,
                          font=(FUENTE, tam), width=ancho,
                          disabledbackground=PAPEL)
        self.pista = pista
        self.tipo = tipo
        self.permitidos = self.PERMITIDOS.get(tipo)
        self.largo = largo or self.LARGOS.get(tipo, 100)
        self._con_pista = False
        self._libre = False           # la pista y el formato no pasan por el filtro
        self.config(validate="key", validatecommand=(self.register(self._valido), "%P"))
        self.bind("<FocusIn>", self._entrar, add="+")
        self.bind("<FocusOut>", self._salir, add="+")
        if tipo == "monto":
            # Los puntos se van marcando solos: 10 -> 100 -> 1.000 -> 10.000,
            # asi no hay que ir contando ceros.
            self.bind("<KeyRelease>", self._marcar_miles, add="+")
        self._salir()

    def _marcar_miles(self, evento=None):
        if self._con_pista or (evento is not None and
                               evento.keysym in ("Left", "Right", "Home", "End", "Tab")):
            return
        texto = tk.Entry.get(self)
        antes = sum(1 for c in texto[:self.index("insert")] if c.isdigit())
        digitos = "".join(c for c in texto if c.isdigit()).lstrip("0")
        nuevo = "{:,}".format(int(digitos)).replace(",", ".") if digitos else ""
        if nuevo == texto:
            return
        self._sin_filtro(lambda: (self.delete(0, "end"), self.insert(0, nuevo)))
        # El cursor vuelve a quedar despues de la misma cantidad de numeros.
        i, contados = 0, 0
        while i < len(nuevo) and contados < antes:
            if nuevo[i].isdigit():
                contados += 1
            i += 1
        self.icursor(i)

    def _valido(self, nuevo):
        """Tk pregunta antes de cada tecla (o pegado) si el texto nuevo sirve."""
        if self._libre:
            return True
        if len(nuevo) > self.largo:
            self.bell()
            return False
        if self.permitidos is not None and any(c not in self.permitidos for c in nuevo):
            self.bell()
            return False
        return True

    def _sin_filtro(self, accion):
        self._libre = True
        try:
            accion()
        finally:
            self._libre = False

    def _entrar(self, evento=None):
        if self._con_pista:
            self._sin_filtro(lambda: self.delete(0, "end"))
            self.config(fg=TINTA)
            self._con_pista = False

    def _salir(self, evento=None):
        texto = tk.Entry.get(self)
        if texto and not self._con_pista and self.tipo == "monto":
            monto = N.leer_monto(texto)
            if monto:
                bonito = "{:,}".format(monto).replace(",", ".")
                self._sin_filtro(lambda: (self.delete(0, "end"), self.insert(0, bonito)))
        if not tk.Entry.get(self) and self.pista:
            self._sin_filtro(lambda: self.insert(0, self.pista))
            self.config(fg=PISTA)
            self._con_pista = True

    def valor(self):
        return "" if self._con_pista else tk.Entry.get(self).strip()

    def poner(self, texto):
        """Escribe un valor como si lo hubiera escrito la persona (mismo filtro).

        Lo unico que no se aplica es el largo maximo: un dato guardado de antes
        se muestra completo aunque hoy el maximo sea mas corto.
        """
        self._entrar()
        largo = self.largo
        self.largo = max(largo, len(str(texto)))
        try:
            self.delete(0, "end")
            self.insert(0, str(texto))
        finally:
            self.largo = largo
        try:
            tiene_el_foco = self.focus_get() is self
        except (KeyError, tk.TclError):
            tiene_el_foco = False        # el foco esta en un aviso de Windows
        if not tiene_el_foco:
            self._salir()

    def limpiar(self):
        self.poner("")


# ======================================================= pantalla de carga
class Presentacion(tk.Toplevel):
    """El logo al centro, el nombre del local y una barra que avanza."""

    def __init__(self, padre):
        tk.Toplevel.__init__(self, padre, bg=BLANCO)
        self.overrideredirect(True)             # sin barra de titulo
        try:
            self.attributes("-topmost", True)
        except tk.TclError:
            pass
        marco = tk.Frame(self, bg=BLANCO, highlightthickness=1, highlightbackground=LINEA)
        marco.pack(fill="both", expand=True)
        tk.Frame(marco, bg=VERDE, height=6).pack(fill="x")
        tk.Frame(marco, bg=ROJO_OSCURO, height=2).pack(fill="x")
        # El logo dando vuelta como una moneda, igual que en los demás
        # programas del local. Los cuadros vienen dibujados de antes: la
        # ventana no sabe de 3D, así que se cambia la imagen y listo.
        self.img = None
        self.cuadros = []
        self.lbl_logo = None
        try:
            import imagen_marca
            self.img = tk.PhotoImage(data=imagen_marca.INICIO)
            self.cuadros = [tk.PhotoImage(data=c)
                            for c in getattr(imagen_marca, "MONEDA", [])]
            self.lbl_logo = tk.Label(marco, image=self.img, bg=BLANCO)
            self.lbl_logo.pack(pady=(24, 10))
        except Exception:
            tk.Frame(marco, bg=BLANCO, height=24).pack()
        tk.Label(marco, text="Carnicería El Buen Corte", bg=BLANCO, fg=ROJO,
                 font=(FUENTE, 19, "bold italic")).pack()
        tk.Label(marco, text="LIBRO DE FIADOS  ·  LONCOCHE", bg=BLANCO, fg=SUAVE,
                 font=(FUENTE, 9, "bold")).pack(pady=(2, 18))
        self.ancho_barra = px(300)
        self.barra = tk.Canvas(marco, width=self.ancho_barra, height=px(6), bg="#ECE7E1",
                               highlightthickness=0, bd=0)
        self.barra.pack()
        self.relleno = self.barra.create_rectangle(0, 0, 0, px(6), fill=VERDE, width=0)
        self.lbl = tk.Label(marco, text="", bg=BLANCO, fg=SUAVE, font=(FUENTE, 10))
        self.lbl.pack(pady=(8, 0))
        tk.Label(marco, text="by %s  ·  versión %s" % (AUTOR, VERSION), bg=BLANCO, fg=PISTA,
                 font=(FUENTE, 8, "italic")).pack(side="bottom", pady=(0, 12))
        self.update_idletasks()
        ancho = max(px(440), self.winfo_reqwidth())
        alto = self.winfo_reqheight()
        self.geometry("%dx%d+%d+%d" % (ancho, alto,
                                       (self.winfo_screenwidth() - ancho) // 2,
                                       (self.winfo_screenheight() - alto) // 2))
        self.update()
        self._vuelta = -1
        if self.cuadros:
            self.after(700, self._girar)

    def _girar(self):
        """
        Una vuelta de moneda: de frente un rato, media vuelta rápida, y de
        nuevo de frente. Como la moneda no tiene revés (las dos caras son el
        mismo logo), nunca se lee nada al revés.
        """
        if not self.winfo_exists() or not self.lbl_logo:
            return
        try:
            if self._vuelta < 0:
                self.lbl_logo.config(image=self.img)
                self._vuelta = 0
                self.after(1400, self._girar)
            elif self._vuelta < len(self.cuadros):
                self.lbl_logo.config(image=self.cuadros[self._vuelta])
                self._vuelta += 1
                self.after(45, self._girar)
            else:
                self._vuelta = -1
                self.after(10, self._girar)
        except tk.TclError:
            pass                      # la pantalla de carga ya se cerró

    def paso(self, texto, porcentaje):
        self.lbl.config(text=texto)
        self.barra.coords(self.relleno, 0, 0,
                          self.ancho_barra * max(0, min(100, porcentaje)) / 100.0, px(6))
        self.update()


# ================================================================== ventana
class App(tk.Tk):
    def __init__(self, presentacion=False):
        tk.Tk.__init__(self)
        global ESCALA
        try:
            ESCALA = max(1.0, self.winfo_fpixels("1i") / 96.0)
        except tk.TclError:
            ESCALA = 1.0
        if sys.platform == "darwin":
            ESCALA = 1.0            # el Mac ya escala todo solo

        # Mientras se arma todo, la ventana queda escondida y se ve la
        # pantalla de carga con el logo.
        inicio = time.time()
        self._splash = None
        if presentacion:
            self.withdraw()
            self._icono()
            self._splash = Presentacion(self)
        self._paso("Abriendo el libro...", 12)

        self.datos = N.Datos()
        self._paso("Guardando la copia de seguridad del día...", 26)
        try:
            self.datos.respaldar()
        except Exception:
            pass
        self._paso("Preparando la ventana...", 40)

        self.title(TITULO)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        # En un notebook comun (1366 x 768) no sobra nada: se usa la pantalla
        # entera, y se achican un poco el panel de clientes y las filas.
        self.pantalla_chica = sw < px(1280) or sh < px(860)
        ancho = min(px(1200), sw - 40)
        alto = min(px(760), sh - px(130))           # que no quede bajo la barra de tareas
        self.geometry("%dx%d+%d+%d" % (ancho, alto, max(0, (sw - ancho) // 2),
                                       max(0, (sh - px(80) - alto) // 3)))
        self.minsize(min(px(900), ancho), min(px(560), alto))
        self._maximizar = self.pantalla_chica and sys.platform.startswith("win")
        if self._maximizar and not presentacion:
            self.state("zoomed")        # con presentacion se maximiza al mostrarla
        self.configure(bg=PAPEL)
        self._icono()

        self.sel = None                 # cliente abierto
        self.orden = "nombre"           # como se ordena la lista de clientes
        self.filtro = "pendientes"      # que compras se ven
        self._pintando = False
        self._aviso_id = None

        self._estilos()
        self._menu()
        self._cabecera()
        self._pie()
        cuerpo = tk.Frame(self, bg=PAPEL)
        cuerpo.pack(fill="both", expand=True)
        self._panel_clientes(cuerpo)
        der = tk.Frame(cuerpo, bg=PAPEL)
        der.pack(side="left", fill="both", expand=True)
        self._vista_inicio(der)
        self._vista_cliente(der)

        self._atajos()
        self.protocol("WM_DELETE_WINDOW", self.cerrar)
        self._paso("Conectando con internet...", 48)
        sincronizador.configurar(self.datos)
        self.sinc = sincronizador.Sincronizador(self.datos.ruta)
        self.sinc.start()
        self._version_nube = 0
        self.after(1500, self._mirar_nube)
        self._paso("Cargando clientes...", 52)
        self.nueva_version = None
        self.after(4000, self._revisar_version_sola)
        self.recargar_todo()
        self.mostrar_inicio()
        if self._splash is not None:
            self._terminar_presentacion(inicio)
        else:
            self.after(200, lambda: self.e_buscar.focus_set())
        self.after(1500, self.mostrar_novedades)

    # ------------------------------------------------------- pantalla de carga
    def _paso(self, texto, porcentaje):
        if self._splash is not None:
            self._splash.paso(texto, porcentaje)

    def _terminar_presentacion(self, inicio):
        """Completa la barra con calma y despues muestra la ventana."""
        try:
            duracion = float(os.environ.get("LIBRO_PRESENTACION_SEGUNDOS", "2.8"))
        except ValueError:
            duracion = 2.8
        pasos = [("Cargando compras y abonos...", 68), ("Revisando las cuentas...", 84),
                 ("Todo listo", 100)]
        resto = max(0.3, duracion - (time.time() - inicio))
        espera = int(resto * 1000 / (len(pasos) + 1))

        def seguir(i=0):
            if i < len(pasos):
                self._paso(*pasos[i])
                self.after(espera, lambda: seguir(i + 1))
            else:
                self.after(espera, self._mostrar_ventana)
        seguir()

    def _mostrar_ventana(self):
        if self._splash is not None:
            self._splash.destroy()
            self._splash = None
        self.deiconify()
        if self._maximizar:
            self.state("zoomed")
        self.lift()
        try:
            self.focus_force()
        except tk.TclError:
            pass
        self.after(150, lambda: self.e_buscar.focus_set())

    # ------------------------------------------------------------ apariencia
    def _icono(self):
        self.img_ventana = None
        try:
            import imagen_marca
            self.img_ventana = tk.PhotoImage(data=imagen_marca.VENTANA)
            self.iconphoto(True, self.img_ventana)
        except Exception:
            pass

    def _estilos(self):
        e = ttk.Style(self)
        try:
            e.theme_use("clam")
        except tk.TclError:
            pass
        e.configure(".", background=PAPEL, foreground=TINTA, font=(FUENTE, 10),
                    fieldbackground=BLANCO)
        e.configure("TNotebook", background=PAPEL, borderwidth=0, tabmargins=(0, 0, 0, 0))
        e.configure("TNotebook.Tab", padding=(px(18), px(8)), font=(FUENTE, 10, "bold"),
                    background=PAPEL, foreground=SUAVE, borderwidth=0)
        e.map("TNotebook.Tab", background=[("selected", BLANCO)],
              foreground=[("selected", ROJO)])
        e.configure("TFrame", background=PAPEL)
        e.configure("Blanco.TCheckbutton", background=BLANCO, foreground=SUAVE,
                    font=(FUENTE, 9))
        e.map("Blanco.TCheckbutton", background=[("active", BLANCO)])
        e.configure("Treeview", rowheight=px(28 if self.pantalla_chica else 30),
                    fieldbackground=BLANCO,
                    background=BLANCO, font=(FUENTE, 10), borderwidth=0)
        e.configure("Treeview.Heading", font=(FUENTE, 9, "bold"),
                    background=TINTA, foreground=PAPEL, padding=(px(6), px(7)),
                    borderwidth=0, relief="flat")
        e.map("Treeview.Heading", background=[("active", "#3B332F")])
        e.map("Treeview", background=[("selected", ROJO)],
              foreground=[("selected", BLANCO)])
        e.configure("Clientes.Treeview", rowheight=px(30 if self.pantalla_chica else 34),
                    font=(FUENTE, 11))
        e.configure("Vertical.TScrollbar", background=PAPEL, troughcolor=BLANCO,
                    borderwidth=0, arrowcolor=SUAVE)

    def _menu(self):
        barra = tk.Menu(self)
        archivo = tk.Menu(barra, tearoff=0)
        archivo.add_command(label="Nuevo cliente", accelerator="Ctrl+N",
                            command=self.nuevo_cliente)
        archivo.add_command(label="Buscar cliente", accelerator="Ctrl+B",
                            command=self.ir_a_buscar)
        archivo.add_separator()
        archivo.add_command(label="Cuenta del local (compartir con el celular)...",
                            command=self.cuenta_del_local)
        archivo.add_command(label="Quién puede entrar (usuarios)...",
                            command=self.usuarios_del_local)
        archivo.add_command(label="Clave de administrador...",
                            command=self.clave_de_administrador)
        archivo.add_separator()
        archivo.add_command(label="Guardar una copia de seguridad...",
                            command=self.copia_manual)
        archivo.add_command(label="Restaurar desde una copia...",
                            command=self.restaurar_copia)
        archivo.add_command(label="Abrir la carpeta de datos",
                            command=self.abrir_carpeta_datos)
        archivo.add_separator()
        archivo.add_command(label="Salir", command=self.cerrar)
        barra.add_cascade(label="Archivo", menu=archivo)
        cliente = tk.Menu(barra, tearoff=0)
        cliente.add_command(label="Anotar lo que lleva", command=self._foco_anotar)
        cliente.add_command(label="Abonar / recibir pago...", accelerator="Ctrl+R",
                            command=self.recibir_pago)
        cliente.add_command(label="Pagó todo", command=self.pago_todo)
        cliente.add_separator()
        cliente.add_command(label="Estado de cuenta (imprimir)", accelerator="Ctrl+P",
                            command=self.imprimir_estado)
        cliente.add_command(label="Mandar por WhatsApp", command=self.whatsapp)
        cliente.add_command(label="Editar datos...", command=self.editar_cliente)
        cliente.add_separator()
        cliente.add_command(label="Volver al resumen", accelerator="Esc",
                            command=self.mostrar_inicio)
        barra.add_cascade(label="Cliente", menu=cliente)
        cobranza = tk.Menu(barra, tearoff=0)
        cobranza.add_command(label="A quién hay que cobrarle hoy...", accelerator="Ctrl+K",
                             command=self.cobranzas_de_hoy)
        barra.add_cascade(label="Cobranza", menu=cobranza)
        ayuda = tk.Menu(barra, tearoff=0)
        ayuda.add_command(label="Buscar actualización...",
                          command=lambda: self.buscar_actualizacion(True))
        ayuda.add_separator()
        ayuda.add_command(label="Cómo se usa", command=self.como_se_usa)
        ayuda.add_command(label="Acerca de", command=self.acerca_de)
        barra.add_cascade(label="Ayuda", menu=ayuda)
        self.config(menu=barra)

    def _cabecera(self):
        barra = tk.Frame(self, bg=BLANCO)
        barra.pack(fill="x", side="top")

        # El logo del local.
        self.img_marca = None
        self.cuadros_marca = []
        try:
            import imagen_marca
            self.img_marca = tk.PhotoImage(data=imagen_marca.CABECERA)
            self.cuadros_marca = [tk.PhotoImage(data=c)
                                  for c in getattr(imagen_marca, "MONEDA_CHICA", [])]
            self.logo_cabecera = tk.Label(barra, image=self.img_marca, bg=BLANCO,
                                          cursor="hand2")
            self.logo_cabecera.pack(side="left", padx=(16, 0), pady=6)
            self.logo_cabecera.bind("<Button-1>", lambda e: self.mostrar_inicio())
            self._vuelta_marca = -1
            self.after(6000, self._girar_marca)
        except Exception:
            pass                      # sin la imagen la ventana igual sirve


        cont = tk.Frame(barra, bg=BLANCO)
        cont.pack(side="left", padx=12, pady=6)
        tk.Label(cont, text="El Buen Corte", bg=BLANCO, fg=ROJO,
                 font=(FUENTE, 19, "bold italic")).pack(anchor="w")
        tk.Label(cont, text="LONCOCHE  ·  LIBRO DE FIADOS", bg=BLANCO, fg=SUAVE,
                 font=(FUENTE, 8, "bold")).pack(anchor="w", pady=(1, 0))

        derecha = tk.Frame(barra, bg=BLANCO)
        derecha.pack(side="right", padx=22, pady=5)
        tk.Label(derecha, text="POR COBRAR EN TOTAL", bg=BLANCO, fg=SUAVE,
                 font=(FUENTE, 8, "bold")).pack(anchor="e")
        self.lbl_por_cobrar = tk.Label(derecha, text="$0", bg=BLANCO, fg=ROJO_OSCURO,
                                       font=(FUENTE, 20, "bold"), cursor="hand2")
        self.lbl_por_cobrar.pack(anchor="e")
        self.lbl_por_cobrar.bind("<Button-1>", lambda e: self.mostrar_inicio())
        self.lbl_autor = tk.Label(derecha, text="by %s" % AUTOR, bg=BLANCO, fg=ROJO,
                                  font=(FUENTE, 9, "bold italic"))
        self.lbl_autor.pack(anchor="e")
        # Las franjas del logo: verde del anillo y rojo de las cintas.
        tk.Frame(self, bg=VERDE, height=4).pack(fill="x")
        tk.Frame(self, bg=ROJO_OSCURO, height=2).pack(fill="x")

    def _girar_marca(self):
        """
        El logo de la cabecera da una vuelta cada tanto, como una moneda.

        Es lo mismo que hacen la cartelera y el mantenedor de balanzas: casi
        todo el rato quieto, y de vez en cuando una vuelta.
        """
        try:
            if self._vuelta_marca < 0:
                self.logo_cabecera.config(image=self.img_marca)
                self._vuelta_marca = 0
                self.after(9000, self._girar_marca)       # quieto un buen rato
            elif self._vuelta_marca < len(self.cuadros_marca):
                self.logo_cabecera.config(image=self.cuadros_marca[self._vuelta_marca])
                self._vuelta_marca += 1
                self.after(45, self._girar_marca)
            else:
                self._vuelta_marca = -1
                self.after(10, self._girar_marca)
        except tk.TclError:
            pass                      # la ventana ya se cerró

    def _pie(self):
        pie = tk.Frame(self, bg=BLANCO, highlightthickness=0)
        pie.pack(fill="x", side="bottom")
        tk.Frame(pie, bg=LINEA, height=1).pack(fill="x", side="top")
        self.lbl_aviso = tk.Label(pie, text="", bg=BLANCO, fg=VERDE, anchor="w",
                                  font=(FUENTE, 10, "bold"))
        self.lbl_aviso.pack(side="left", padx=16, pady=5)
        self.lbl_respaldo = tk.Label(pie, text="", bg=BLANCO, fg=SUAVE,
                                     font=(FUENTE, 8), cursor="hand2")
        self.lbl_respaldo.pack(side="right", padx=16)
        self.lbl_respaldo.bind("<Button-1>", lambda e: self.abrir_carpeta_datos())
        self.lbl_nube = tk.Label(pie, text="", bg=BLANCO, fg=SUAVE,
                                 font=(FUENTE, 8, "bold"), cursor="hand2")
        self.lbl_nube.pack(side="right", padx=(0, 8))
        self.lbl_nube.bind("<Button-1>", lambda e: self.cuenta_del_local())
        self.lbl_version = tk.Label(pie, text="", bg=BLANCO, fg=ROJO,
                                    font=(FUENTE, 8, "bold"), cursor="hand2")
        self.lbl_version.pack(side="right", padx=(0, 10))
        self.lbl_version.bind("<Button-1>", lambda e: self.buscar_actualizacion())

    def _atajos(self):
        for tecla, accion in (("n", self.nuevo_cliente), ("b", self.ir_a_buscar),
                              ("f", self.ir_a_buscar), ("r", self.recibir_pago),
                              ("p", self.imprimir_estado), ("k", self.cobranzas_de_hoy)):
            # En minuscula y en mayuscula, por si esta el Bloq Mayus puesto.
            for t in (tecla, tecla.upper()):
                self.bind_all("<Control-%s>" % t, lambda e, a=accion: (a(), "break")[1])
        self.bind("<Escape>", lambda e: self.mostrar_inicio())

    # ======================================================== lista CLIENTES
    def _panel_clientes(self, padre):
        izq = tk.Frame(padre, bg=BLANCO, width=px(262 if self.pantalla_chica else 300))
        izq.pack(side="left", fill="y")
        izq.pack_propagate(False)
        tk.Frame(padre, bg=LINEA, width=1).pack(side="left", fill="y")

        arriba = tk.Frame(izq, bg=BLANCO)
        arriba.pack(fill="x", padx=(14, 4), pady=(10, 6))
        tk.Label(arriba, text="CLIENTES", bg=BLANCO, fg=SUAVE,
                 font=(FUENTE, 9, "bold")).pack(side="left")
        self.lbl_n_clientes = tk.Label(arriba, text="", bg=BLANCO, fg=SUAVE,
                                       font=(FUENTE, 9))
        self.lbl_n_clientes.pack(side="left", padx=(6, 0))
        Boton(arriba, "Ver resumen", self.mostrar_inicio, "link", "chico").pack(side="right")

        self.e_buscar = Campo(izq, pista="Buscar por nombre o teléfono...", tam=11, largo=60)
        self.e_buscar.pack(fill="x", padx=14, ipady=px(6))
        self.e_buscar.bind("<KeyRelease>", self._al_buscar)
        self.e_buscar.bind("<Return>", self._buscar_enter)
        self.e_buscar.bind("<Down>", self._buscar_bajar)

        self.btn_nuevo = Boton(izq, "+   Nuevo cliente", self.nuevo_cliente, "rojo")
        self.btn_nuevo.pack(fill="x", padx=14, pady=(10, 10))

        abajo = tk.Frame(izq, bg=BLANCO)
        abajo.pack(side="bottom", fill="x", padx=10, pady=(4, 10))
        self.var_solo_deben = tk.BooleanVar(value=False)
        self.var_archivados = tk.BooleanVar(value=False)
        ttk.Checkbutton(abajo, text="Solo los que deben", variable=self.var_solo_deben,
                        style="Blanco.TCheckbutton",
                        command=self.recargar_clientes).pack(anchor="w")
        ttk.Checkbutton(abajo, text="Mostrar archivados", variable=self.var_archivados,
                        style="Blanco.TCheckbutton",
                        command=self.recargar_clientes).pack(anchor="w")

        marco = tk.Frame(izq, bg=BLANCO)
        marco.pack(fill="both", expand=True, padx=(14, 6))
        self.tv_cli = ttk.Treeview(marco, columns=("nombre", "debe"), show="headings",
                                   selectmode="browse", style="Clientes.Treeview")
        self.tv_cli.heading("nombre", text="Nombre  ▲", anchor="w",
                            command=lambda: self._ordenar("nombre"))
        self.tv_cli.heading("debe", text="Debe", anchor="e",
                            command=lambda: self._ordenar("deuda"))
        # Angostas a proposito: el nombre se estira solo y "Debe" nunca se corta.
        self.tv_cli.column("nombre", width=px(110), stretch=True, anchor="w")
        self.tv_cli.column("debe", width=px(84), stretch=False, anchor="e")
        self.tv_cli.tag_configure("aldia", foreground=SUAVE)
        self.tv_cli.tag_configure("debe", foreground=TINTA)
        self.tv_cli.tag_configure("archivado", foreground=PISTA)
        sb = ttk.Scrollbar(marco, orient="vertical", command=self.tv_cli.yview)
        self.tv_cli.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tv_cli.pack(side="left", fill="both", expand=True)
        self.tv_cli.bind("<<TreeviewSelect>>", self._al_elegir_cliente)
        self.tv_cli.bind("<Return>", lambda e: self._foco_anotar())

        self.lbl_sin_resultados = tk.Label(izq, text="", bg=BLANCO, fg=SUAVE,
                                           font=(FUENTE, 9), wraplength=px(260),
                                           justify="left")

    def _ordenar(self, por):
        self.orden = por
        self.tv_cli.heading("nombre", text="Nombre  ▲" if por == "nombre" else "Nombre")
        self.tv_cli.heading("debe", text="Debe  ▼" if por == "deuda" else "Debe")
        self.recargar_clientes()

    def _al_buscar(self, evento=None):
        if evento is not None and evento.keysym in ("Return", "Down", "Up", "Tab"):
            return
        self.recargar_clientes()

    def _buscar_enter(self, evento=None):
        hijos = self.tv_cli.get_children()
        if len(hijos) == 1:
            self.abrir_cliente(hijos[0])
            self._foco_anotar()
        elif not hijos and self.e_buscar.valor():
            self.nuevo_cliente(self.e_buscar.valor())
        return "break"

    def _buscar_bajar(self, evento=None):
        hijos = self.tv_cli.get_children()
        if hijos:
            self.tv_cli.focus_set()
            self.tv_cli.focus(hijos[0])
            self.tv_cli.selection_set(hijos[0])
        return "break"

    def _al_elegir_cliente(self, evento=None):
        if self._pintando:
            return
        sel = self.tv_cli.selection()
        # El aviso de seleccion llega despues, tambien cuando la marcamos
        # nosotros; si ya esta abierto ese cliente no hay nada que hacer.
        if sel and sel[0] != self.sel:
            self.abrir_cliente(sel[0])

    def ir_a_buscar(self):
        self.e_buscar.focus_set()
        self.e_buscar.select_range(0, "end")

    # ====================================================== vista de INICIO
    def _vista_inicio(self, padre):
        v = self.vista_inicio = tk.Frame(padre, bg=PAPEL)
        v.place(relx=0, rely=0, relwidth=1, relheight=1)

        arriba = tk.Frame(v, bg=PAPEL)
        arriba.pack(fill="x", padx=26, pady=(20, 10))
        self.img_inicio = None
        try:
            import imagen_marca
            self.img_inicio = tk.PhotoImage(data=imagen_marca.INICIO)
            if self.winfo_screenheight() < px(900):       # pantalla chica: logo a la mitad
                self.img_inicio = self.img_inicio.subsample(2, 2)
            tk.Label(arriba, image=self.img_inicio, bg=PAPEL).pack(side="left")
        except Exception:
            pass
        textos = tk.Frame(arriba, bg=PAPEL)
        textos.pack(side="left", padx=22, fill="y")
        tk.Label(textos, text="Libro de Fiados", bg=PAPEL, fg=TINTA,
                 font=(FUENTE, 26, "bold")).pack(anchor="w", pady=(18, 0))
        tk.Label(textos, text="Carnicería El Buen Corte  ·  Loncoche", bg=PAPEL,
                 fg=ROJO, font=(FUENTE, 13, "bold italic")).pack(anchor="w")
        self.lbl_hoy = tk.Label(textos, text="", bg=PAPEL, fg=SUAVE, font=(FUENTE, 11))
        self.lbl_hoy.pack(anchor="w", pady=(6, 0))

        tarjetas = tk.Frame(v, bg=PAPEL)
        tarjetas.pack(fill="x", padx=26, pady=(6, 14))
        self.tarjetas = {}
        for i, (clave, rotulo, color) in enumerate([
                ("por_cobrar", "POR COBRAR", ROJO_OSCURO),
                ("deben", "CLIENTES QUE DEBEN", TINTA),
                ("fiado_mes", "FIADO ESTE MES", AMBAR),
                ("cobrado_mes", "COBRADO ESTE MES", VERDE)]):
            t = tk.Frame(tarjetas, bg=BLANCO, highlightthickness=1,
                         highlightbackground=LINEA)
            t.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 10, 0))
            tarjetas.columnconfigure(i, weight=1, uniform="t")
            tk.Frame(t, bg=color, height=4).pack(fill="x")
            r = tk.Label(t, text=rotulo, bg=BLANCO, fg=SUAVE, font=(FUENTE, 8, "bold"))
            r.pack(anchor="w", padx=14, pady=(10, 0))
            n = tk.Label(t, text="", bg=BLANCO, fg=color, font=(FUENTE, 20, "bold"))
            n.pack(anchor="w", padx=14, pady=(0, 12))
            self.tarjetas[clave] = (r, n)

        # Los que mas deben
        self.caja_mayores = tk.Frame(v, bg=PAPEL)
        self.caja_mayores.pack(fill="both", expand=True, padx=26, pady=(0, 8))
        enc = tk.Frame(self.caja_mayores, bg=PAPEL)
        enc.pack(fill="x", pady=(0, 6))
        tk.Label(enc, text="LOS QUE DEBEN, DE MAYOR A MENOR", bg=PAPEL, fg=SUAVE,
                 font=(FUENTE, 9, "bold")).pack(side="left")
        tk.Label(enc, text="Doble clic para abrir su hoja", bg=PAPEL, fg=PISTA,
                 font=(FUENTE, 9)).pack(side="right")
        self.btn_cobranzas = Boton(enc, "Cobrar a los atrasados", self.cobranzas_de_hoy,
                                   "claro", "chico")
        self.btn_cobranzas.pack(side="right", padx=(0, 14))
        marco = tk.Frame(self.caja_mayores, bg=BLANCO, highlightthickness=1,
                         highlightbackground=LINEA)
        marco.pack(fill="both", expand=True)
        cols = ("nombre", "debe", "pend", "desde", "pago")
        self.tv_mayores = ttk.Treeview(marco, columns=cols, show="headings",
                                       selectmode="browse")
        for c, t, a, al in zip(cols, ("Cliente", "Debe", "Sin pagar", "Debe desde",
                                      "Último pago"),
                               (160, 90, 76, 150, 96), ("w", "e", "center", "w", "w")):
            self.tv_mayores.heading(c, text=t, anchor=al)
            self.tv_mayores.column(c, width=px(a), minwidth=px(50), anchor=al,
                                   stretch=(c in ("nombre", "desde")))
        self.tv_mayores.tag_configure("viejo", foreground=ROJO_OSCURO)
        sb = ttk.Scrollbar(marco, orient="vertical", command=self.tv_mayores.yview)
        self.tv_mayores.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tv_mayores.pack(side="left", fill="both", expand=True)
        self.tv_mayores.bind("<Double-1>", self._abrir_mayor)
        self.tv_mayores.bind("<Return>", self._abrir_mayor)

        # Primera vez: todavia no hay clientes.
        self.caja_bienvenida = tk.Frame(v, bg=BLANCO, highlightthickness=1,
                                        highlightbackground=LINEA)
        tk.Label(self.caja_bienvenida, text="Todavía no hay clientes en el libro",
                 bg=BLANCO, fg=TINTA, font=(FUENTE, 15, "bold")).pack(pady=(26, 6))
        tk.Label(self.caja_bienvenida, bg=BLANCO, fg=SUAVE, font=(FUENTE, 11),
                 justify="center",
                 text="Agrega a cada persona a la que le fías. Cada una tiene su propia\n"
                      "hoja, donde anotas lo que lleva y vas marcando lo que paga.").pack()
        Boton(self.caja_bienvenida, "+   Agregar el primer cliente", self.nuevo_cliente,
              "rojo", "grande").pack(pady=(18, 28))

    def _abrir_mayor(self, evento=None):
        sel = self.tv_mayores.selection()
        if sel and sel[0] != "nadie":
            self.abrir_cliente(sel[0])
            self._foco_anotar()

    def mostrar_inicio(self):
        if self.grab_current() is not None:
            return                      # hay un dialogo abierto
        self.sel = None
        self._pintando = True
        self.tv_cli.selection_remove(self.tv_cli.selection())
        self._pintando = False
        self.pintar_inicio()
        self.vista_inicio.tkraise()

    def pintar_inicio(self):
        r = self.datos.resumen()
        self.lbl_hoy.config(text="Hoy es " + N.fecha_larga(date.today().isoformat()))
        self.tarjetas["por_cobrar"][1].config(text=N.pesos(r["por_cobrar"]))
        self.tarjetas["deben"][1].config(
            text="%d de %d" % (r["deben"], r["clientes"]) if r["clientes"] else "0")
        self.tarjetas["fiado_mes"][1].config(text=N.pesos(r["fiado_mes"]))
        self.tarjetas["cobrado_mes"][1].config(text=N.pesos(r["cobrado_mes"]))

        if r["clientes"] == 0:
            self.caja_mayores.pack_forget()
            self.caja_bienvenida.pack(fill="x", padx=26, pady=(4, 8))
            return
        self.caja_bienvenida.pack_forget()
        self.caja_mayores.pack(fill="both", expand=True, padx=26, pady=(0, 8))
        self.tv_mayores.delete(*self.tv_mayores.get_children())
        for c in r["mayores"]:
            dias = N.dias_desde(c["mas_antigua"])
            desde = "%s  (%s)" % (N.fecha_corta(c["mas_antigua"]),
                                  N.hace_cuanto(c["mas_antigua"]))
            pago = N.fecha_corta(c["ultimo_pago"]) if c["ultimo_pago"] else "nunca"
            self.tv_mayores.insert("", "end", iid=str(c["id"]),
                                   tags=("viejo",) if dias > 30 else (),
                                   values=(c["nombre"], N.pesos(c["deuda"]),
                                           c["pendientes"], desde, pago))
        porcobrar = len(self.datos.cobranzas())
        self.btn_cobranzas.config(
            text="Cobrar a los atrasados  (%d)" % porcobrar if porcobrar
            else "Cobrar a los atrasados")
        self.btn_cobranzas.estilo("rojo" if porcobrar else "claro")
        if not r["mayores"]:
            self.tv_mayores.insert("", "end", iid="nadie", values=(
                "Nadie debe nada. Todas las cuentas están al día.", "", "", "", ""))

    # ===================================================== vista de CLIENTE
    def _vista_cliente(self, padre):
        v = self.vista_cliente = tk.Frame(padre, bg=PAPEL)
        v.place(relx=0, rely=0, relwidth=1, relheight=1)

        # -- ficha: quien es y cuanto debe
        ficha = tk.Frame(v, bg=BLANCO, highlightthickness=1, highlightbackground=LINEA)
        ficha.pack(fill="x", padx=18, pady=(12, 10))
        arriba = tk.Frame(ficha, bg=BLANCO)
        arriba.pack(fill="x", padx=18, pady=(10, 0))
        # Lo que debe se arma primero: asi, si falta espacio, nunca se corta.
        der = tk.Frame(arriba, bg=BLANCO)
        der.pack(side="right", anchor="n")
        self.lbl_debe_rot = tk.Label(der, text="DEBE", bg=BLANCO, fg=SUAVE,
                                     font=(FUENTE, 9, "bold"))
        self.lbl_debe_rot.pack(anchor="e")
        self.lbl_deuda = tk.Label(der, text="", bg=BLANCO, fg=ROJO_OSCURO,
                                  font=(FUENTE, 28, "bold"))
        self.lbl_deuda.pack(anchor="e")
        self.lbl_deuda_det = tk.Label(der, text="", bg=BLANCO, fg=SUAVE,
                                      font=(FUENTE, 9))
        self.lbl_deuda_det.pack(anchor="e")
        izq = tk.Frame(arriba, bg=BLANCO)
        izq.pack(side="left", fill="x", expand=True, anchor="n")
        self.lbl_nombre = tk.Label(izq, text="", bg=BLANCO, fg=TINTA, anchor="w",
                                   font=(FUENTE, 20, "bold"))
        self.lbl_nombre.pack(anchor="w", fill="x")
        self.lbl_datos = tk.Label(izq, text="", bg=BLANCO, fg=SUAVE, anchor="w",
                                  font=(FUENTE, 10), justify="left")
        self.lbl_datos.pack(anchor="w", fill="x")
        self.lbl_archivado = tk.Label(izq, text="", bg=AMBAR_CLARO, fg=AMBAR,
                                      font=(FUENTE, 9, "bold"), padx=10, pady=4)

        abajo = tk.Frame(ficha, bg=BLANCO)
        abajo.pack(fill="x", padx=18, pady=(8, 12))
        bots = tk.Frame(abajo, bg=BLANCO)
        bots.pack(side="right")
        self.btn_pagar_todo = Boton(bots, "Pagó todo", self.pago_todo, "claro")
        self.btn_pagar_todo.pack(side="left", padx=(0, 8))
        self.btn_recibir = Boton(bots, "ABONAR", self.recibir_pago, "verde")
        self.btn_recibir.pack(side="left")
        acciones = tk.Frame(abajo, bg=BLANCO)
        acciones.pack(side="left")
        Boton(acciones, "Editar", self.editar_cliente, "claro",
              "chico").pack(side="left", padx=(0, 6))
        Boton(acciones, "Imprimir cuenta", self.imprimir_estado,
              "claro", "chico").pack(side="left", padx=(0, 6))
        self.btn_whatsapp = Boton(acciones, "WhatsApp", self.whatsapp, "claro", "chico")
        self.btn_whatsapp.pack(side="left", padx=(0, 6))
        self.btn_quitar = Boton(acciones, "Quitar", self.quitar_cliente, "claro", "chico")
        self.btn_quitar.pack(side="left")

        # -- anotar: la fila del dia a dia
        an = tk.Frame(v, bg=BLANCO, highlightthickness=1, highlightbackground=LINEA)
        an.pack(fill="x", padx=18, pady=(0, 10))
        tk.Frame(an, bg=ROJO, width=5).pack(side="left", fill="y")
        f = tk.Frame(an, bg=BLANCO)
        f.pack(side="left", fill="x", expand=True, padx=14, pady=(8, 10))
        titulo = tk.Frame(f, bg=BLANCO)
        titulo.grid(row=0, column=0, columnspan=4, sticky="we", pady=(0, 2))
        tk.Label(titulo, text="ANOTAR LO QUE LLEVA", bg=BLANCO, fg=ROJO,
                 font=(FUENTE, 9, "bold")).pack(side="left")
        self.lbl_ayuda_anotar = tk.Label(
            titulo, text="Enter pasa al siguiente y anota   ·   Los puntos de los miles "
                         "se marcan solos",
            bg=BLANCO, fg=PISTA, font=(FUENTE, 8))
        self.lbl_ayuda_anotar.pack(side="right")
        cf = tk.Frame(f, bg=BLANCO)
        cf.grid(row=1, column=0, sticky="w")
        tk.Label(cf, text="Fecha", bg=BLANCO, fg=SUAVE, font=(FUENTE, 9)).pack(side="left")
        self.lbl_fecha_ok = tk.Label(cf, text="", bg=BLANCO, fg=SUAVE, font=(FUENTE, 8))
        self.lbl_fecha_ok.pack(side="left", padx=(6, 0))
        for col, texto in ((1, "Qué lleva"), (2, "Monto")):
            tk.Label(f, text=texto, bg=BLANCO, fg=SUAVE, font=(FUENTE, 9)).grid(
                row=1, column=col, sticky="w", padx=(0, 10))
        self.e_fecha = Campo(f, pista="hoy", ancho=11, tam=12, largo=30)
        self.e_fecha.grid(row=2, column=0, sticky="we", padx=(0, 10), ipady=px(5))
        self.e_detalle = Campo(f, pista="Ej: 1 kg de molida, 2 chuletas", ancho=26, tam=12,
                               largo=80)
        self.e_detalle.grid(row=2, column=1, sticky="we", padx=(0, 10), ipady=px(5))
        self.e_monto = Campo(f, pista="$", ancho=10, tam=12, tipo="monto")
        self.e_monto.grid(row=2, column=2, sticky="we", padx=(0, 10), ipady=px(5))
        self.btn_anotar = Boton(f, "ANOTAR", self.anotar, "rojo")
        self.btn_anotar.grid(row=2, column=3, sticky="ns")
        f.columnconfigure(1, weight=1)
        self.e_fecha.bind("<KeyRelease>", self._revisar_fecha)
        self.e_fecha.bind("<FocusOut>", self._revisar_fecha, add="+")
        self.e_fecha.bind("<Return>", lambda e: (self.e_detalle.focus_set(), "break")[1])
        self.e_detalle.bind("<Return>", lambda e: (self.e_monto.focus_set(), "break")[1])
        self.e_monto.bind("<Return>", lambda e: (self.anotar(), "break")[1])

        # -- compras y pagos
        self.nb = ttk.Notebook(v)
        self.nb.pack(fill="both", expand=True, padx=18, pady=(0, 10))
        self._tab_compras()
        self._tab_pagos()

    def _tab_compras(self):
        p = tk.Frame(self.nb, bg=BLANCO)
        self.nb.add(p, text="  Compras  ")
        self.tab_compras = p

        barra = tk.Frame(p, bg=BLANCO)
        barra.pack(fill="x", padx=12, pady=(10, 8))
        tk.Label(barra, text="Ver:", bg=BLANCO, fg=SUAVE, font=(FUENTE, 9)).pack(
            side="left", padx=(0, 6))
        self.btn_filtros = {}
        for clave, texto in (("pendientes", "Por pagar"), ("todas", "Todas"),
                             ("pagadas", "Pagadas")):
            b = Boton(barra, texto, lambda c=clave: self.cambiar_filtro(c), "claro", "chico")
            b.pack(side="left", padx=(0, 4))
            self.btn_filtros[clave] = b
        tk.Label(barra, text="Clic en  ☐ Pagar  y queda pagada · en la fila del mes, paga el mes entero",
                 bg=BLANCO, fg=PISTA, font=(FUENTE, 9)).pack(side="right")

        marco = tk.Frame(p, bg=BLANCO)
        marco.pack(fill="both", expand=True, padx=12)
        cols = ("chk", "fecha", "detalle", "monto", "falta", "estado")
        # Arbol, no lista: cada mes es una rama con sus compras adentro. En el
        # local anotaban "Pedrito enero" y "Pedrito febrero" como dos clientes
        # para saber de que mes venia la deuda; con los meses separados, basta
        # un Pedrito.
        self.tv_compras = ttk.Treeview(marco, columns=cols, show="tree headings",
                                       selectmode="extended")
        self.tv_compras.heading("#0", text="Mes", anchor="w")
        self.tv_compras.column("#0", width=px(150), minwidth=px(110), stretch=False)
        for c, t, a, al in zip(cols,
                               ("Pagado", "Fecha", "Qué llevó", "Monto", "Falta", "Estado"),
                               (100, 92, 190, 88, 88, 136),
                               ("w", "center", "w", "e", "e", "w")):
            self.tv_compras.heading(c, text=t, anchor=al)
            self.tv_compras.column(c, width=px(a), minwidth=px(60), anchor=al,
                                   stretch=(c == "detalle"))
        self.tv_compras.tag_configure("pagada", foreground="#4E7A5E", background="#F4F9F5")
        self.tv_compras.tag_configure("parcial", foreground=AMBAR, background=AMBAR_CLARO)
        self.tv_compras.tag_configure("vacio", foreground=PISTA)
        # La fila del mes va en negrita para que se despegue de sus compras.
        self.tv_compras.tag_configure("mes", font=(FUENTE, 10, "bold"))
        self.tv_compras.tag_configure("mes_pagado", font=(FUENTE, 10, "bold"),
                                      foreground="#4E7A5E", background="#F4F9F5")
        sb = ttk.Scrollbar(marco, orient="vertical", command=self.tv_compras.yview)
        self.tv_compras.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tv_compras.pack(side="left", fill="both", expand=True)
        self.tv_compras.bind("<Button-1>", self._clic_en_compra)
        self.tv_compras.bind("<Double-1>", self._doble_clic_en_compra)
        self.tv_compras.bind("<space>", lambda e: (self.cambiar_pagada(), "break")[1])
        self.tv_compras.bind("<Delete>", lambda e: self.borrar_compra())
        self.tv_compras.bind("<<TreeviewSelect>>", lambda e: self._botones_compra())

        abajo = tk.Frame(p, bg=BLANCO)
        abajo.pack(fill="x", padx=12, pady=10)
        self.btn_pagada = Boton(abajo, "✓  Marcar pagada", self.marcar_pagadas,
                                "verde", "chico")
        self.btn_pagada.pack(side="left", padx=(0, 6))
        self.btn_pendiente = Boton(abajo, "Volver a pendiente", self.marcar_pendientes,
                                   "claro", "chico")
        self.btn_pendiente.pack(side="left", padx=(0, 6))
        self.btn_editar_compra = Boton(abajo, "Corregir", self.editar_compra,
                                       "claro", "chico")
        self.btn_editar_compra.pack(side="left", padx=(0, 6))
        self.btn_borrar_compra = Boton(abajo, "Borrar", self.borrar_compra,
                                       "claro", "chico")
        self.btn_borrar_compra.pack(side="left")
        self.lbl_total_vista = tk.Label(abajo, text="", bg=BLANCO, fg=SUAVE,
                                        font=(FUENTE, 10))
        self.lbl_total_vista.pack(side="right")

    def _tab_pagos(self):
        p = tk.Frame(self.nb, bg=BLANCO)
        self.nb.add(p, text="  Pagos y abonos  ")
        self.tab_pagos = p
        tk.Label(p, text="Cada vez que el cliente entregó plata (un abono o el pago "
                         "completo), y a qué compras se descontó.", bg=BLANCO, fg=SUAVE,
                 font=(FUENTE, 9)).pack(
            anchor="w", padx=12, pady=(10, 8))
        marco = tk.Frame(p, bg=BLANCO)
        marco.pack(fill="both", expand=True, padx=12)
        cols = ("fecha", "monto", "nota", "aplicado")
        self.tv_pagos = ttk.Treeview(marco, columns=cols, show="headings",
                                     selectmode="browse")
        for c, t, a, al in zip(cols, ("Fecha", "Entregó", "Nota", "Se descontó de"),
                               (92, 90, 140, 260), ("center", "e", "w", "w")):
            self.tv_pagos.heading(c, text=t, anchor=al)
            self.tv_pagos.column(c, width=px(a), minwidth=px(60), anchor=al,
                                 stretch=(c == "aplicado"))
        self.tv_pagos.tag_configure("vacio", foreground=PISTA)
        sb = ttk.Scrollbar(marco, orient="vertical", command=self.tv_pagos.yview)
        self.tv_pagos.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tv_pagos.pack(side="left", fill="both", expand=True)
        self.tv_pagos.bind("<<TreeviewSelect>>", lambda e: self._botones_pago())
        self.tv_pagos.bind("<Delete>", lambda e: self.deshacer_pago())
        abajo = tk.Frame(p, bg=BLANCO)
        abajo.pack(fill="x", padx=12, pady=10)
        self.btn_deshacer = Boton(abajo, "Deshacer", self.deshacer_pago, "claro", "chico")
        self.btn_deshacer.pack(side="left")
        tk.Label(abajo, text="Si se anotó por error, deshacerlo deja otra vez "
                             "pendiente lo que cubría.",
                 bg=BLANCO, fg=PISTA, font=(FUENTE, 9)).pack(side="left", padx=10)

    # ---------------------------------------------------------- abrir/pintar
    def abrir_cliente(self, cid):
        cambio = cid != self.sel
        self.sel = cid
        if cambio:
            self.filtro = "pendientes"
            self.e_detalle.limpiar()
            self.e_monto.limpiar()
            self.e_fecha.limpiar()
            self._revisar_fecha()
            self.nb.select(self.tab_compras)
        self._marcar_en_lista()
        self.pintar_cliente()
        self.vista_cliente.tkraise()

    def _foco_anotar(self):
        if self.sel is not None and self.grab_current() is None:
            self.e_detalle.focus_set()

    def _marcar_en_lista(self):
        self._pintando = True
        try:
            iid = str(self.sel) if self.sel is not None else None
            if iid and self.tv_cli.exists(iid):
                self.tv_cli.selection_set(iid)
                self.tv_cli.see(iid)
            else:
                self.tv_cli.selection_remove(self.tv_cli.selection())
        finally:
            self._pintando = False

    def pintar_cliente(self):
        cl = self.datos.cliente(self.sel)
        if not cl:
            self.sel = None
            return self.mostrar_inicio()
        self._cl = cl
        self.lbl_nombre.config(text=cl["nombre"])
        datos = []
        if cl["telefono"]:
            datos.append("Tel. " + cl["telefono"])
        if cl["nota"]:
            datos.append(cl["nota"])
        ultimo = self.datos.ultimo_recordatorio(self.sel)
        if ultimo:
            datos.append("Último recordatorio: %s (%s)" % (N.fecha_corta(ultimo["fecha"]),
                                                           ultimo["tipo"]))
        if cl["sin_recordatorios"]:
            datos.append("No se le mandan recordatorios")
        if not datos:
            datos.append("Sin teléfono ni nota. Puedes agregarlos con «Editar».")
        self.lbl_datos.config(text="   ·   ".join(datos))
        if cl["activo"]:
            self.lbl_archivado.pack_forget()
            self.btn_quitar.config(text="Quitar")
            self.btn_quitar.comando = self.quitar_cliente
        else:
            self.lbl_archivado.config(text="ARCHIVADO: no aparece en la lista de clientes")
            self.lbl_archivado.pack(anchor="w", pady=(6, 0))
            self.btn_quitar.config(text="Volver a la lista")
            self.btn_quitar.comando = self.reactivar_cliente

        if cl["deuda"] > 0:
            self.lbl_debe_rot.config(text="DEBE")
            self.lbl_deuda.config(text=N.pesos(cl["deuda"]), fg=ROJO_OSCURO)
            n = cl["pendientes"]
            self.lbl_deuda_det.config(
                text="%d compra%s sin pagar  ·  desde %s" % (
                    n, "" if n == 1 else "s", N.hace_cuanto(cl["mas_antigua"])))
        else:
            self.lbl_debe_rot.config(text="CUENTA")
            self.lbl_deuda.config(text="AL DÍA", fg=VERDE)
            self.lbl_deuda_det.config(
                text="Último pago: %s" % N.fecha_corta(cl["ultimo_pago"])
                if cl["ultimo_pago"] else "No debe nada")
        self.btn_recibir.activar(cl["deuda"] > 0)
        self.btn_pagar_todo.activar(cl["deuda"] > 0)

        # compras
        todas = self.datos.compras_de(self.sel)
        cuenta = {"todas": len(todas),
                  "pendientes": len([c for c in todas if c["estado"] != N.PAGADA]),
                  "pagadas": len([c for c in todas if c["estado"] == N.PAGADA])}
        for clave, b in self.btn_filtros.items():
            base = {"pendientes": "Por pagar", "todas": "Todas", "pagadas": "Pagadas"}[clave]
            b.config(text="%s  %d" % (base, cuenta[clave]))
            b.estilo("elegido" if clave == self.filtro else "claro")
        if self.filtro == "pendientes":
            lista = [c for c in todas if c["estado"] != N.PAGADA]
        elif self.filtro == "pagadas":
            lista = [c for c in todas if c["estado"] == N.PAGADA]
        else:
            lista = todas
        elegidas = set(self.tv_compras.selection())
        abiertos = {i for i in self.tv_compras.get_children()
                    if self.tv_compras.item(i, "open")}
        self.tv_compras.delete(*self.tv_compras.get_children())
        meses = self.datos.meses_de(self.sel, self.filtro)
        for mes in meses:
            iid_mes = MES + mes["clave"]
            if mes["estado"] == N.PAGADA:
                chk_mes = "  ☑  Pagado"
                estado_mes = "el mes está pagado"
                etiqueta = "mes_pagado"
            else:
                chk_mes = "  ☐  Pagar mes"
                estado_mes = ("abonó %s de %s" % (N.pesos(mes["abonado"]),
                                                  N.pesos(mes["total"]))
                              if mes["estado"] == N.PARCIAL
                              else "%d compra%s sin pagar" % (
                                  len(mes["compras"]),
                                  "" if len(mes["compras"]) == 1 else "s"))
                etiqueta = "mes"
            self.tv_compras.insert(
                "", "end", iid=iid_mes, open=(iid_mes in abiertos or not abiertos),
                text="  " + mes["nombre"].capitalize(), tags=(etiqueta,),
                values=(chk_mes, "", "", N.pesos(mes["total"]),
                        N.pesos(mes["falta"]) if mes["falta"] else "", estado_mes))
            for c in mes["compras"]:
                if c["estado"] == N.PAGADA:
                    chk = "  ☑  Pagada"
                    estado = "Pagada el %s" % N.fecha_corta(c["pagada_el"])
                elif c["estado"] == N.PARCIAL:
                    chk, estado = "  ☐  Pagar", "Abonó %s" % N.pesos(c["abonado"])
                else:
                    chk, estado = "  ☐  Pagar", "Pendiente"
                self.tv_compras.insert(
                    iid_mes, "end", iid=str(c["id"]), tags=(c["estado"],),
                    values=(chk, N.fecha_corta(c["fecha"]), c["detalle"] or "—",
                            N.pesos(c["monto"]),
                            N.pesos(c["falta"]) if c["falta"] else "", estado))
        if not lista:
            texto = {"pendientes": "No hay nada por pagar.",
                     "pagadas": "Todavía no hay compras pagadas.",
                     "todas": "Todavía no se le ha anotado nada. Usa la fila de "
                              "arriba para anotar lo que lleva."}[self.filtro]
            self.tv_compras.insert("", "end", iid="vacio", tags=("vacio",),
                                   values=("", "", texto, "", "", ""))
        quedan = [i for i in elegidas if self.tv_compras.exists(i) and i != "vacio"]
        if quedan:
            self.tv_compras.selection_set(quedan)
        falta = sum(c["falta"] for c in lista)
        self.lbl_total_vista.config(
            text="%d compra%s en %d mes%s  ·  falta pagar %s" % (
                len(lista), "" if len(lista) == 1 else "s",
                len(meses), "" if len(meses) == 1 else "es", N.pesos(falta))
            if lista else "")
        self.nb.tab(self.tab_compras, text="  Compras (%d por pagar)  " % cuenta["pendientes"]
                    if cuenta["pendientes"] else "  Compras  ")

        # pagos
        pagos = self.datos.pagos_de(self.sel)
        self.tv_pagos.delete(*self.tv_pagos.get_children())
        for pg in pagos:
            partes = []
            for a in pg["aplicaciones"]:
                det = a["detalle"] or "compra"
                if a["monto"] < a["total"]:
                    partes.append("%s %s (abono %s)" % (N.fecha_corta(a["fecha"]), det,
                                                         N.pesos(a["monto"])))
                else:
                    partes.append("%s %s" % (N.fecha_corta(a["fecha"]), det))
            self.tv_pagos.insert("", "end", iid=str(pg["id"]),
                                 values=(N.fecha_corta(pg["fecha"]), N.pesos(pg["monto"]),
                                         pg["nota"], ",  ".join(partes)))
        if not pagos:
            self.tv_pagos.insert("", "end", iid="vacio", tags=("vacio",),
                                 values=("", "", "Todavía no hay pagos ni abonos.", ""))
        self.nb.tab(self.tab_pagos, text="  Pagos y abonos (%d)  " % len(pagos))
        self._botones_compra()
        self._botones_pago()

    def cambiar_filtro(self, filtro):
        self.filtro = filtro
        self.tv_compras.selection_remove(self.tv_compras.selection())
        self.pintar_cliente()

    def _compras_elegidas(self):
        """Solo compras: las filas de mes no son compras y no se tocan asi."""
        return [i for i in self.tv_compras.selection()
                if i != "vacio" and not i.startswith(MES)]

    def _meses_elegidos(self):
        """Las claves ("2026-01") de las filas de mes que esten elegidas."""
        return [i[len(MES):] for i in self.tv_compras.selection()
                if i.startswith(MES)]

    def _botones_compra(self):
        ids = self._compras_elegidas()
        estados = [self.tv_compras.item(str(i), "tags")[0] for i in ids]
        # Un mes elegido tambien se puede pagar, pero no corregir ni borrar:
        # eso se hace compra por compra, a proposito.
        meses = [m for m in self.datos.meses_de(self.sel)
                 if m["clave"] in self._meses_elegidos()]
        hay_mes_por_pagar = any(m["falta"] > 0 for m in meses)
        self.btn_pagada.activar(any(e != N.PAGADA for e in estados)
                                or hay_mes_por_pagar)
        self.btn_pendiente.activar(any(e != N.PENDIENTE for e in estados))
        self.btn_editar_compra.activar(len(ids) == 1)
        self.btn_borrar_compra.activar(len(ids) >= 1)

    def _botones_pago(self):
        sel = [i for i in self.tv_pagos.selection() if i != "vacio"]
        self.btn_deshacer.activar(bool(sel))

    # ------------------------------------------------------------- anotar
    def _revisar_fecha(self, evento=None):
        texto = self.e_fecha.valor()
        iso = N.leer_fecha(texto)
        if iso is None:
            self.lbl_fecha_ok.config(text="No entiendo esa fecha", fg=ROJO)
        elif not texto:
            self.lbl_fecha_ok.config(text="vacío = hoy", fg=PISTA)
        else:
            d = datetime.strptime(iso, "%Y-%m-%d")
            self.lbl_fecha_ok.config(
                text="%s %s" % (N.DIAS[d.weekday()], N.fecha_corta(iso)), fg=VERDE)
        return iso

    def anotar(self):
        if self.sel is None:
            return
        if not self._cl["activo"]:
            return messagebox.showinfo(
                "Cliente archivado", "%s está archivado.\n\nVuelve a ponerlo en la lista "
                "(botón «Volver a la lista») para anotarle compras." % self._cl["nombre"])
        fecha = self._revisar_fecha()
        if fecha is None:
            self.e_fecha.focus_set()
            return self.avisar("Revisa la fecha: escribe por ejemplo 7/9, ayer o déjala "
                               "vacía para hoy.", ROJO)
        if fecha > date.today().isoformat():
            if not messagebox.askyesno("Fecha futura", "La fecha %s todavía no llega.\n\n"
                                       "¿Anotarla igual?" % N.fecha_txt(fecha)):
                return
        monto = N.leer_monto(self.e_monto.valor())
        if not monto:
            self.e_monto.focus_set()
            return self.avisar("Falta el monto. Escríbelo así: 12500 o 12.500.",
                               ROJO)
        detalle = self.e_detalle.valor()
        try:
            cid = self.datos.anotar(self.sel, detalle, monto, fecha)
        except ValueError as e:
            return self.avisar(str(e), ROJO)
        self.e_detalle.limpiar()
        self.e_monto.limpiar()
        if self.filtro == "pagadas":
            self.filtro = "pendientes"
        self.nb.select(self.tab_compras)
        self.recargar_todo()
        if self.tv_compras.exists(cid):
            self.tv_compras.selection_set(cid)
            self.tv_compras.see(cid)
        self.e_detalle.focus_set()
        self.avisar("Anotado a %s: %s  %s" % (self._cl["nombre"], detalle or "compra",
                                               N.pesos(monto)))

    # ----------------------------------------------------- pagado/pendiente
    def _clic_en_compra(self, evento):
        """
        Un clic en la columna Pagado cambia el check de esa compra; si la fila
        es la de un mes, paga el mes entero.
        """
        if self.tv_compras.identify_region(evento.x, evento.y) != "cell":
            return
        if self.tv_compras.identify_column(evento.x) != "#1":
            return
        fila = self.tv_compras.identify_row(evento.y)
        if not fila or fila == "vacio":
            return
        if fila.startswith(MES):
            self.pagar_el_mes(fila[len(MES):])
            return "break"
        self.tv_compras.selection_set(fila)
        self.cambiar_pagada(fila)
        return "break"

    def _doble_clic_en_compra(self, evento):
        # El doble clic sobre el cuadrado de pagado no abre el corrector.
        if self.tv_compras.identify_column(evento.x) == "#1":
            return "break"
        fila = self.tv_compras.identify_row(evento.y)
        if not fila or fila == "vacio":
            return
        # En la fila del mes, el doble clic abre y cierra la rama.
        if fila.startswith(MES):
            self.tv_compras.item(fila, open=not self.tv_compras.item(fila, "open"))
            return "break"
        self.editar_compra(fila)

    def pagar_el_mes(self, clave):
        """Deja pagado de una vez todo lo que queda debiendo de ese mes."""
        meses = {m["clave"]: m for m in self.datos.meses_de(self.sel)}
        mes = meses.get(clave)
        if not mes or mes["falta"] <= 0:
            return
        cuantas = len([c for c in mes["compras"] if c["estado"] != N.PAGADA])
        if not messagebox.askyesno(
                "Pagar el mes",
                "¿Dejar pagado todo %s?\n\n"
                "Son %d compra%s por %s.\n\n"
                "Queda anotado como un solo pago, así que si fue un error se "
                "deshace entero desde «Pagos y abonos»."
                % (mes["nombre"], cuantas, "" if cuantas == 1 else "s",
                   N.pesos(mes["falta"])),
                parent=self):
            return
        if not self.puede("pagar todo %s" % mes["nombre"]):
            return
        try:
            self.datos.pagar_mes(self.sel, clave)
        except ValueError as e:
            messagebox.showwarning("No se pudo", str(e), parent=self)
            return
        self.recargar_todo()
        self.avisar("%s quedó pagado · %s" % (mes["nombre"].capitalize(),
                                              N.pesos(mes["falta"])))

    def cambiar_pagada(self, compra_id=None):
        if compra_id is None:
            ids = self._compras_elegidas()
            if len(ids) != 1:
                return
            compra_id = ids[0]
        c = self.datos._compra(compra_id)
        if c["estado"] == N.PAGADA:
            self._volver_pendiente([c])
        elif self.puede("marcar esta compra como pagada"):
            cobrado = self.datos.marcar_pagada(compra_id)
            self.recargar_todo()
            self.avisar("Pagada: %s  (%s recibidos)" % (c["detalle"] or "compra",
                                                        N.pesos(cobrado)))

    def marcar_pagadas(self):
        # Si lo elegido es un mes, se paga entero y de una sola vez: queda un
        # pago por mes y no uno por compra, asi "Deshacer" lo devuelve completo.
        meses = self._meses_elegidos()
        ids = self._compras_elegidas()
        if meses and not ids:
            for clave in meses:
                self.pagar_el_mes(clave)
            return
        if ids and not self.puede("marcar compras como pagadas"):
            return
        total, n = 0, 0
        for i in ids:
            cobrado = self.datos.marcar_pagada(i)
            if cobrado:
                total += cobrado
                n += 1
        self.recargar_todo()
        if n:
            self.avisar("%d compra%s marcada%s pagada%s  (%s recibidos)" % (
                n, "" if n == 1 else "s", "" if n == 1 else "s", "" if n == 1 else "s",
                N.pesos(total)))

    def marcar_pendientes(self):
        ids = self._compras_elegidas()
        # Un mes elegido vale por todas sus compras: volver atras un mes
        # entero es justo lo que uno quiere si se marco pagado por error.
        if not ids:
            claves = self._meses_elegidos()
            ids = [c["id"] for m in self.datos.meses_de(self.sel)
                   if m["clave"] in claves for c in m["compras"]]
        compras = [self.datos._compra(i) for i in ids]
        compras = [c for c in compras if c["abonado"] > 0]
        if compras:
            self._volver_pendiente(compras)

    def _volver_pendiente(self, compras):
        if not self.puede("quitarle el pago a una compra"):
            return
        total = sum(c["abonado"] for c in compras)
        if len(compras) == 1:
            c = compras[0]
            pregunta = ("«%s» del %s figura con %s pagados.\n\n¿Dejarla otra vez "
                        "pendiente? Ese pago se quita del libro."
                        % (c["detalle"] or "Compra", N.fecha_txt(c["fecha"]),
                           N.pesos(c["abonado"])))
        else:
            pregunta = ("Estas %d compras tienen %s pagados en total.\n\n¿Dejarlas otra "
                        "vez pendientes? Esos pagos se quitan del libro."
                        % (len(compras), N.pesos(total)))
        if not messagebox.askyesno("Volver a pendiente", pregunta, icon="warning"):
            return
        for c in compras:
            self.datos.marcar_pendiente(c["id"])
        self.recargar_todo()
        self.avisar("Vuelve a quedar pendiente: %s" % N.pesos(total), AMBAR)

    def editar_compra(self, compra_id=None):
        if compra_id is None:
            ids = self._compras_elegidas()
            if len(ids) != 1:
                return
            compra_id = ids[0]
        if not self.puede("corregir una compra ya anotada"):
            return
        if DialogoCompra(self, self.datos._compra(compra_id)).mostrar():
            self.recargar_todo()
            self.avisar("Compra corregida.")

    def borrar_compra(self):
        compras = [self.datos._compra(i) for i in self._compras_elegidas()]
        if not compras:
            return
        if not self.puede("borrar una compra"):
            return
        con_abono = [c for c in compras if c["abonado"] > 0]
        if con_abono:
            return messagebox.showinfo(
                "No se puede borrar",
                "%s tiene pagos anotados.\n\nPrimero déjala pendiente (botón «Volver a "
                "pendiente») y después la puedes borrar." % (
                    "«%s»" % (con_abono[0]["detalle"] or "Esa compra")
                    if len(con_abono) == 1 else "Hay compras elegidas que"))
        if len(compras) == 1:
            c = compras[0]
            pregunta = "¿Borrar «%s» del %s por %s?\n\nEsto no se puede deshacer." % (
                c["detalle"] or "compra", N.fecha_txt(c["fecha"]), N.pesos(c["monto"]))
        else:
            pregunta = "¿Borrar estas %d compras (%s en total)?\n\nEsto no se puede " \
                       "deshacer." % (len(compras), N.pesos(sum(c["monto"] for c in compras)))
        if not messagebox.askyesno("Borrar", pregunta, icon="warning"):
            return
        for c in compras:
            self.datos.borrar_compra(c["id"])
        self.recargar_todo()
        self.avisar("Borrado.", AMBAR)

    # ---------------------------------------------------------------- pagos
    def recibir_pago(self):
        if self.sel is None or self._cl["deuda"] <= 0 or self.grab_current() is not None:
            return
        if not self.puede("registrar un abono"):
            return
        r = DialogoPago(self, self._cl, self.datos).mostrar()
        if r:
            self.nb.select(self.tab_compras)
            self.recargar_todo()
            self.avisar("Abono de %s: %s. Ahora debe %s." % (
                self._cl["nombre"], N.pesos(r["monto"]), N.pesos(self._cl["deuda"])))

    def pago_todo(self):
        if self.sel is None or self._cl["deuda"] <= 0 or self.grab_current() is not None:
            return
        if not self.puede("dejar la cuenta al día"):
            return
        cl = self._cl
        if not messagebox.askyesno(
                "Pagó todo", "¿%s pagó todo lo que debe?\n\nSe anota un pago de %s con "
                "fecha de hoy y todas sus compras quedan pagadas."
                % (cl["nombre"], N.pesos(cl["deuda"]))):
            return
        self.datos.recibir_pago(self.sel, cl["deuda"])
        self.recargar_todo()
        self.avisar("%s quedó al día. Pagó %s." % (cl["nombre"], N.pesos(cl["deuda"])))

    def deshacer_pago(self):
        sel = [i for i in self.tv_pagos.selection() if i != "vacio"]
        if not sel:
            return
        if not self.puede("deshacer un pago"):
            return
        valores = self.tv_pagos.item(sel[0], "values")
        if not messagebox.askyesno(
                "Deshacer", "¿Deshacer lo que entregó el %s (%s)?\n\nLas compras que "
                "cubría vuelven a quedar pendientes." % (valores[0], valores[1]),
                icon="warning"):
            return
        self.datos.borrar_pago(sel[0])
        self.recargar_todo()
        self.avisar("Deshecho. Ahora debe %s." % N.pesos(self._cl["deuda"]), AMBAR)

    # ------------------------------------------------------------- clientes
    def nuevo_cliente(self, nombre=""):
        if self.grab_current() is not None:
            return
        cid = DialogoCliente(self, self.datos, nombre=nombre).mostrar()
        if cid:
            self.e_buscar.limpiar()
            self.recargar_clientes()
            self.abrir_cliente(cid)
            self._foco_anotar()
            self.avisar("Cliente agregado. Ya puedes anotarle lo que lleva.")

    def editar_cliente(self):
        if self.sel is None or self.grab_current() is not None:
            return
        if DialogoCliente(self, self.datos, cliente=self._cl).mostrar():
            self.recargar_todo()
            self.avisar("Datos guardados.")

    def quitar_cliente(self):
        cl = self._cl
        if not self.puede("quitar un cliente de la lista"):
            return
        if cl["deuda"] > 0:
            return messagebox.showinfo(
                "Todavía debe", "%s todavía debe %s.\n\nNo se puede quitar a alguien que "
                "tiene deuda." % (cl["nombre"], N.pesos(cl["deuda"])))
        if not messagebox.askyesno(
                "Quitar de la lista", "¿Quitar a %s de la lista de clientes?\n\nSi tiene "
                "compras o pagos anotados, queda archivado con toda su historia (se ve "
                "marcando «Mostrar archivados»)." % cl["nombre"]):
            return
        try:
            r = self.datos.quitar_cliente(self.sel)
        except ValueError as e:
            return messagebox.showwarning("No se pudo", str(e))
        self.mostrar_inicio()
        self.recargar_todo()
        self.avisar("%s %s." % (cl["nombre"], "quedó archivado" if r == "archivado"
                                else "se borró"), AMBAR)

    def reactivar_cliente(self):
        try:
            self.datos.reactivar_cliente(self.sel)
        except ValueError as e:
            return messagebox.showwarning("No se pudo", str(e))
        self.recargar_todo()
        self.avisar("%s vuelve a estar en la lista." % self._cl["nombre"])

    # --------------------------------------------------- papel y WhatsApp
    def imprimir_estado(self):
        if self.sel is None:
            return
        try:
            ruta = estado_cuenta.guardar(self.datos, self.sel)
        except Exception as e:
            return messagebox.showerror("No se pudo armar", str(e))
        self._abrir(ruta)
        self.avisar("Estado de cuenta abierto en el navegador. Ahí aprieta «Imprimir».")

    def whatsapp(self):
        if self.sel is None:
            return
        texto = N.texto_whatsapp(self._cl, self.datos.compras_de(self.sel))
        self.clipboard_clear()
        self.clipboard_append(texto)
        numero = N.telefono_whatsapp(self._cl["telefono"])
        if numero:
            webbrowser.open("https://wa.me/%s?text=%s" % (numero, urllib.parse.quote(texto)))
            self.avisar("Se abrió WhatsApp con el mensaje. También quedó copiado.")
        else:
            messagebox.showinfo(
                "Mensaje copiado",
                "El mensaje con la cuenta quedó copiado.\n\nAbre el chat de %s en "
                "WhatsApp y pégalo con Ctrl+V.\n\nSi le agregas el teléfono en «Editar "
                "datos», la próxima vez se abre WhatsApp directo." % self._cl["nombre"])

    # ============================================================ recargas
    def recargar_todo(self):
        if getattr(self, "sinc", None) is not None:
            self.sinc.apurar()            # lo recien anotado sube sin esperar
        r = self.datos.resumen()
        self.lbl_por_cobrar.config(text=N.pesos(r["por_cobrar"]))
        self.recargar_clientes()
        if self.sel is not None:
            self.pintar_cliente()
        else:
            self.pintar_inicio()
        fecha, n = self.datos.ultimo_respaldo()
        self.lbl_respaldo.config(
            text="Copia de seguridad automática: %s  (%d guardadas)" % (
                "hoy" if fecha == date.today().isoformat() else N.fecha_txt(fecha), n)
            if fecha else "Todavía sin copias de seguridad")

    def recargar_clientes(self):
        lista = self.datos.clientes(archivados=self.var_archivados.get(),
                                    buscar=self.e_buscar.valor())
        if self.var_solo_deben.get():
            lista = [c for c in lista if c["deuda"] > 0]
        if self.orden == "deuda":
            lista.sort(key=lambda c: (-c["deuda"], N._sin_tildes(c["nombre"])))
        else:
            lista.sort(key=lambda c: N._sin_tildes(c["nombre"]))
        self._pintando = True
        try:
            self.tv_cli.delete(*self.tv_cli.get_children())
            for c in lista:
                if not c["activo"]:
                    tag, debe = "archivado", "archivado"
                elif c["deuda"] > 0:
                    tag, debe = "debe", N.pesos(c["deuda"])
                else:
                    tag, debe = "aldia", "al día"
                self.tv_cli.insert("", "end", iid=str(c["id"]), tags=(tag,),
                                   values=(c["nombre"], debe))
        finally:
            self._pintando = False
        self._marcar_en_lista()
        total = len(self.datos.clientes(archivados=self.var_archivados.get()))
        self.lbl_n_clientes.config(
            text="%d de %d" % (len(lista), total) if len(lista) != total else str(total))
        if not lista and self.e_buscar.valor():
            self.lbl_sin_resultados.config(
                text="Nadie se llama así. Aprieta Enter para agregar a «%s» como "
                     "cliente nuevo." % self.e_buscar.valor())
            self.lbl_sin_resultados.place(x=14, rely=0.35, relwidth=0.9)
        else:
            self.lbl_sin_resultados.place_forget()

    # ------------------------------------------------------- internet
    def _mirar_nube(self):
        """
        Cada dos segundos: como va la conexion, y si llego algo del celular.
        Lo unico que se hace aca es mirar; el trabajo lo hace el sincronizador
        en segundo plano, para que la ventana nunca se quede pegada.
        """
        e = self.sinc.estado
        pend = e.get("pendientes", 0)
        if not sincronizador.hay_sesion(self.datos):
            self.lbl_nube.config(text="Sin conectar  ·  solo en este computador",
                                 fg=SUAVE)
        elif e.get("conectado"):
            self.lbl_nube.config(
                text="Al día con el celular" if not pend
                else "Subiendo %d cambio%s..." % (pend, "" if pend == 1 else "s"),
                fg=VERDE)
        elif "entrar de nuevo" in (e.get("aviso") or ""):
            # Pasa cuando cambian la clave de la cuenta desde el celular.
            self.lbl_nube.config(text="Hay que entrar de nuevo  ·  toca aquí", fg=ROJO)
        else:
            self.lbl_nube.config(
                text="Sin internet" + ("  ·  %d por subir" % pend if pend else "") +
                     "  ·  se anota igual", fg=AMBAR)
        if self.sinc.version != self._version_nube:
            self._version_nube = self.sinc.version
            self.recargar_todo()
            self.avisar("Llegaron cambios hechos en el celular.")
        self.after(2000, self._mirar_nube)

    def cuenta_del_local(self):
        """Entrar (o salir) de la cuenta que comparte el libro con el celular."""
        if self.grab_current() is not None:
            return
        if sincronizador.hay_sesion(self.datos):
            correo = self.datos.config("correo") or "la cuenta del local"
            if not messagebox.askyesno(
                    "Cuenta del local",
                    "Este computador está conectado como %s.\n\nLo anotado se comparte "
                    "con el celular.\n\n¿Desconectar este computador?\n\nSeguirá "
                    "funcionando igual, pero dejará de compartir hasta que vuelvas a "
                    "entrar." % correo):
                return
            sincronizador.salir(self.datos)
            return self.avisar("Este computador quedó desconectado del celular.", AMBAR)
        if DialogoCuenta(self, self.datos).mostrar():
            self.sinc.apurar()
            self.avisar("Conectado. Lo anotado ahora se comparte con el celular.")

    # ------------------------------------------------------------ novedades
    def novedades_pendientes(self):
        """Lo que salió desde la versión que tenía este computador."""
        visto = self.datos.config("novedad_vista")
        return [(v, puntos) for v, puntos in NOVEDADES
                if actualizador.comparar(v, visto or "0") > 0]

    def mostrar_novedades(self):
        """
        Después de actualizar, cuenta lo que trae la versión nueva.

        En un computador recién instalado no hay nada que contar: se marca
        como visto y no se molesta a nadie.
        """
        nuevas = self.novedades_pendientes()
        if not nuevas:
            return
        if not self.datos.config("novedad_vista") and self.datos.total_clientes() == 0:
            return self.datos.guardar_config("novedad_vista", VERSION)
        if self.grab_current() is not None:
            return self.after(3000, self.mostrar_novedades)
        DialogoNovedades(self, nuevas).mostrar()
        self.datos.guardar_config("novedad_vista", VERSION)

    # ------------------------------------------------------ actualizaciones
    def _revisar_version_sola(self):
        """
        Mira una vez al dia si hay version nueva, sin molestar a nadie.

        Va en segundo plano: si no hay internet o GitHub no contesta, no pasa
        nada y el programa sigue igual.
        """
        if self.datos.config("revisada_el") == date.today().isoformat():
            return
        def mirar():
            # Este hilo solo pregunta; guardar y pintar los hace la ventana.
            # La base de datos es de un hilo solo, y tkinter también.
            try:
                hay, info = actualizador.hay_nueva(VERSION)
            except actualizador.ErrorDeActualizacion:
                return
            try:
                self.after(0, lambda: self._anotar_revision(hay, info))
            except (tk.TclError, RuntimeError):
                pass                  # la ventana se cerró mientras preguntaba
        threading.Thread(target=mirar, daemon=True).start()

    def _anotar_revision(self, hay, info):
        self.datos.guardar_config("revisada_el", date.today().isoformat())
        if hay:
            self._hay_version_nueva(info)

    def _hay_version_nueva(self, info):
        self.nueva_version = info
        self.lbl_version.config(
            text="Hay una versión nueva (%s)  ·  actualizar" % info["version"])

    def buscar_actualizacion(self, a_mano=False):
        """Menú Ayuda → Buscar actualización, o el aviso de abajo."""
        if self.grab_current() is not None:
            return
        if a_mano:
            self.config(cursor="watch")
            self.update_idletasks()
            try:
                hay, info = actualizador.hay_nueva(VERSION)
            except actualizador.ErrorDeActualizacion as e:
                self.config(cursor="")
                return messagebox.showwarning("No se pudo revisar", str(e))
            self.config(cursor="")
            if not hay:
                self.lbl_version.config(text="")
                return messagebox.showinfo(
                    "Está al día",
                    "Este computador tiene la versión %s, que es la última." % VERSION)
            self._hay_version_nueva(info)
        if not self.nueva_version:
            return
        DialogoActualizar(self, self.nueva_version).mostrar()

    # ------------------------------------------- clave de administrador
    def puede(self, accion):
        """
        Pide la clave antes de cobrar o de borrar, si el dueno puso una.

        Se pide SIEMPRE, cada vez. Antes quedaba suelta unos minutos; el dueno
        pidio que no, y tiene razon: marcar algo como pagado es justo lo que no
        tiene que poder hacerse aprovechando que otro la escribio recien.
        """
        if not self.datos.hay_clave():
            return True
        if self.grab_current() is not None:
            return False
        return bool(DialogoClave(self, self.datos, accion).mostrar())

    def clave_de_administrador(self):
        if self.grab_current() is not None:
            return
        if not sincronizador.hay_sesion(self.datos):
            return messagebox.showinfo(
                "Primero hay que conectarse",
                "La clave es la misma en el computador y en el celular, así que se "
                "guarda en la cuenta del local.\n\nMenú Archivo → «Cuenta del local».")
        if self.datos.hay_clave() and not self.puede("cambiar la clave"):
            return
        r = DialogoPonerClave(self, self.datos).mostrar()
        if r == "puesta":
            self.avisar("Clave puesta. Ahora se pide para cobrar, borrar o quitar.")
        elif r == "sacada":
            self.avisar("Se sacó la clave: ya no se pide para nada.", AMBAR)

    def cobranzas_de_hoy(self):
        """A quién hay que cobrarle: la lista y los mensajes listos."""
        if self.grab_current() is not None:
            return
        DialogoCobranzas(self, self.datos).mostrar()
        self.recargar_todo()

    def usuarios_del_local(self):
        if self.grab_current() is not None:
            return
        if not sincronizador.hay_sesion(self.datos):
            return messagebox.showinfo(
                "Primero hay que conectarse",
                "Para manejar quién entra hay que estar conectado con la cuenta del "
                "local.\n\nMenú Archivo → «Cuenta del local».")
        DialogoUsuarios(self, self.datos).mostrar()

    # -------------------------------------------------------------- avisos
    def avisar(self, texto, color=VERDE):
        self.lbl_aviso.config(text=texto, fg=color)
        if self._aviso_id:
            self.after_cancel(self._aviso_id)
        self._aviso_id = self.after(10000, lambda: self.lbl_aviso.config(text=""))

    def report_callback_exception(self, tipo, valor, tb):
        """Un error inesperado no cierra la ventana: se avisa y se anota."""
        texto = "".join(traceback.format_exception(tipo, valor, tb))
        try:
            with open(os.path.join(N.carpeta_datos(), "errores.log"), "a",
                      encoding="utf-8") as f:
                f.write("\n=== %s  v%s\n%s" % (datetime.now().isoformat(" ", "seconds"),
                                              VERSION, texto))
        except Exception:
            pass
        messagebox.showerror("Algo salió mal",
                             "Ocurrió un error inesperado:\n\n%s\n\nSe anotó en "
                             "errores.log, en la carpeta de datos." % valor)

    # ------------------------------------------------------------ archivos
    @staticmethod
    def _abrir(ruta):
        try:
            if sys.platform.startswith("win"):
                os.startfile(ruta)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", ruta])
            else:
                subprocess.Popen(["xdg-open", ruta])
        except Exception:
            pass

    def abrir_carpeta_datos(self):
        self._abrir(N.carpeta_datos())

    def copia_manual(self):
        ruta = filedialog.asksaveasfilename(
            parent=self, title="Guardar copia de seguridad", defaultextension=".sqlite3",
            initialfile="fiados-%s.sqlite3" % date.today().isoformat(),
            filetypes=[("Copia del Libro de Fiados", "*.sqlite3")])
        if not ruta:
            return
        try:
            self.datos.respaldar(ruta)
        except Exception as e:
            return messagebox.showerror("No se pudo copiar", str(e))
        messagebox.showinfo("Copia guardada", "Se guardó una copia en:\n%s\n\n"
                            "Guárdala en un pendrive o mándatela por correo." % ruta)

    def restaurar_copia(self):
        ruta = filedialog.askopenfilename(
            parent=self, title="Elegir la copia a restaurar",
            initialdir=self.datos.carpeta_respaldos(),
            filetypes=[("Copia del Libro de Fiados", "*.sqlite3"), ("Todos", "*.*")])
        if not ruta:
            return
        try:
            n = N.Datos.revisar_copia(ruta)
        except ValueError as e:
            return messagebox.showerror("No sirve", str(e))
        if not messagebox.askyesno(
                "Restaurar copia",
                "La copia tiene %d clientes, %d compras y %d pagos.\n\n¿Reemplazar TODO lo "
                "que hay ahora por lo de la copia?\n\nLo actual no se pierde: queda "
                "guardado en la carpeta de respaldos." % (n["clientes"], n["compras"],
                                                         n["pagos"]), icon="warning"):
            return
        try:
            antes = self.datos.restaurar(ruta)
        except Exception as e:
            return messagebox.showerror("No se pudo restaurar", str(e))
        self.sel = None
        self.recargar_todo()
        self.mostrar_inicio()
        messagebox.showinfo("Listo", "Se restauró la copia.\n\nLo que había antes quedó "
                            "guardado en:\n%s" % antes)

    def como_se_usa(self):
        messagebox.showinfo(
            "Cómo se usa",
            "1. CLIENTES\n"
            "Agrega a cada persona con «+ Nuevo cliente». Cada una tiene su hoja.\n\n"
            "2. ANOTAR\n"
            "Abre la hoja del cliente, escribe qué lleva y el monto, y aprieta Enter "
            "(o ANOTAR). La fecha, si la dejas vacía, es hoy.\n\n"
            "3. PAGOS Y ABONOS\n"
            "• Clic en «☐ Pagar» de una compra: queda pagada.\n"
            "• ABONAR: el cliente entrega una parte (por ejemplo $30.000 de $45.000). "
            "Solo escribes cuánto abona; queda con la fecha de hoy y se descuenta "
            "desde la compra más antigua.\n"
            "• Pagó todo: deja la cuenta al día de una vez.\n\n"
            "4. CORREGIR\n"
            "«Volver a pendiente» quita un pago de una compra. En «Pagos y abonos» "
            "puedes deshacer un abono o pago completo.\n\n"
            "5. COBRAR\n"
            "«Imprimir cuenta» abre el estado de cuenta listo para imprimir. "
            "«WhatsApp» arma el mensaje con el detalle.\n\n"
            "Se hace una copia de seguridad sola cada día (menú Archivo).")

    def acerca_de(self):
        messagebox.showinfo(
            "Acerca de",
            "Libro de Fiados  %s\n%s  ·  %s\n\nDesarrollado por %s.\n\n"
            "Los datos están en:\n%s" % (VERSION, N.NEGOCIO, N.CIUDAD, AUTOR,
                                         self.datos.ruta))

    def cerrar(self):
        if getattr(self, "sinc", None) is not None:
            self.sinc.detener()
        # Lo que quedaba programado (borrar un aviso, etc.) ya no tiene ventana.
        try:
            for pendiente in self.tk.splitlist(self.tk.call("after", "info")):
                self.after_cancel(pendiente)
        except tk.TclError:
            pass
        # Al cerrar se renueva la copia del dia, con todo lo anotado hoy.
        try:
            self.datos.respaldar(reemplazar=True)
        except Exception:
            pass
        try:
            self.datos.cerrar()
        except Exception:
            pass
        self.destroy()


# ================================================================= dialogos
class Dialogo(tk.Toplevel):
    """Ventanita modal con campos, un boton para aceptar y otro para cancelar."""

    def __init__(self, padre, titulo, texto_ok="Guardar", estilo_ok="rojo"):
        tk.Toplevel.__init__(self, padre)
        self.withdraw()
        self.title(titulo)
        self.configure(bg=BLANCO)
        self.resizable(False, False)
        self.transient(padre)
        self.padre = padre
        self.resultado = None
        self.primero = None
        self.cuerpo = tk.Frame(self, bg=BLANCO)
        self.cuerpo.pack(fill="both", expand=True, padx=24, pady=(18, 4))
        self.lbl_error = tk.Label(self, text="", bg=BLANCO, fg=ROJO, justify="left",
                                  font=(FUENTE, 10, "bold"), wraplength=px(420), anchor="w")
        self.lbl_error.pack(fill="x", padx=24, pady=(0, 8))
        pie = tk.Frame(self, bg=PAPEL)
        pie.pack(fill="x", side="bottom")
        self.btn_ok = Boton(pie, texto_ok, self._ok, estilo_ok)
        self.btn_ok.pack(side="right", padx=(6, 18), pady=12)
        Boton(pie, "Cancelar", self.destroy, "claro").pack(side="right", pady=12)
        self.bind("<Return>", lambda e: self._ok())
        self.bind("<Escape>", lambda e: self.destroy())

    def campo(self, fila, rotulo, pista="", valor="", ancho=34, ayuda="", tipo="texto",
              largo=None):
        tk.Label(self.cuerpo, text=rotulo, bg=BLANCO, fg=SUAVE,
                 font=(FUENTE, 9, "bold")).grid(row=fila * 2, column=0, sticky="w",
                                                pady=(8, 2))
        c = Campo(self.cuerpo, pista=pista, ancho=ancho, tam=12, tipo=tipo, largo=largo)
        c.grid(row=fila * 2 + 1, column=0, sticky="we", ipady=px(6))
        if valor:
            c.poner(valor)
        if ayuda:
            tk.Label(self.cuerpo, text=ayuda, bg=BLANCO, fg=PISTA,
                     font=(FUENTE, 8)).grid(row=fila * 2 + 1, column=1, sticky="w", padx=8)
        if self.primero is None:
            self.primero = c
        return c

    def mostrar(self):
        self.update_idletasks()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        x = self.padre.winfo_rootx() + (self.padre.winfo_width() - w) // 2
        y = self.padre.winfo_rooty() + max(0, (self.padre.winfo_height() - h) // 3)
        self.geometry("+%d+%d" % (max(0, x), max(0, y)))
        self.deiconify()
        self.lift()
        try:
            self.grab_set()
        except tk.TclError:
            pass
        if self.primero is not None:
            self.primero.focus_set()
            self.primero.select_range(0, "end")
        self.wait_window()
        return self.resultado

    def _ok(self):
        try:
            r = self.aceptar()
        except ValueError as e:
            self.lbl_error.config(text=str(e))
            return
        if r:
            self.resultado = r
            self.destroy()

    def aceptar(self):
        return True


class DialogoCliente(Dialogo):
    def __init__(self, padre, datos, cliente=None, nombre=""):
        Dialogo.__init__(self, padre, "Editar cliente" if cliente else "Nuevo cliente",
                         "Guardar" if cliente else "Agregar cliente")
        self.datos, self.cl = datos, cliente
        tk.Label(self.cuerpo, text="Editar datos del cliente" if cliente else
                 "Nuevo cliente", bg=BLANCO, fg=TINTA,
                 font=(FUENTE, 15, "bold")).grid(row=0, column=0, sticky="w")
        self.cuerpo.grid_rowconfigure(0, minsize=px(30))
        c = cliente or {}
        self.e_nombre = self.campo(1, "NOMBRE", "Ej: Juan Pérez", c.get("nombre") or nombre,
                                   largo=60)
        self.e_tel = self.campo(2, "TELÉFONO  (opcional)", "Ej: 9 1234 5678",
                                c.get("telefono", ""), tipo="telefono")
        self.e_nota = self.campo(3, "NOTA  (opcional)", "Ej: vecino del frente, paga los "
                                 "viernes", c.get("nota", ""), largo=120)
        self.var_sin = tk.BooleanVar(value=bool(c.get("sin_recordatorios")))
        ttk.Checkbutton(self.cuerpo, variable=self.var_sin, style="Blanco.TCheckbutton",
                        text="No mandarle recordatorios de cobro").grid(
            row=8, column=0, sticky="w", pady=(12, 0))

    def aceptar(self):
        if self.cl:
            self.datos.editar_cliente(self.cl["id"], self.e_nombre.valor(),
                                      self.e_tel.valor(), self.e_nota.valor())
            cid = self.cl["id"]
        else:
            cid = self.datos.agregar_cliente(self.e_nombre.valor(), self.e_tel.valor(),
                                             self.e_nota.valor())
        if bool(self.var_sin.get()) != bool((self.cl or {}).get("sin_recordatorios")):
            self.datos.no_molestar(cid, self.var_sin.get())
        return cid


class DialogoCuenta(Dialogo):
    """Entrar con el correo y la clave del local, para compartir con el celular."""

    def __init__(self, padre, datos):
        Dialogo.__init__(self, padre, "Cuenta del local", "Entrar", "verde")
        self.datos = datos
        tk.Label(self.cuerpo, text="Compartir el libro con el celular", bg=BLANCO,
                 fg=TINTA, font=(FUENTE, 15, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(self.cuerpo, bg=BLANCO, fg=SUAVE, font=(FUENTE, 10), justify="left",
                 wraplength=px(380),
                 text="Con esto, lo que se anota en el computador se ve en el celular "
                      "y al revés. Se entra una sola vez: después queda guardado.").grid(
            row=1, column=0, sticky="w", pady=(2, 0))
        self.e_correo = self.campo(1, "CORREO", "Ej: elbuencorte@gmail.com",
                                   datos.config("correo"), largo=80)
        self.e_clave = self.campo(2, "CLAVE", "")
        self.e_clave.config(show="•")
        if datos.config("correo"):
            self.primero = self.e_clave

    def aceptar(self):
        if not self.e_correo.valor() or not self.e_clave.valor():
            raise ValueError("Escribe el correo y la clave.")
        try:
            sincronizador.entrar(self.datos, self.e_correo.valor(), self.e_clave.valor())
        except sincronizador.ErrorDeNube as e:
            raise ValueError(str(e))
        return True


class DialogoCobranzas(tk.Toplevel):
    """
    A quien hay que cobrarle hoy, con el mensaje listo.

    El programa no manda nada solo: arma el mensaje, lo abre en WhatsApp y
    deja anotado que se mando, para no repetirle al mismo a los dos dias.
    """

    def __init__(self, padre, datos):
        tk.Toplevel.__init__(self, padre, bg=BLANCO)
        self.withdraw()
        self.title("A quién hay que cobrarle")
        self.transient(padre)
        self.padre, self.datos = padre, datos
        self.lista = []

        cab = tk.Frame(self, bg=BLANCO)
        cab.pack(fill="x", padx=22, pady=(18, 0))
        tk.Label(cab, text="A quién hay que cobrarle", bg=BLANCO, fg=TINTA,
                 font=(FUENTE, 15, "bold")).pack(anchor="w")
        tk.Label(cab, bg=BLANCO, fg=SUAVE, font=(FUENTE, 10), justify="left",
                 wraplength=px(640),
                 text="Primer recordatorio a los %d días de la compra más antigua sin "
                      "pagar; el segundo %d días después, si no ha abonado nada. A nadie "
                      "se le escribe dos veces en la misma semana."
                      % (N.DIAS_PRIMER_AVISO,
                         N.DIAS_SEGUNDO_AVISO - N.DIAS_PRIMER_AVISO)).pack(anchor="w",
                                                                           pady=(2, 0))
        self.lbl_cuando = tk.Label(cab, text="", bg=AMBAR_CLARO, fg=AMBAR, padx=10, pady=5,
                                   font=(FUENTE, 9, "bold"), justify="left")

        cuerpo = tk.Frame(self, bg=BLANCO)
        cuerpo.pack(fill="both", expand=True, padx=22, pady=(12, 6))
        marco = tk.Frame(cuerpo, bg=BLANCO, highlightthickness=1, highlightbackground=LINEA)
        marco.pack(side="left", fill="both", expand=True)
        cols = ("quien", "debe", "dias", "aviso")
        self.tv = ttk.Treeview(marco, columns=cols, show="headings", selectmode="browse",
                               height=10)
        for c, t, a, al in zip(cols, ("Cliente", "Debe", "Atraso", "Le toca"),
                               (190, 100, 90, 110), ("w", "e", "center", "w")):
            self.tv.heading(c, text=t, anchor=al)
            self.tv.column(c, width=px(a), anchor=al, stretch=(c == "quien"))
        self.tv.tag_configure("segundo", foreground=ROJO_OSCURO)
        self.tv.tag_configure("sinwhatsapp", foreground=SUAVE)
        self.tv.pack(side="left", fill="both", expand=True)
        self.tv.bind("<<TreeviewSelect>>", lambda e: self._mostrar_mensaje())

        der = tk.Frame(cuerpo, bg=BLANCO)
        der.pack(side="left", fill="both", expand=True, padx=(14, 0))
        tk.Label(der, text="EL MENSAJE QUE SE LE VA A MANDAR", bg=BLANCO, fg=SUAVE,
                 font=(FUENTE, 9, "bold")).pack(anchor="w")
        tk.Label(der, text="Se puede corregir antes de mandarlo.", bg=BLANCO, fg=PISTA,
                 font=(FUENTE, 8)).pack(anchor="w", pady=(0, 4))
        self.texto = tk.Text(der, width=46, height=12, bg=PAPEL, fg=TINTA, bd=0,
                             font=(FUENTE, 10), wrap="word", padx=10, pady=8,
                             highlightthickness=1, highlightbackground=LINEA)
        self.texto.pack(fill="both", expand=True)

        pie = tk.Frame(self, bg=PAPEL)
        pie.pack(fill="x", side="bottom")
        Boton(pie, "Cerrar", self.destroy, "claro").pack(side="right", padx=(6, 18),
                                                         pady=12)
        self.btn_mandar = Boton(pie, "Mandar por WhatsApp", self.mandar, "verde")
        self.btn_mandar.pack(side="right", pady=12)
        self.btn_nunca = Boton(pie, "No molestar a este", self.no_molestar, "claro",
                               "chico")
        self.btn_nunca.pack(side="left", padx=(18, 6), pady=12)
        self.btn_abrir = Boton(pie, "Abrir su hoja", self.abrir_hoja, "claro", "chico")
        self.btn_abrir.pack(side="left", pady=12)
        self.bind("<Escape>", lambda e: self.destroy())

    def mostrar(self):
        self.recargar()
        self.update_idletasks()
        x = self.padre.winfo_rootx() + max(0, (self.padre.winfo_width() -
                                               self.winfo_reqwidth()) // 2)
        y = self.padre.winfo_rooty() + px(60)
        self.geometry("+%d+%d" % (max(0, x), max(0, y)))
        self.deiconify()
        self.lift()
        try:
            self.grab_set()
        except tk.TclError:
            pass
        self.wait_window()

    def recargar(self):
        self.lista = self.datos.cobranzas()
        self.tv.delete(*self.tv.get_children())
        for i, x in enumerate(self.lista):
            tags = []
            if x["tipo"] == "segundo":
                tags.append("segundo")
            if not x["telefono"]:
                tags.append("sinwhatsapp")
            self.tv.insert("", "end", iid=str(i), tags=tuple(tags), values=(
                x["cliente"]["nombre"] + ("" if x["telefono"] else "  (sin teléfono)"),
                N.pesos(x["cliente"]["deuda"]), "%d días" % x["dias"],
                "1er aviso" if x["tipo"] == "primero" else "2do aviso"))
        if not self.lista:
            self.tv.insert("", "end", iid="nadie", values=(
                "No hay a quién cobrarle hoy.", "", "", ""))
            self.texto.delete("1.0", "end")

        sepuede, motivo = N.dia_de_cobranza()
        hora_ok, aviso_hora = N.hora_de_cobranza()
        aviso = motivo or aviso_hora
        if aviso and self.lista:
            self.lbl_cuando.config(text=aviso + "  Igual puedes mandarlo si quieres.")
            self.lbl_cuando.pack(anchor="w", fill="x", pady=(10, 0))
        else:
            self.lbl_cuando.pack_forget()
        self._botones()
        if self.lista:
            self.tv.selection_set("0")

    def _elegido(self):
        sel = self.tv.selection()
        if not sel or sel[0] == "nadie":
            return None
        return self.lista[int(sel[0])]

    def _mostrar_mensaje(self):
        x = self._elegido()
        self.texto.delete("1.0", "end")
        if x:
            self.texto.insert("1.0", x["texto"])
        self._botones()

    def _botones(self):
        x = self._elegido()
        self.btn_mandar.activar(bool(x))
        self.btn_nunca.activar(bool(x))
        self.btn_abrir.activar(bool(x))
        if x and not x["telefono"]:
            self.btn_mandar.config(text="Copiar el mensaje")
        else:
            self.btn_mandar.config(text="Mandar por WhatsApp")

    def mandar(self):
        x = self._elegido()
        if not x:
            return
        texto = self.texto.get("1.0", "end").strip()
        self.clipboard_clear()
        self.clipboard_append(texto)
        if x["telefono"]:
            webbrowser.open("https://wa.me/%s?text=%s"
                            % (x["telefono"], urllib.parse.quote(texto)))
        self.datos.anotar_recordatorio(x["cliente"]["id"], x["tipo"], texto,
                                       x["cliente"]["deuda"])
        self.padre.avisar("Recordatorio anotado para %s." % x["cliente"]["nombre"])
        if not x["telefono"]:
            messagebox.showinfo(
                "Copiado", "%s no tiene teléfono anotado.\n\nEl mensaje quedó copiado: "
                "pégalo en WhatsApp con Ctrl+V." % x["cliente"]["nombre"], parent=self)
        self.recargar()

    def no_molestar(self):
        x = self._elegido()
        if not x:
            return
        if not messagebox.askyesno(
                "No molestar",
                "¿Dejar de mandarle recordatorios a %s?\n\nSu deuda se sigue viendo "
                "igual; solo no aparecerá más en esta lista." % x["cliente"]["nombre"],
                parent=self):
            return
        self.datos.no_molestar(x["cliente"]["id"])
        self.recargar()

    def abrir_hoja(self):
        x = self._elegido()
        if x:
            self.destroy()
            self.padre.abrir_cliente(x["cliente"]["id"])


class DialogoNovedades(tk.Toplevel):
    """Lo que trae la versión nueva, y la invitación a poner la clave."""

    def __init__(self, padre, novedades):
        tk.Toplevel.__init__(self, padre, bg=BLANCO)
        self.withdraw()
        self.title("Novedades")
        self.resizable(False, False)
        self.transient(padre)
        self.padre = padre

        tk.Frame(self, bg=VERDE, height=4).pack(fill="x")
        cuerpo = tk.Frame(self, bg=BLANCO)
        cuerpo.pack(fill="both", expand=True, padx=26, pady=(18, 6))

        arriba = tk.Frame(cuerpo, bg=BLANCO)
        arriba.pack(fill="x")
        self.img = None
        try:
            import imagen_marca
            self.img = tk.PhotoImage(data=imagen_marca.CABECERA)
            tk.Label(arriba, image=self.img, bg=BLANCO).pack(side="left", padx=(0, 14))
        except Exception:
            pass
        letras = tk.Frame(arriba, bg=BLANCO)
        letras.pack(side="left")
        tk.Label(letras, text="El programa se actualizó", bg=BLANCO, fg=TINTA,
                 font=(FUENTE, 16, "bold")).pack(anchor="w")
        tk.Label(letras, text="Ahora tienes la versión %s" % VERSION, bg=BLANCO,
                 fg=ROJO, font=(FUENTE, 11, "bold italic")).pack(anchor="w")

        for version, puntos in novedades:
            tk.Label(cuerpo, text="VERSIÓN %s" % version, bg=BLANCO, fg=SUAVE,
                     font=(FUENTE, 8, "bold")).pack(anchor="w", pady=(14, 4))
            for p in puntos:
                fila = tk.Frame(cuerpo, bg=BLANCO)
                fila.pack(fill="x", pady=1)
                tk.Label(fila, text="•", bg=BLANCO, fg=ROJO,
                         font=(FUENTE, 11, "bold")).pack(side="left", anchor="n",
                                                         padx=(2, 8))
                tk.Label(fila, text=p, bg=BLANCO, fg=TINTA, font=(FUENTE, 10),
                         justify="left", wraplength=px(440), anchor="w").pack(
                    side="left", fill="x", expand=True)

        self.sin_clave = not padre.datos.hay_clave()
        if self.sin_clave:
            caja = tk.Frame(cuerpo, bg=VERDE_CLARO, highlightthickness=1,
                            highlightbackground=VERDE)
            caja.pack(fill="x", pady=(16, 0))
            tk.Label(caja, text="¿Pones ahora la clave de administrador?", bg=VERDE_CLARO,
                     fg=VERDE_OSCURO, font=(FUENTE, 11, "bold")).pack(anchor="w",
                                                                      padx=14, pady=(10, 2))
            tk.Label(caja, bg=VERDE_CLARO, fg=TINTA, font=(FUENTE, 10), justify="left",
                     wraplength=px(430),
                     text="Así nadie más puede marcar pagado ni borrar sin su permiso. "
                          "Después la puede cambiar cuando quiera, en el menú "
                          "Archivo → «Clave de administrador».").pack(anchor="w", padx=14,
                                                                      pady=(0, 12))

        pie = tk.Frame(self, bg=PAPEL)
        pie.pack(fill="x", side="bottom")
        Boton(pie, "Entendido", self.destroy, "claro" if self.sin_clave else "rojo").pack(
            side="right", padx=(6, 18), pady=12)
        if self.sin_clave:
            Boton(pie, "Poner la clave ahora", self.poner_clave, "verde").pack(
                side="right", pady=12)
        self.bind("<Escape>", lambda e: self.destroy())

    def mostrar(self):
        self.update_idletasks()
        x = self.padre.winfo_rootx() + max(0, (self.padre.winfo_width() -
                                               self.winfo_reqwidth()) // 2)
        y = self.padre.winfo_rooty() + px(50)
        self.geometry("+%d+%d" % (max(0, x), max(0, y)))
        self.deiconify()
        self.lift()
        try:
            self.grab_set()
        except tk.TclError:
            pass
        self.wait_window()

    def poner_clave(self):
        self.destroy()
        self.padre.clave_de_administrador()


class DialogoActualizar(tk.Toplevel):
    """Muestra que trae la version nueva y la instala."""

    def __init__(self, padre, info):
        tk.Toplevel.__init__(self, padre, bg=BLANCO)
        self.withdraw()
        self.title("Actualizar")
        self.resizable(False, False)
        self.transient(padre)
        self.padre, self.info = padre, info
        self.bajado = self.total = 0
        self.error = None
        self.listo = False

        cuerpo = tk.Frame(self, bg=BLANCO)
        cuerpo.pack(fill="both", expand=True, padx=24, pady=(18, 6))
        tk.Label(cuerpo, text="Hay una versión nueva", bg=BLANCO, fg=TINTA,
                 font=(FUENTE, 15, "bold")).pack(anchor="w")
        tk.Label(cuerpo, bg=BLANCO, fg=SUAVE, font=(FUENTE, 10),
                 text="Tienes la %s  ·  la nueva es la %s   (%d MB)"
                      % (VERSION, info["version"], round(info["tamano"] / 1048576.0))
                 ).pack(anchor="w", pady=(2, 10))

        notas = (info["notas"] or "").strip()
        if notas:
            marco = tk.Frame(cuerpo, bg=PAPEL, highlightthickness=1,
                             highlightbackground=LINEA)
            marco.pack(fill="x")
            texto = tk.Text(marco, height=8, width=52, bg=PAPEL, fg=TINTA, bd=0,
                            font=(FUENTE, 9), wrap="word", padx=10, pady=8,
                            highlightthickness=0)
            texto.insert("1.0", notas[:1500])
            texto.config(state="disabled")
            texto.pack(fill="x")

        tk.Label(cuerpo, bg=BLANCO, fg=SUAVE, font=(FUENTE, 9), justify="left",
                 wraplength=px(430),
                 text="Lo anotado no se toca: los clientes, las compras y los pagos "
                      "quedan donde están. El programa se cierra un momento y se "
                      "vuelve a abrir solo, ya actualizado.").pack(anchor="w", pady=(10, 0))

        self.barra = tk.Canvas(cuerpo, height=px(6), bg="#ECE7E1", highlightthickness=0,
                               bd=0)
        self.relleno = self.barra.create_rectangle(0, 0, 0, px(6), fill=VERDE, width=0)
        self.lbl = tk.Label(cuerpo, text="", bg=BLANCO, fg=SUAVE, font=(FUENTE, 9))

        pie = tk.Frame(self, bg=PAPEL)
        pie.pack(fill="x", side="bottom")
        self.btn_ok = Boton(pie, "Actualizar ahora", self.actualizar, "rojo")
        self.btn_ok.pack(side="right", padx=(6, 18), pady=12)
        self.btn_no = Boton(pie, "Después", self.destroy, "claro")
        self.btn_no.pack(side="right", pady=12)
        self.bind("<Escape>", lambda e: self.destroy())

    def mostrar(self):
        self.update_idletasks()
        x = self.padre.winfo_rootx() + (self.padre.winfo_width() - self.winfo_reqwidth()) // 2
        y = self.padre.winfo_rooty() + px(70)
        self.geometry("+%d+%d" % (max(0, x), max(0, y)))
        self.deiconify()
        self.lift()
        try:
            self.grab_set()
        except tk.TclError:
            pass
        self.wait_window()

    def actualizar(self):
        if not actualizador.se_puede_instalar():
            return messagebox.showinfo(
                "Solo en el programa instalado",
                "La actualización automática funciona en el programa instalado en "
                "Windows.\n\nAquí puedes bajarla a mano desde la página del "
                "proyecto.", parent=self)
        self.btn_ok.activar(False)
        self.btn_no.activar(False)
        self.barra.pack(fill="x", pady=(12, 4))
        self.lbl.pack(anchor="w")
        self.lbl.config(text="Bajando la actualización...")

        def bajar():
            try:
                ruta = actualizador.descargar(
                    self.info["url"],
                    avisar=lambda hecho, total: setattr(self, "bajado", hecho) or
                    setattr(self, "total", total))
                self.ruta = ruta
                self.listo = True
            except actualizador.ErrorDeActualizacion as e:
                self.error = str(e)
        threading.Thread(target=bajar, daemon=True).start()
        self.after(200, self._mirar)

    def _mirar(self):
        """La barra se mueve desde aquí: lo que baja corre en otro hilo."""
        if self.error:
            self.barra.pack_forget()
            self.lbl.config(text=self.error, fg=ROJO, wraplength=px(430), justify="left")
            self.btn_ok.activar(True)
            self.btn_no.activar(True)
            self.error = None
            return
        total = self.total or self.info["tamano"] or 1
        ancho = self.barra.winfo_width() or px(430)
        self.barra.coords(self.relleno, 0, 0,
                          ancho * min(1.0, self.bajado / float(total)), px(6))
        self.lbl.config(text="Bajando la actualización...  %d%%"
                             % int(100 * min(1.0, self.bajado / float(total))))
        if self.listo:
            self.lbl.config(text="Instalando. El programa se va a cerrar y a abrir solo.")
            self.update_idletasks()
            try:
                actualizador.instalar(self.ruta)
            except actualizador.ErrorDeActualizacion as e:
                return messagebox.showerror("No se pudo instalar", str(e), parent=self)
            self.after(800, self.padre.cerrar)
            return
        self.after(200, self._mirar)


class DialogoClave(Dialogo):
    """Pide la clave de administrador antes de cobrar o de borrar."""

    def __init__(self, padre, datos, accion):
        Dialogo.__init__(self, padre, "Clave de administrador", "Continuar", "rojo")
        self.datos = datos
        tk.Label(self.cuerpo, text="Se necesita la clave", bg=BLANCO, fg=TINTA,
                 font=(FUENTE, 15, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(self.cuerpo, bg=BLANCO, fg=SUAVE, font=(FUENTE, 10), justify="left",
                 wraplength=px(380),
                 text="Para %s hay que escribir la clave del local." % accion).grid(
            row=1, column=0, sticky="w", pady=(2, 0))
        self.e_clave = self.campo(1, "CLAVE", "")
        self.e_clave.config(show="•")
        tk.Label(self.cuerpo, bg=BLANCO, fg=PISTA, font=(FUENTE, 8),
                 text="Se pide cada vez, a propósito.").grid(row=4, column=0, sticky="w",
                                                             pady=(6, 0))

    def aceptar(self):
        if not self.datos.clave_sirve(self.e_clave.valor()):
            raise ValueError("Esa no es la clave.")
        return True


class DialogoPonerClave(Dialogo):
    """Pone, cambia o saca la clave de administrador. Solo el dueno puede."""

    def __init__(self, padre, datos):
        hay = datos.hay_clave()
        Dialogo.__init__(self, padre, "Clave de administrador",
                         "Cambiar la clave" if hay else "Poner la clave")
        self.datos = datos
        tk.Label(self.cuerpo, text="Clave de administrador", bg=BLANCO, fg=TINTA,
                 font=(FUENTE, 15, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(self.cuerpo, bg=BLANCO, fg=SUAVE, font=(FUENTE, 10), justify="left",
                 wraplength=px(390),
                 text="Con una clave puesta, el programa la pide antes de marcar "
                      "pagado, abonar, corregir, borrar o quitar un cliente. Anotar "
                      "lo que lleva la gente sigue sin pedir nada.\n\n"
                      "Se pide cada vez. Es la misma clave en el computador y en el "
                      "celular.").grid(
            row=1, column=0, sticky="w", pady=(2, 0))
        self.e_nueva = self.campo(1, "CLAVE NUEVA", "Al menos 4 números o letras")
        self.e_nueva.config(show="•")
        self.e_otra = self.campo(2, "ESCRÍBELA DE NUEVO", "")
        self.e_otra.config(show="•")
        if hay:
            tk.Label(self.cuerpo, bg=BLANCO, fg=SUAVE, font=(FUENTE, 9),
                     text="Para sacar la clave, deja las dos casillas vacías.").grid(
                row=6, column=0, sticky="w", pady=(8, 0))

    def aceptar(self):
        nueva, otra = self.e_nueva.valor(), self.e_otra.valor()
        if nueva != otra:
            raise ValueError("Las dos claves no son iguales.")
        if not nueva and not self.datos.hay_clave():
            raise ValueError("Escribe la clave que quieres poner.")
        try:
            sincronizador.poner_clave_admin(self.datos, nueva)
        except sincronizador.ErrorDeNube as e:
            raise ValueError(str(e))
        return "puesta" if nueva else "sacada"


class DialogoUsuarios(tk.Toplevel):
    """Quien puede entrar al libro: agregar gente y quitarles el acceso."""

    def __init__(self, padre, datos):
        tk.Toplevel.__init__(self, padre, bg=BLANCO)
        self.withdraw()
        self.title("Quién puede entrar")
        self.resizable(False, False)
        self.transient(padre)
        self.padre, self.datos = padre, datos

        cuerpo = tk.Frame(self, bg=BLANCO)
        cuerpo.pack(fill="both", expand=True, padx=22, pady=(18, 6))
        tk.Label(cuerpo, text="Quién puede entrar al libro", bg=BLANCO, fg=TINTA,
                 font=(FUENTE, 15, "bold")).pack(anchor="w")
        tk.Label(cuerpo, bg=BLANCO, fg=SUAVE, font=(FUENTE, 10), justify="left",
                 wraplength=px(440),
                 text="Cada persona entra con su propio correo y clave, desde el "
                      "celular o desde otro computador. Ve y anota lo mismo que aquí.").pack(
            anchor="w", pady=(2, 12))

        marco = tk.Frame(cuerpo, bg=BLANCO, highlightthickness=1, highlightbackground=LINEA)
        marco.pack(fill="both", expand=True)
        cols = ("correo", "rol", "desde")
        self.tv = ttk.Treeview(marco, columns=cols, show="headings", selectmode="browse",
                               height=6)
        for c, t, a, al in zip(cols, ("Correo", "Es", "Desde"), (260, 100, 100),
                               ("w", "w", "w")):
            self.tv.heading(c, text=t, anchor=al)
            self.tv.column(c, width=px(a), anchor=al, stretch=(c == "correo"))
        self.tv.pack(fill="both", expand=True)

        self.lbl = tk.Label(cuerpo, text="Consultando...", bg=BLANCO, fg=SUAVE,
                            font=(FUENTE, 9))
        self.lbl.pack(anchor="w", pady=(6, 0))

        pie = tk.Frame(self, bg=PAPEL)
        pie.pack(fill="x", side="bottom")
        Boton(pie, "Cerrar", self.destroy, "claro").pack(side="right", padx=(6, 18),
                                                         pady=12)
        self.btn_quitar = Boton(pie, "Quitar el acceso", self.quitar, "claro")
        self.btn_quitar.pack(side="left", padx=(18, 6), pady=12)
        Boton(pie, "+  Agregar persona", self.agregar, "rojo").pack(side="left", pady=12)
        self.bind("<Escape>", lambda e: self.destroy())

    def mostrar(self):
        self.update_idletasks()
        x = self.padre.winfo_rootx() + (self.padre.winfo_width() - self.winfo_reqwidth()) // 2
        y = self.padre.winfo_rooty() + px(80)
        self.geometry("+%d+%d" % (max(0, x), max(0, y)))
        self.deiconify()
        self.lift()
        try:
            self.grab_set()
        except tk.TclError:
            pass
        self.after(50, self.recargar)
        self.wait_window()

    def recargar(self):
        self.tv.delete(*self.tv.get_children())
        try:
            gente = sincronizador.usuarios(self.datos)
        except sincronizador.ErrorDeNube as e:
            self.lbl.config(text=str(e), fg=ROJO)
            return
        for g in gente:
            self.tv.insert("", "end", iid=g["correo"],
                           values=(g["correo"],
                                   "el dueño" if g.get("rol") == "dueno" else "ayudante",
                                   N.fecha_corta((g.get("desde") or "")[:10])))
        self.lbl.config(text="%d persona%s con acceso" % (len(gente),
                                                          "" if len(gente) == 1 else "s"),
                        fg=SUAVE)

    def agregar(self):
        if DialogoNuevoUsuario(self, self.datos).mostrar():
            self.recargar()

    def quitar(self):
        sel = self.tv.selection()
        if not sel:
            return
        correo = sel[0]
        if self.tv.item(correo, "values")[1] == "el dueño":
            return messagebox.showinfo("No se puede", "El dueño no se puede quitar.",
                                       parent=self)
        if not messagebox.askyesno(
                "Quitar el acceso",
                "¿Quitarle el acceso a %s?\n\nNo va a poder seguir viendo ni anotando "
                "en el libro. Lo que ya anotó se queda como está." % correo,
                icon="warning", parent=self):
            return
        try:
            sincronizador.quitar_acceso(self.datos, correo)
        except sincronizador.ErrorDeNube as e:
            return messagebox.showerror("No se pudo", str(e), parent=self)
        self.recargar()


class DialogoNuevoUsuario(Dialogo):
    """Crea la cuenta de otra persona y le da acceso al local."""

    def __init__(self, padre, datos):
        Dialogo.__init__(self, padre, "Agregar persona", "Crear y dar acceso")
        self.datos = datos
        tk.Label(self.cuerpo, text="Agregar persona", bg=BLANCO, fg=TINTA,
                 font=(FUENTE, 15, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(self.cuerpo, bg=BLANCO, fg=SUAVE, font=(FUENTE, 10), justify="left",
                 wraplength=px(380),
                 text="Se le crea una cuenta con este correo y esta clave. Con eso entra "
                      "desde su celular. Después él puede cambiarse la clave.").grid(
            row=1, column=0, sticky="w", pady=(2, 0))
        self.e_correo = self.campo(1, "CORREO", "Ej: mostrador@elbuencorte.cl", largo=80)
        self.e_clave = self.campo(2, "CLAVE QUE LE VAS A DAR", "Al menos 6 letras o números")

    def aceptar(self):
        try:
            sincronizador.crear_usuario(self.datos, self.e_correo.valor(),
                                        self.e_clave.valor())
        except sincronizador.ErrorDeNube as e:
            raise ValueError(str(e))
        return True


class DialogoCompra(Dialogo):
    def __init__(self, padre, compra):
        Dialogo.__init__(self, padre, "Corregir compra")
        self.datos, self.c = padre.datos, compra
        tk.Label(self.cuerpo, text="Corregir compra", bg=BLANCO, fg=TINTA,
                 font=(FUENTE, 15, "bold")).grid(row=0, column=0, sticky="w")
        self.e_fecha = self.campo(1, "FECHA", "hoy", N.fecha_txt(compra["fecha"]), 14, largo=30,
                                  ayuda="Ej: 7/9, ayer")
        self.e_det = self.campo(2, "QUÉ LLEVÓ", "", compra["detalle"], largo=80)
        self.e_monto = self.campo(3, "MONTO", "$", N.pesos(compra["monto"]), 14, tipo="monto")
        self.primero = self.e_det
        if compra["abonado"]:
            tk.Label(self.cuerpo, bg=BLANCO, fg=AMBAR, font=(FUENTE, 9),
                     text="Ya tiene %s abonados." % N.pesos(compra["abonado"])).grid(
                row=8, column=0, sticky="w", pady=(10, 0))

    def aceptar(self):
        fecha = N.leer_fecha(self.e_fecha.valor())
        if fecha is None:
            raise ValueError("No entiendo la fecha. Escríbela así: 7/9/2026.")
        if fecha > date.today().isoformat():
            raise ValueError("Esa fecha todavía no llega.")
        self.datos.editar_compra(self.c["id"], fecha, self.e_det.valor(),
                                 self.e_monto.valor())
        return True


class DialogoPago(Dialogo):
    """Abono: solo se pregunta cuanto entrega. La fecha es la del dia."""

    def __init__(self, padre, cliente, datos):
        Dialogo.__init__(self, padre, "Abonar", "Registrar abono", "verde")
        self.datos, self.cl = datos, cliente
        tk.Label(self.cuerpo, text="Abono de %s" % cliente["nombre"], bg=BLANCO, fg=TINTA,
                 font=(FUENTE, 15, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(self.cuerpo, text="Debe %s" % N.pesos(cliente["deuda"]), bg=BLANCO,
                 fg=ROJO_OSCURO, font=(FUENTE, 12, "bold")).grid(row=1, column=0,
                                                                 sticky="w")
        self.e_monto = self.campo(1, "¿CUÁNTO ABONA?", "$", "", 18, tipo="monto")
        self.lbl_prev = tk.Label(self.cuerpo, text="", bg=BLANCO, fg=VERDE,
                                 font=(FUENTE, 11, "bold"), justify="left",
                                 wraplength=px(360))
        self.lbl_prev.grid(row=4, column=0, sticky="w", pady=(12, 0))
        self.e_monto.bind("<KeyRelease>", lambda e: self._previa())
        self._previa()

    def _previa(self):
        """Antes de aceptar, cuanto va a quedar debiendo."""
        monto = N.leer_monto(self.e_monto.valor())
        deuda = self.cl["deuda"]
        if not monto:
            self.lbl_prev.config(text="", fg=VERDE)
        elif monto > deuda:
            self.lbl_prev.config(text="Es más de lo que debe. El vuelto es %s."
                                      % N.pesos(monto - deuda), fg=ROJO)
        elif monto == deuda:
            self.lbl_prev.config(text="Queda al día.", fg=VERDE)
        else:
            self.lbl_prev.config(text="Queda debiendo %s." % N.pesos(deuda - monto),
                                 fg=VERDE)

    def aceptar(self):
        fecha = date.today().isoformat()
        r = self.datos.recibir_pago(self.cl["id"], self.e_monto.valor(), fecha)
        r["fecha"] = fecha
        return r


# ==================================================================== inicio
def preparar_windows():
    """Letras nitidas con la pantalla escalada, y el icono propio en la barra."""
    if not sys.platform.startswith("win"):
        return
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "Macoem.LibroDeFiados")
    except Exception:
        pass


def main():
    # Antes de abrir nada: si ya hay una ventana, se trae esa y no se abre otra.
    if not instancia.tomar(N.carpeta_datos()):
        if not instancia.traer_al_frente(TITULO):
            raiz = tk.Tk()
            raiz.withdraw()
            messagebox.showinfo("Libro de Fiados",
                                "El programa ya está abierto.\n\n"
                                "Búscalo en la barra de tareas, abajo.")
            raiz.destroy()
        return 0
    preparar_windows()
    try:
        App(presentacion=True).mainloop()
    except Exception:
        try:
            import tkinter.messagebox as mb
            mb.showerror("Error", traceback.format_exc())
        except Exception:
            traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
