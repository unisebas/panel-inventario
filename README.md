# Panel de inventario

Proyecto de demostración: un panel web para controlar entradas, salidas y existencias. **Todos los datos son inventados** y no corresponden a ninguna empresa.

![Captura del panel](docs/panel.png)

## Qué hace

- Muestra indicadores: valor del inventario, entradas, salidas y productos bajo el mínimo.
- Grafica los movimientos por día (por semana en el rango de 90 días) y el valor por categoría.
- Lista los productos con su estado, con búsqueda por nombre o código.
- Registra entradas y salidas, sin permitir que las existencias queden negativas.
- Tema oscuro y claro, y se adapta a pantallas de celular.

## Tecnologías

- **API:** Python, FastAPI y SQLAlchemy 2.0.
- **Base de datos:** SQLite.
- **Interfaz:** HTML, CSS y JavaScript sin librerías; los gráficos se dibujan con SVG.
- **Pruebas:** pytest.

## Ejecutarlo

```bash
python -m venv .venv
.venv\Scripts\activate      # en Linux o macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:create_app --factory
```

Abre http://127.0.0.1:8000. La documentación de la API queda en http://127.0.0.1:8000/docs.

## Pruebas

```bash
python -m pytest
```

## Decisiones de diseño

- **Las existencias no pueden quedar negativas.** La salida se hace con un `UPDATE` condicionado, así dos salidas al mismo tiempo no descuentan de más, y la tabla además tiene una restricción `CHECK`.
- **Un movimiento y su efecto se guardan juntos**, en la misma transacción.
- **Separación por capas:** `main.py` expone la API, `services.py` tiene las reglas y `database.py` los modelos.
- **Los datos se muestran como texto**, nunca como HTML, para evitar inyección de código en la página.

## Lo que no tiene

Es una demostración: no hay inicio de sesión ni roles, así que no está pensada para publicarse en internet tal como está.

## Autoría

Desarrollado con ayuda de un asistente de inteligencia artificial.
