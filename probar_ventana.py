# -*- coding: utf-8 -*-
"""
Arma la ventana entera sin mostrarla y prueba el uso de todos los dias:
agregar un cliente, anotarle, marcar pagado, recibir un pago, deshacer.

Sirve para que la compilacion falle en GitHub y no en el computador del local.
"""
import os, sys, tempfile, threading
# La consola de Windows usa cp1252 y no sabe escribir simbolos como el del
# check; asi las pruebas no se caen por algo que no tiene que ver con la app.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp()
os.environ["XDG_DATA_HOME"] = os.environ["LOCALAPPDATA"]

# Si algo queda dando vueltas sin fin (la ventana colgada), la prueba falla
# en vez de quedarse esperando para siempre.
def _vigilante():
    print("\nFALLA: la ventana se quedo colgada mas de 90 segundos")
    sys.stdout.flush()
    os._exit(1)
_reloj = threading.Timer(90, _vigilante)
_reloj.daemon = True
_reloj.start()

import nucleo as N

try:
    import app
except ImportError as e:
    print("FALLA: no se pudo importar la ventana: %s" % e)
    sys.exit(1)

# Las preguntas se contestan solas: si a todo.
preguntas = []
app.messagebox.askyesno = lambda *a, **k: (preguntas.append(a[0]), True)[1]
app.messagebox.showinfo = lambda *a, **k: preguntas.append(a[0])
app.messagebox.showwarning = lambda *a, **k: preguntas.append(a[0])
app.webbrowser.open = lambda *a, **k: preguntas.append("navegador")
app.App._abrir = staticmethod(lambda ruta: preguntas.append("abrir " + ruta))
# Las pruebas no salen a internet: la revision de version se contesta aqui.
app.actualizador.hay_nueva = lambda version: (False, {"version": version})
# El aviso de novedades se prueba aparte, a proposito: si saltara solo en
# medio de las demas pruebas, dejaria la ventana esperando que alguien lo
# cierre y no terminaria nunca.
mostrar_novedades = app.App.mostrar_novedades
app.App.mostrar_novedades = lambda self: None

fallas = []
def check(nombre, cond):
    print(("  ok   " if cond else "FALLA ") + nombre)
    if not cond:
        fallas.append(nombre)

def al_dia():
    for _ in range(5):
        v.update()

v = app.App()
v.withdraw()
al_dia()

print("--- la ventana ---")
check("'by Macoem' en la cabecera", v.lbl_autor.cget("text") == "by Macoem")
check("'by Macoem' en la barra de titulo", "by Macoem" in v.title())
check("parte en el resumen", v.sel is None)
check("sin clientes muestra la bienvenida", v.caja_bienvenida.winfo_manager() == "pack")
check("por cobrar parte en $0", v.lbl_por_cobrar.cget("text") == "$0")
for nombre in ("tv_cli", "tv_compras", "tv_pagos", "tv_mayores", "e_buscar", "e_fecha",
               "e_detalle", "e_monto", "btn_anotar", "btn_recibir", "btn_pagar_todo",
               "lbl_deuda", "lbl_aviso", "lbl_respaldo"):
    check("existe %s" % nombre, hasattr(v, nombre))

print("\n--- una sola ventana a la vez ---")
import instancia
candado = tempfile.mkdtemp()
check("la primera toma el candado", instancia.tomar(candado) is True)
check("una segunda ya no puede", instancia.tomar(candado) is False)

print("\n--- agregar un cliente con el dialogo ---")
dlg = app.DialogoCliente(v, v.datos)
dlg.e_nombre.poner("Juan Pérez")
dlg.e_tel.poner("9 1234 5678")
cid = dlg.aceptar()
dlg.destroy()
check("quedo creado", v.datos.cliente(cid)["nombre"] == "Juan Pérez")
dlg = app.DialogoCliente(v, v.datos)
dlg.e_tel.poner("hola")
check("en el telefono no entran letras", dlg.e_tel.valor() == "")
dlg.e_tel.poner("+56 9 1234-5678")
check("numeros, espacios, + y guion si", dlg.e_tel.valor() == "+56 9 1234-5678")
check("la pista del telefono se ve igual (no la bloquea el filtro)",
      app.Campo(dlg.cuerpo, pista="Ej: 9 1234 5678", tipo="telefono").get()
      == "Ej: 9 1234 5678")
