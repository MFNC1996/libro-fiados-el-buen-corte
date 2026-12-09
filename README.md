# Libro de Fiados · El Buen Corte

Libro de fiados para Windows de **Carnicería El Buen Corte**, Loncoche.
Una hoja por cliente: lo que se anotó, cuánto vale, lo que ya pagó y lo que queda pendiente.

**Para instalarlo:** en *Releases* descarga `LibroDeFiados-Setup.exe` y dale doble clic.
El manual de uso está en [LEEME.txt](LEEME.txt).

## Qué hace

- Lista de clientes con lo que debe cada uno, buscador y orden por deuda.
- Anotar es una sola fila: fecha (vacía = hoy), qué lleva y monto. Enter y listo.
- **La cuenta va separada por mes**, como la libreta de papel: enero por un lado, febrero por
  otro, cada uno con lo que debe. Así no hay que anotar «Pedrito enero» y «Pedrito febrero»
  como si fueran dos clientes. Se puede **pagar un mes entero de una vez** y dejar los otros
  debiendo; queda como un solo pago, y se deshace completo.
- Check de pagado en cada compra, y **Abonar** para lo que el cliente entrega a cuenta
  (ej.: debe $45.000, abona $30.000 y queda debiendo $15.000). Solo se escribe el monto: queda con la fecha del día,
  y se descuenta desde la compra más antigua.
- Al anotar, la fecha se escribe como se dice: `hoy`, `ayer`, `martes`, `13`, `martes 13`, `13 de octubre`, `13/10`.
- Se puede deshacer todo: volver una compra a pendiente o deshacer un abono completo.
- Estado de cuenta listo para imprimir o guardar como PDF, y mensaje para WhatsApp.
- Copia de seguridad automática cada día; copia manual y restauración desde el menú Archivo.
- **Cobranza asistida**: a los 30 días aparece el cliente en «A quién hay que cobrarle», con el
  mensaje de WhatsApp escrito; segundo aviso a los 10 días si no abonó. Nunca dos en la misma
  semana, interruptor «no molestar» por cliente, y respeta los días y horas que permite la ley.
- **Se actualiza solo**: avisa cuando hay versión nueva, baja el instalador, lo corre y vuelve a abrir.
- **Clave de administrador** (opcional): si el dueño la pone, se pide **cada vez** antes de cobrar,
  corregir, borrar o quitar; anotar nunca la pide. La misma clave en el computador y en el celular, guardada
  como huella PBKDF2 (nunca en claro) y verificada sin internet.
- Pantalla de carga con el logo girando como moneda (igual que la cartelera y las balanzas),
  y una sola ventana abierta a la vez.
- Al actualizar, cuenta las novedades e invita a poner la clave si todavía no hay.
- Las casillas de monto solo aceptan números y van marcando los puntos de los miles al escribir
  (1 → 10 → 100 → 1.000 → 10.000); teléfono solo números, espacios, `+` y guion.

## El celular

El mismo libro, en el celular del dueño: **https://mfnc1996.github.io/libro-fiados-el-buen-corte/**
Se entra con correo y clave, y desde ahí mismo se instala el acceso directo en la pantalla de inicio.
Si se olvida la clave, «¿Olvidaste tu clave?» manda un correo con un enlace para ponerla de nuevo.

Lo que se anota en el computador aparece en el celular y al revés, en unos segundos. Sin internet,
el programa del local sigue anotando y sube lo pendiente cuando vuelve la señal.

| Parte | Dónde |
|---|---|
| Base de datos compartida (Supabase) | [nube/esquema.sql](nube/esquema.sql), [nube/LEEME-nube.txt](nube/LEEME-nube.txt) |
| Sincronización del computador | [sincronizador.py](sincronizador.py) |
| Página del celular | [web/](web/) |
| Pruebas de la sincronización | [probar_nube.py](probar_nube.py), [web/probar_cuentas.js](web/probar_cuentas.js) |

## Cómo está hecho

Python con tkinter (viene con Python, sin dependencias) y SQLite.

| Archivo | Qué es |
|---|---|
| `app.py` | La ventana |
| `nucleo.py` | Datos y cuentas; no depende de la ventana |
| `estado_cuenta.py` | El estado de cuenta imprimible (HTML) |
| `instancia.py` | Una sola ventana abierta a la vez |
| `imagen_marca.py` | El logo en texto; lo genera `empaquetado/hacer_icono.py` |
| `probar_nucleo.py`, `probar_ventana.py` | Pruebas |
| `empaquetado/` | Receta del `.exe` (PyInstaller), instalador (Inno Setup), íconos y capturas |

Para probarlo en el computador:

```bash
python probar_nucleo.py && python probar_ventana.py && python app.py
```

Cada push a `main` hace que GitHub Actions, en Windows: corra las pruebas, arme el `.exe`,
lo abra y le saque capturas, arme el instalador, lo instale, lo abra, lo desinstale, y publique
la versión en *Releases*.

Los datos del local no están en el repositorio: viven en
`%LOCALAPPDATA%\LibroDeFiados\fiados.sqlite3` del computador donde se usa.

Desarrollado por Macoem.
