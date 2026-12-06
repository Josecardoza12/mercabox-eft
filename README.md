# MercaBox – Solución de datos no relacionales (EFT BDY0101)

Evaluación Final Transversal de **BDY0101 Bases de Datos No Relacionales** (Duoc UC, sede Melipilla).

**Integrantes:** José Ignacio Cardoza Miranda · Rimsky Farías

Solución completa para MercaBox, tienda online con ventas del primer semestre de 2025:

- carga de datos en **MongoDB Atlas**,
- consultas y CRUD con **PyMongo**,
- proceso **ETL** con **Pandas**,
- **API REST** con **Flask**,
- dashboard en **Atlas Charts**.

![Arquitectura](capturas/00_arquitectura.png)

## Contenido del repositorio

| Archivo | Descripción |
|---|---|
| `conexion.py` | Conexión compartida a Atlas. Lee `MONGO_URI` o la pide por teclado; no contiene credenciales. |
| `cargar.py` | Carga `clientes.json`, `productos.json` y `pedidos.json` en la base `mercabox` (archivo del anexo). |
| `consultas.py` | Consultas Q1 a Q4: filtro y proyección, `$unwind`, `$group` y `$lookup`. |
| `crud.py` | Operaciones CRUD: crear, leer y eliminar un cliente, y actualizar el precio de un producto. |
| `etl.py` | ETL con transformaciones T1 a T6: genera `pedidos_limpios` y `detalle_ventas` en `mercabox_analitica`. |
| `api.py` | API Flask con `GET /kpis` y `GET /top-productos`. |
| `agregar_pedidos.py` | Agrega 10 pedidos para la prueba de actualización (archivo del anexo). |
| `capturas/` | Evidencias de cada paso, sin credenciales. |

## Requisitos

- Python 3.10 o superior.
- Un clúster de MongoDB Atlas (M0 gratuito) con:
  - un usuario con rol `readWriteAnyDatabase`;
  - tu IP agregada en la IP Access List.
- Dependencias:

```
py -m pip install -r requirements.txt
```

## Paso a paso (PowerShell)

### 1. Definir la cadena de conexión

Se define solo en la terminal; nunca se guarda en el código.

```
$env:MONGO_URI="mongodb+srv://USUARIO:CLAVE@CLUSTER.mongodb.net/"
```

Si no se define, cada script la pide por teclado sin mostrarla en pantalla.

### 2. Cargar los datos

Crea la base `mercabox`:

```
py cargar.py
```

Resultado esperado: 200 clientes, 60 productos y 1.525 pedidos.

### 3. Consultas y CRUD

```
py consultas.py
py crud.py
```

### 4. ETL

Crea la base `mercabox_analitica`. El script es idempotente: borra y reescribe las colecciones en cada ejecución.

```
py etl.py
```

| Transformación | Resultado |
|---|---|
| T1 – Eliminar pedidos duplicados | 1.525 → 1.500 pedidos |
| T2 – Normalizar regiones | 17 variantes → 7 regiones |
| T3 – Precio unitario a número | 270 precios en texto convertidos |
| T4 – Fecha a tipo Date y campo `mes` (AAAA-MM) | Fechas y meses listos para agrupar |
| T5 – Desanidar ítems y unir con productos y clientes | 2.601 ítems |
| T6 – Campos `total`, `completado` y `cliente_nuevo` | Calculados para cada pedido |

Colecciones generadas: `pedidos_limpios` (1.500 documentos) y `detalle_ventas` (2.103 documentos, solo pedidos Completado).

### 5. API

```
py api.py
```

Con la API corriendo, abrir:

- http://127.0.0.1:5000/kpis
- http://127.0.0.1:5000/top-productos

### 6. Dashboard

En Atlas Charts, el dashboard **MercaBox – Panel de ventas** usa como fuente solo `mercabox_analitica`. Contiene:

- 4 KPIs (K1 a K4) con su meta en el título;
- V1 Ventas por mes (línea);
- V2 Ventas por categoría (columnas);
- V3 Ventas por región (columnas);
- V4 Ventas por campaña (columnas);
- V5 Top 10 clientes (tabla);
- filtro por región vinculado a ambas colecciones;
- auto-refresh.

### 7. Prueba de actualización

```
py agregar_pedidos.py
py etl.py
```

Luego se refresca el dashboard.

## Resultados

| KPI | Meta | Antes | Después de la actualización | ¿Cumple? |
|---|---|---|---|---|
| K1 Ventas totales | ≥ $110.000.000 | $117.482.100 | $119.065.900 | Sí |
| K2 Ticket promedio | ≥ $100.000 | $96.376 | $96.880 | No |
| K3 Tasa de conversión | ≥ 80% | 81,3% | 81,4% | Sí |
| K4 Pedidos de clientes nuevos | ≥ 25% | 21,7% | 21,7% | No |

## Capturas

| Paso | Captura |
|---|---|
| Carga de datos | ![](capturas/01_carga_datos.png) |
| Colecciones en Compass | ![](capturas/02_compass_mercabox.png) |
| Consultas Q1 a Q3 | ![](capturas/03_consultas_q1_q3.png) |
| Consulta Q4 | ![](capturas/04_consulta_q4.png) |
| CRUD | ![](capturas/05_crud.png) |
| ETL | ![](capturas/06_etl.png) |
| API /kpis | ![](capturas/07_api_kpis.png) |
| API /top-productos | ![](capturas/08_api_top_productos.png) |
| API en la terminal | ![](capturas/09_api_terminal.png) |
| Dashboard: KPIs | ![](capturas/10_dashboard_kpis.png) |
| Dashboard: V1 a V4 | ![](capturas/11_dashboard_graficos.png) |
| Dashboard: V5 | ![](capturas/12_dashboard_v5.png) |
| Filtro por región | ![](capturas/13_dashboard_filtro_region.png) |
| Auto-refresh | ![](capturas/14_auto_refresh.png) |
| KPIs antes de la actualización | ![](capturas/15_kpis_antes.png) |
| ETL después de la actualización | ![](capturas/16_etl_despues_actualizacion.png) |

## Seguridad

- El repositorio no contiene contraseñas ni cadenas de conexión.
- La conexión se entrega en tiempo de ejecución mediante la variable de entorno `MONGO_URI`.