dlg.e_nombre.poner("juan perez")
dlg._ok()
check("un nombre repetido muestra el aviso en el dialogo",
      "Ya hay un cliente" in dlg.lbl_error.cget("text"))
dlg.destroy()
v.datos.agregar_cliente("Ana Soto")
v.recargar_todo()
al_dia()
check("la lista muestra a los dos", len(v.tv_cli.get_children()) == 2)

print("\n--- buscar ---")
v.e_buscar.poner("perez")
v.recargar_clientes()
check("encuentra sin tilde", v.tv_cli.get_children() == (str(cid),))
v._buscar_enter()
al_dia()
check("Enter con uno solo lo abre", v.sel == cid)
v.e_buscar.limpiar()
v.recargar_clientes()

print("\n--- abrir su hoja no deja la ventana colgada ---")
v.mostrar_inicio()
v.tv_cli.selection_set(str(cid))
al_dia()
check("elegirlo en la lista abre su hoja", v.sel == cid)
check("muestra el nombre", v.lbl_nombre.cget("text") == "Juan Pérez")
check("al dia", v.lbl_deuda.cget("text") == "AL DÍA")
check("sin deuda no se puede recibir pago", not v.btn_recibir.activo)

print("\n--- anotar desde la fila de arriba ---")
v.e_detalle.poner("Molida 1 kg")
v.e_monto.poner("8.990")
v.anotar()
al_dia()
check("anotado", v.datos.deuda(cid) == 8990)
check("se limpio el detalle", v.e_detalle.valor() == "")
check("se limpio el monto", v.e_monto.valor() == "")
check("la deuda se ve arriba", v.lbl_deuda.cget("text") == "$8.990")
check("el total general se actualiza", v.lbl_por_cobrar.cget("text") == "$8.990")
check("aparece en la tabla", len(v.tv_compras.get_children()) == 1)
check("con el check para pagar", "Pagar" in v.tv_compras.item(
    v.tv_compras.get_children()[0], "values")[0])
check("avisa abajo", "Anotado" in v.lbl_aviso.cget("text"))
v.e_fecha.poner("ayer")
v.e_detalle.poner("Costillar 2 kg")
v.e_monto.poner("15000")
check("al salir de la casilla el monto se ordena con puntos", v.e_monto.valor() == "15.000")
v.anotar()
al_dia()
check("con fecha de ayer", v.datos.compras_de(cid)[-1]["fecha"] ==
      N.leer_fecha("ayer"))
check("15000 anotado", v.datos.deuda(cid) == 8990 + 15000)
v.e_monto.poner("abc")
check("en el monto no entran letras", v.e_monto.valor() == "")
v.e_monto.poner("12a5")
check("ni mezcladas con numeros", v.e_monto.valor() == "")
v.e_monto.poner("-500")
check("ni el signo menos", v.e_monto.valor() == "")
v.e_monto.limpiar(); v.e_monto._entrar()
v.e_monto.insert("insert", "123456789012")         # como si lo escribiera de golpe
check("ni un numero larguisimo", app.tk.Entry.get(v.e_monto) == "")
v.e_monto.poner("$12.500")
check("el signo $ y los puntos si", v.e_monto.valor() == "12.500")

# Escribir 10000 numero por numero: los puntos se van marcando solos.
v.e_monto.limpiar()
v.e_monto._entrar()          # como cuando se pincha la casilla: se va la pista gris
vistos = []
for tecla in "10000":
    v.e_monto.insert("insert", tecla)
    v.e_monto._marcar_miles()
    vistos.append(app.tk.Entry.get(v.e_monto))
check("escribiendo 10000 se marcan los puntos solos",
      vistos == ["1", "10", "100", "1.000", "10.000"])
v.e_monto.insert("insert", "0")
v.e_monto._marcar_miles()
check("y sigue al agregar otro cero", app.tk.Entry.get(v.e_monto) == "100.000")
v.e_monto.icursor(3)                       # el cursor se queda donde iba
v.e_monto.insert("insert", "5")
v.e_monto._marcar_miles()
check("corrigiendo al medio queda bien", app.tk.Entry.get(v.e_monto) == "1.005.000")
check("el cursor no se va al final", v.e_monto.index("insert") == 5)
v.e_monto.limpiar()
v.e_detalle.poner("algo")
v.anotar()
check("sin monto no se anota", v.datos.deuda(cid) == 8990 + 15000)
check("y lo dice", "monto" in v.lbl_aviso.cget("text"))
v.e_monto.poner("0")
v.anotar()
check("un monto cero no se anota", v.datos.deuda(cid) == 8990 + 15000)
v.e_detalle.limpiar(); v.e_detalle._entrar()
v.e_detalle.insert("insert", "x" * 200)
check("el detalle tiene largo maximo", app.tk.Entry.get(v.e_detalle) == "")
v.e_detalle.insert("insert", "x" * 80)
check("80 letras si caben", len(app.tk.Entry.get(v.e_detalle)) == 80)
v.e_detalle.limpiar()
v.e_monto.limpiar()
v.e_detalle.limpiar(); v.e_monto.limpiar()
v.e_fecha.poner("99/99")
check("una fecha mala se nota al tiro", v._revisar_fecha() is None)
v.e_fecha.limpiar()

print("\n--- el check de pagado ---")
molida = [c for c in v.datos.compras_de(cid) if c["detalle"] == "Molida 1 kg"][0]["id"]
v.cambiar_pagada(molida)
al_dia()
check("queda pagada", v.datos._compra(molida)["estado"] == N.PAGADA)
check("baja la deuda", v.lbl_deuda.cget("text") == "$15.000")
check("en 'Por pagar' ya no sale", str(molida) not in v.tv_compras.get_children())
v.cambiar_filtro("todas")
check("en 'Todas' sale con el check", "Pagada" in v.tv_compras.item(str(molida), "values")[0])
v.cambiar_pagada(molida)
al_dia()
check("otro clic la deja pendiente (preguntando)", v.datos._compra(molida)["estado"]
      == N.PENDIENTE and preguntas[-1] == "Volver a pendiente")

print("\n--- abonar ---")
check("el boton dice ABONAR", v.btn_recibir.cget("text") == "ABONAR")
dlg = app.DialogoPago(v, v._cl, v.datos)
check("parte sin monto", dlg.e_monto.valor() == "")
check("solo pregunta el monto", not hasattr(dlg, "e_fecha") and not hasattr(dlg, "e_nota"))
dlg.e_monto.poner("treinta")
check("en el abono no entran letras", dlg.e_monto.valor() == "")
dlg.e_monto.poner("10.000")
dlg._previa()
check("dice cuanto queda debiendo", dlg.lbl_prev.cget("text") == "Queda debiendo $13.990.")
r = dlg.aceptar()
check("el abono queda con la fecha de hoy", r["fecha"] == N.date.today().isoformat())
dlg.destroy()
v.recargar_todo()
al_dia()
check("abonado", v.datos.deuda(cid) == 8990 + 15000 - 10000)
check("sale en pagos recibidos", len(v.tv_pagos.get_children()) == 1)
dlg = app.DialogoPago(v, v._cl, v.datos)
dlg.e_monto.poner("999.999")
dlg._previa()
check("si paga de mas lo avisa con el vuelto", "vuelto" in dlg.lbl_prev.cget("text"))
dlg._ok()
check("y no lo acepta", "saldo a favor" in dlg.lbl_error.cget("text"))
dlg.destroy()

print("\n--- deshacer ese pago ---")
v.nb.select(v.tab_pagos)
v.tv_pagos.selection_set(v.tv_pagos.get_children()[0])
al_dia()
v.deshacer_pago()
al_dia()
check("vuelve la deuda", v.datos.deuda(cid) == 8990 + 15000)

print("\n--- pago todo ---")
v.pago_todo()
al_dia()
check("al dia", v.datos.deuda(cid) == 0 and v.lbl_deuda.cget("text") == "AL DÍA")

print("\n--- corregir y borrar ---")
v.e_detalle.poner("Pollo")
v.e_monto.poner("6500")
v.anotar()
al_dia()
pollo = [c for c in v.datos.compras_de(cid) if c["detalle"] == "Pollo"][0]
dlg = app.DialogoCompra(v, v.datos._compra(pollo["id"]))
check("el monto a corregir parte con puntos", dlg.e_monto.valor() == "6.500")
dlg.e_fecha.poner("31/12/2099")
dlg._ok()
check("no deja poner una fecha que no llega", "no llega" in dlg.lbl_error.cget("text"))
dlg.e_fecha.poner("hoy")
dlg.e_monto.poner("letras")
check("en corregir tampoco entran letras", dlg.e_monto.valor() == "")
dlg.e_monto.poner("6.990")
dlg.aceptar()
dlg.destroy()
check("corregido", v.datos._compra(pollo["id"])["monto"] == 6990)
v.recargar_todo()
v.tv_compras.selection_set(str(pollo["id"]))
v.borrar_compra()
al_dia()
check("borrado", v.datos.deuda(cid) == 0)

print("\n--- estado de cuenta y WhatsApp ---")
v.imprimir_estado()
ruta = [p for p in preguntas if str(p).startswith("abrir ")][-1][6:]
check("se armo el archivo", os.path.exists(ruta))
contenido = open(ruta, encoding="utf-8").read()
check("con el nombre", "Juan P&eacute;rez" in contenido or "Juan Pérez" in contenido)
check("con el logo", "data:image/png;base64," in contenido)
v.whatsapp()
check("abre WhatsApp (tiene telefono)", preguntas[-1] == "navegador")
check("y deja el mensaje copiado", "Hola Juan" in v.clipboard_get())

print("\n--- quitar de la lista ---")
v.quitar_cliente()
al_dia()
check("con historia queda archivado", not v.datos.cliente(cid)["activo"])
check("vuelve al resumen", v.sel is None)
check("ya no sale en la lista", str(cid) not in v.tv_cli.get_children())
v.var_archivados.set(True)
v.recargar_clientes()
check("sale con 'Mostrar archivados'", str(cid) in v.tv_cli.get_children())

print("\n--- resumen ---")
ana = [c for c in v.datos.clientes() if c["nombre"] == "Ana Soto"][0]["id"]
v.datos.anotar(ana, "Asado", 20000)
v.mostrar_inicio()
v.recargar_todo()
al_dia()
check("sale en los que deben", str(ana) in v.tv_mayores.get_children())
check("tarjeta por cobrar", v.tarjetas["por_cobrar"][1].cget("text") == "$20.000")

print("\n--- el resto de los botones ---")
v._ordenar("deuda")
check("ordenar por deuda: Ana primero", v.tv_cli.get_children()[0] == str(ana))
v._ordenar("nombre")
v.tv_mayores.selection_set(str(ana))
v._abrir_mayor()
al_dia()
check("doble clic en el resumen abre la hoja", v.sel == ana)
v.datos.anotar(ana, "Pollo", 5000)
v.datos.anotar(ana, "Longaniza", 3000)
v.recargar_todo()
v.tv_compras.selection_set(v.tv_compras.get_children())
v.marcar_pagadas()
al_dia()
check("marcar varias pagadas de una vez", v.datos.deuda(ana) == 0)
v.cambiar_filtro("todas")
v.tv_compras.selection_set(v.tv_compras.get_children())
v.marcar_pendientes()
al_dia()
check("y volverlas pendientes de una vez", v.datos.deuda(ana) == 28000)
v.mostrar_inicio()
v.abrir_cliente(cid)
v.reactivar_cliente()
al_dia()
check("un archivado vuelve a la lista", v.datos.cliente(cid)["activo"] == 1)
v.como_se_usa()
v.acerca_de()
check("ayuda y acerca de abren", preguntas[-2:] == ["Cómo se usa", "Acerca de"])
v.mostrar_inicio()
al_dia()

print("\n--- la cuenta por meses ---")
# El caso real: en el local anotaban "Pedrito enero" y "Pedrito febrero" como
# dos clientes para saber de que mes venia la deuda.
pedrito = v.datos.agregar_cliente("Pedrito")
v.datos.anotar(pedrito, "Asado", 20000, "2026-01-10")
v.datos.anotar(pedrito, "Pollo", 5000, "2026-01-22")
v.datos.anotar(pedrito, "Costillar", 30000, "2026-02-05")
v.abrir_cliente(pedrito)
v.cambiar_filtro("todas")
al_dia()

ramas = v.tv_compras.get_children()
check("arriba van los meses, no las compras",
      list(ramas) == [app.MES + "2026-02", app.MES + "2026-01"])
check("el mes dice su nombre",
      v.tv_compras.item(app.MES + "2026-01", "text").strip() == "Enero 2026")
check("enero tiene sus dos compras adentro",
      len(v.tv_compras.get_children(app.MES + "2026-01")) == 2)
check("y febrero una", len(v.tv_compras.get_children(app.MES + "2026-02")) == 1)
check("el mes muestra su total",
      v.tv_compras.set(app.MES + "2026-01", "monto") == "$25.000")
check("y lo que falta", v.tv_compras.set(app.MES + "2026-01", "falta") == "$25.000")
check("el resumen cuenta los meses", "3 compras en 2 meses" in v.lbl_total_vista.cget("text"))

# Pagar SOLO enero deja febrero debiendo.
pagos_antes = len(v.datos.pagos_de(pedrito))
v.pagar_el_mes("2026-01")
al_dia()
check("enero quedo pagado",
      sum(c["falta"] for c in v.datos.compras_de(pedrito)
          if c["fecha"].startswith("2026-01")) == 0)
check("febrero sigue debiendo", v.datos.deuda(pedrito) == 30000)
check("quedo UN solo pago, no uno por compra",
      len(v.datos.pagos_de(pedrito)) == pagos_antes + 1)
check("y avisa cual mes fue", "nero" in v.lbl_aviso.cget("text"))

v.cambiar_filtro("todas")
al_dia()
check("enero se ve pagado en la lista",
      "☑" in v.tv_compras.set(app.MES + "2026-01", "chk"))
check("febrero todavia se puede pagar",
      "Pagar mes" in v.tv_compras.set(app.MES + "2026-02", "chk"))

# Elegir la fila del mes y usar el boton hace lo mismo.
v.tv_compras.selection_set(app.MES + "2026-02")
al_dia()
check("con un mes elegido se puede pagar", v.btn_pagada.activo)
check("pero no corregirlo", not v.btn_editar_compra.activo)
check("ni borrarlo", not v.btn_borrar_compra.activo)
v.marcar_pagadas()
al_dia()
check("el boton paga el mes elegido", v.datos.deuda(pedrito) == 0)

# Y se puede deshacer entero.
v.tv_compras.selection_set(app.MES + "2026-02")
v.marcar_pendientes()
al_dia()
check("volver atras el mes entero", v.datos.deuda(pedrito) == 30000)

# Un mes sin nada que pagar no hace nada al apretarlo.
deuda_antes = v.datos.deuda(pedrito)
v.pagar_el_mes("2026-01")
al_dia()
check("pagar un mes ya pagado no hace nada", v.datos.deuda(pedrito) == deuda_antes)
v.pagar_el_mes("2019-05")
al_dia()
check("y un mes que no existe tampoco", v.datos.deuda(pedrito) == deuda_antes)

# Pedrito se va de la lista: sus compras son de enero y febrero, y si quedara
# debiendo saldria en la cobranza y ensuciaria las pruebas de mas abajo.
v.pagar_el_mes("2026-02")
al_dia()
check("Pedrito queda al dia", v.datos.deuda(pedrito) == 0)
v.datos.quitar_cliente(pedrito)

v.mostrar_inicio()
al_dia()

print("\n--- la cuenta y los usuarios ---")
check("parte sin conectar", not app.sincronizador.hay_sesion(v.datos))
check("el programa ya sabe a que servidor conectarse", v.datos.config("url").startswith("https://"))
check("y a que local", len(v.datos.config("local_id")) == 36)
dlg = app.DialogoCuenta(v, v.datos)
dlg.e_correo.poner("dueno@local.cl")
dlg._ok()
check("sin internet, entrar avisa y no deja la sesion a medias",
      dlg.lbl_error.cget("text") != "" and not app.sincronizador.hay_sesion(v.datos))
dlg.destroy()
# Con la sesion puesta a mano (como si ya hubiera entrado), la pantalla de
# usuarios se arma y muestra a la gente.
v.datos.guardar_config("refresco", "de-mentira")
app.sincronizador.usuarios = lambda datos: [
    {"correo": "dueno@local.cl", "rol": "dueno", "desde": "2026-09-01T10:00:00Z"},
    {"correo": "mostrador@local.cl", "rol": "ayudante", "desde": "2026-09-16T10:00:00Z"}]
du = app.DialogoUsuarios(v, v.datos)
du.recargar()
check("la lista muestra a los dos", len(du.tv.get_children()) == 2)
check("y dice quien es el dueno",
      du.tv.item("dueno@local.cl", "values")[1] == "el dueño")
du.tv.selection_set("dueno@local.cl")
du.quitar()
check("no deja quitar al dueno", preguntas[-1] == "No se puede")
quitados = []
app.sincronizador.quitar_acceso = lambda datos, correo: quitados.append(correo)
du.tv.selection_set("mostrador@local.cl")
du.quitar()
check("y si deja quitar al ayudante", quitados == ["mostrador@local.cl"])
du.destroy()
v.datos.guardar_config("refresco", "")

print("\n--- la pantalla de cobranzas ---")
from datetime import timedelta as _td
atrasado = v.datos.agregar_cliente("Deudor Antiguo", "9 7777 8888")
viejo_hace = (N.date.today() - _td(days=40)).isoformat()
v.datos.anotar(atrasado, "Asado de tira", 18000, viejo_hace)
sin_tel = v.datos.agregar_cliente("Sin Teléfono")
v.datos.anotar(sin_tel, "Pernil", 9000, viejo_hace)
v.recargar_todo()
al_dia()
check("el resumen avisa a cuantos hay que cobrarles",
      "(2)" in v.btn_cobranzas.cget("text"))
co = app.DialogoCobranzas(v, v.datos)
co.recargar()
check("los dos salen en la lista", len(co.tv.get_children()) == 2)
check("y marca al que no tiene telefono",
      any("sin teléfono" in co.tv.item(i, "values")[0] for i in co.tv.get_children()))
co.tv.selection_set("0")
co._mostrar_mensaje()
check("muestra el mensaje listo", "cuenta pendiente" in co.texto.get("1.0", "end"))
check("con el monto", "$18.000" in co.texto.get("1.0", "end") or
      "$9.000" in co.texto.get("1.0", "end"))
co.mandar()
check("al mandarlo queda anotado", v.datos.ultimo_recordatorio(atrasado) is not None or
      v.datos.ultimo_recordatorio(sin_tel) is not None)
check("y sale de la lista de hoy", len(co.tv.get_children()) == 1)
co.tv.selection_set("0")
co.no_molestar()
check("se puede marcar 'no molestar'", len(co.tv.get_children()) == 1 and
      co.tv.item(co.tv.get_children()[0], "values")[0] == "No hay a quién cobrarle hoy.")
co.destroy()
v.recargar_todo()
al_dia()
check("y el resumen vuelve a quedar sin pendientes",
      "(" not in v.btn_cobranzas.cget("text"))

print("\n--- las novedades al actualizar ---")
check("un computador recien instalado no tiene nada que contar al principio",
      v.datos.config("novedad_vista") in ("", app.VERSION))
v.datos.guardar_config("novedad_vista", "1.2.1")      # como el local que viene de la 1.2
pendientes = v.novedades_pendientes()
check("desde la 1.2.1 hay varias novedades que contar", len(pendientes) >= 3)
check("y la primera es la del celular",
      any("celular" in p for _, puntos in pendientes for p in puntos))
check("se cuenta lo de la clave",
      any("CLAVE DE ADMINISTRADOR" in p for _, puntos in pendientes for p in puntos))
check("y lo de la cobranza",
      any("cobrarle" in p for _, puntos in pendientes for p in puntos))
nov = app.DialogoNovedades(v, pendientes)
check("como no hay clave puesta, invita a ponerla", nov.sin_clave is True)
nov.destroy()
v.datos.guardar_huella(*N.huella_clave("1234"))
nov = app.DialogoNovedades(v, pendientes)
check("si ya tiene clave, no insiste", nov.sin_clave is False)
nov.destroy()
v.datos.guardar_huella("", "", 0)
app.DialogoNovedades.mostrar = lambda self: self.destroy()   # se cierra sola
mostrar_novedades(v)
check("despues de verlas queda anotado", v.datos.config("novedad_vista") == app.VERSION)
check("y no se vuelven a mostrar", v.novedades_pendientes() == [])

print("\n--- el logo que gira como moneda ---")
check("la cabecera tiene los cuadros", len(v.cuadros_marca) > 5)
antes = v.logo_cabecera.cget("image")
v._vuelta_marca = 0
v._girar_marca()
al_dia()
check("al girar cambia la imagen", v.logo_cabecera.cget("image") != antes)
for _ in range(len(v.cuadros_marca) + 5):     # hasta terminar la vuelta
    if v._vuelta_marca < 0:
        break
    v._girar_marca()
v._girar_marca()                              # y queda de frente de nuevo
al_dia()
check("y vuelve a quedar de frente", v.logo_cabecera.cget("image") == antes)

print("\n--- el aviso de version nueva ---")
check("al principio no hay aviso", v.lbl_version.cget("text") == "")
v._hay_version_nueva({"version": "9.9.9", "notas": "Arregla algo",
                      "url": "http://x/LibroDeFiados-Setup.exe", "tamano": 14000000})
check("avisa abajo", "9.9.9" in v.lbl_version.cget("text"))
dlg = app.DialogoActualizar(v, v.nueva_version)
check("la ventanita dice las dos versiones",
      app.VERSION in dlg.winfo_children()[0].winfo_children()[1].cget("text"))
dlg.actualizar()
check("fuera de Windows explica que no se instala sola",
      preguntas[-1] == "Solo en el programa instalado")
dlg.destroy()

print("\n--- la clave de administrador ---")
check("sin clave puesta, no se pide nada", v.puede("probar") is True)
huella, sal, vueltas = N.huella_clave("1234")
v.datos.guardar_huella(huella, sal, vueltas)
check("ahora el programa sabe que hay clave", v.datos.hay_clave())
check("la clave correcta sirve", v.datos.clave_sirve("1234"))
check("otra no", not v.datos.clave_sirve("9999"))
check("la clave no se guarda tal cual en el archivo",
      "1234" not in str(dict((f["clave"], f["valor"]) for f in
                             v.datos.cx.execute("SELECT * FROM ajustes"))))

# Se contesta la ventanita como lo haria una persona.
def responder(clave):
    original = app.DialogoClave.mostrar
    def falsa(self):
        self.e_clave.poner(clave)
        self._ok()
        return self.resultado
    app.DialogoClave.mostrar = falsa
    return original

original = responder("mala")
check("con la clave equivocada no deja pasar", v.puede("probar") is False)
responder("1234")
check("con la clave correcta deja pasar", v.puede("probar") is True)
check("y la vuelve a pedir la vez siguiente: no queda suelta",
      v.puede("probar") is True)       # pasa, pero porque la vuelve a escribir
pedidas = []
app.DialogoClave.mostrar = lambda self: (pedidas.append(1), None)[1]
check("si se cancela, no deja pasar", v.puede("probar") is False)
check("y la pidio de nuevo", len(pedidas) == 1)
app.DialogoClave.mostrar = original

print("\n--- con clave puesta, cobrar y borrar la piden ---")
cid2 = v.datos.agregar_cliente("Cliente de la clave")
compra = v.datos.anotar(cid2, "Pernil", 7000)
v.abrir_cliente(cid2)
al_dia()
preguntadas = []
app.DialogoClave.mostrar = lambda self: (preguntadas.append(self.cuerpo.winfo_children()[1]
                                                            .cget("text")), None)[1]
v.cambiar_pagada(compra)
check("marcar pagada pide la clave", len(preguntadas) == 1)
check("y no se marco", v.datos._compra(compra)["estado"] == N.PENDIENTE)
v.tv_compras.selection_set(compra)
v.borrar_compra()
check("borrar tambien la pide", len(preguntadas) == 2)
check("y no se borro", len(v.datos.compras_de(cid2)) == 1)
v.recibir_pago()
check("abonar tambien", len(preguntadas) == 3)
v.cambiar_pagada(compra)
check("y la pide otra vez en la compra siguiente, sin plazo de gracia",
      len(preguntadas) == 4)
v.quitar_cliente()
check("quitar al cliente tambien", len(preguntadas) == 5)
check("los avisos dicen para que es", all("Para " in t for t in preguntadas))

print("\n--- anotar no pide nada: es lo del dia a dia ---")
v.e_detalle.poner("Chuleta")
v.e_monto.poner("5000")
v.anotar()
al_dia()
check("se anoto sin preguntar", v.datos.deuda(cid2) == 7000 + 5000)
check("y siguen sin pedirse mas claves", len(preguntadas) == 5)
app.DialogoClave.mostrar = original
v.datos.guardar_huella("", "", 0)
v.mostrar_inicio()
al_dia()

print("\n--- cerrar deja la copia del dia ---")
v.cerrar()
copias = os.listdir(os.path.join(N.carpeta_datos(), "respaldos"))
check("hay copia de hoy", any(N.date.today().isoformat() in c for c in copias))

print("\n--- la pantalla de carga al abrir ---")
os.environ["LIBRO_PRESENTACION_SEGUNDOS"] = "1"
visto = {}
v = app.App(presentacion=True)
check("mientras carga, la ventana esta escondida", v.state() == "withdrawn")
check("y se ve la pantalla de carga", v._splash is not None and v._splash.winfo_exists())
check("con el nombre del local", any(
    getattr(w, "cget", None) and "Carnicería El Buen Corte" in str(w.cget("text"))
    for w in v._splash.winfo_children()[0].winfo_children() if isinstance(w, app.tk.Label)))
check("dice lo que esta cargando", "Cargando" in v._splash.lbl.cget("text"))
check("el logo tiene los cuadros de la moneda", len(v._splash.cuadros) > 5)
v._splash._vuelta = 0
v._splash._girar()
check("y gira sin caerse", v._splash.winfo_exists())

def despues_de_cargar():
    visto["estado"] = v.state()
    visto["splash"] = v._splash
    v.cerrar()
v.after(2500, despues_de_cargar)
v.mainloop()
check("despues se abre la ventana", visto.get("estado") in ("normal", "zoomed"))
check("y la pantalla de carga se va", visto.get("splash", 1) is None)

print()
if fallas:
    print("FALLARON %d PRUEBAS:" % len(fallas))
    for f in fallas:
        print("  - " + f)
    sys.stdout.flush()
    os._exit(1)
print("Todo bien.")
sys.stdout.flush()
os._exit(0)
