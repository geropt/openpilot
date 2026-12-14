# Compass MP — análisis del 14 de diciembre de 2026

Las nueve rutas contienen 63 segmentos. Se procesaron 62. El archivo de la ruta 4, segmento 8, falla al descomprimir. Las rutas 6 a 8 registran openpilot `69d42278a` con `safetyParam=0`. No documentan una prueba del código local más nuevo.

## Velocidad y validez CAN

El DBC entrega las cuatro velocidades de ABS_1 en m/s. La conversión predeterminada de `parse_wheel_speeds` dividía otra vez por 3,6. Se corrigió la unidad en el lector compartido FCA Giorgio. Las frecuencias medidas de EPS_2, ENGINE_1 y BCM_1 se ajustaron solo para Compass a 100, 100 y 4 Hz. La reproducción local de los ocho mensajes del parser pasó 288.223 actualizaciones con `canValid` verdadero después de descartar los primeros dos segundos por ruta. Esto prueba la lectura, no la actuación ni la integridad de todos los mensajes.

| Ruta | GPS con posición válida, precisión de velocidad <2 m/s y velocidad >8 m/s | Error absoluto medio antes | Después | Sesgo relativo mediano después |
|---|---:|---:|---:|---:|
| 6 | 934 | 45,29 km/h | 2,68 km/h | −4,20 % |
| 8 | 160 | 35,17 km/h | 2,07 km/h | −4,08 % |

Comparación por tiempo monotónico, sin ajustar latencias. Queda comprobar la escala y el efecto del rodado antes de aplicar una calibración.

## Crucero de fábrica

- Bus 0, `0x227` a 50 Hz, nibble alto del byte 1 contando desde cero. Estados candidatos 0 apagado, 1 disponible y 2 activo. El 4 aparece en cuatro muestras al salir del estado 2 en la ruta 8. Tratarlo como desconocido. El byte 0 de `0x7A9` del bus 1 coincide con la siguiente muestra de `0x227` salvo 27 de 21.872 comparaciones en las rutas 6 y 8 tras el arranque. Las dos lecturas podrían provenir de la misma ECU.
- Bus 0, `0x5D0`, bytes 0 y 1. Los 1.271 pares con velocidad positiva concuerdan en km/h y mph redondeadas. El byte 2 alterna entre 0x60 y 0xA0 durante el estado 2. Una consigna guardada persiste con 0x21 tras desactivarse. No inferir activación solo por velocidad positiva.
- Hay 5 intervalos en estado 2 en la ruta 6 y 7 en la 8. En la ruta 6, de 779,59 a 848,09 s desde el primer ABS_1, la consigna sube de 101 a 107 km/h. El bit 7 del supuesto botón `0x3C3` apareció antes, a 765,89 s. No aparece a ±1 s de ninguna de las 12 entradas. El bit 2 permanece 686 s en la ruta 7 con el auto detenido. Se retiró la identificación de botones en el DBC.
- Falta contrastar las transiciones con el cuadro, distinguir los modos de crucero y verificar la cancelación. Los campos del DBC quedan para observación. CarState conserva el crucero deshabilitado.

## Dirección

En las rutas 6 a 8, el campo heredado EPS_2.LKA_STATUS permanece en 0, los datos de 0x547 son cero y no aparece 0x1F6. Esto no permite localizar el comando de dirección ni deducir qué conector lo transporta. Falta una referencia independiente del estado de LaneSense y un esquema eléctrico de esta variante. Mantener la captura sin comandos del controlador.

## Investigación de la red y del radar frontal

El [manual argentino del Compass MY25, sección de homologaciones](https://www.jeep.com.ar/content/dam/cross-regional/latam/jeep/es_ar/postventa/manual-de-usuario/manuales-de-usuario/MU-COMPASS-MY25.pdf#page=381) identifica el radar frontal del ACC como H-23855. La [tabla de homologaciones](https://fccid.io/WPC) y la [documentación reglamentaria de Mercedes-Benz](https://www.mercedes-benz.lu/de/passengercars/services/manuals.html/cls-coupe-2021-03-c257-mbux/technische-daten/funkregulatorische-kennzeichnungen-kleiner-bauteile) relacionan ese registro con Bosch FR5CPCCF. El [documento del fabricante Bosch](https://device.report/m/9fca3b85fa6c78aff976a0d206d69eefda27b18622ce9f4d2c61d965c4dec0fa) describe las interfaces de la familia. La homologación identifica el tipo de radio, no el número de repuesto ni los buses conectados en esta unidad.

[Stellantis Brasil](https://www.media.stellantis.com/br-pt/jeep/press/novo-jeep-compass-2025-mais-performance-mais-seguranca-garantia-total-de-5-anos-e-versoes-ineditas-para-uma-oferta-ainda-mais-completa-e-imbativel) distingue el centrado activo combinado con ACC (ADA) de la corrección de salida de carril. Hay que distinguir ambos estados al etiquetar las capturas.

Un [informe de diagnóstico de otro Compass brasileño, modelo 2022](https://pt.scribd.com/document/714222285/988675118NKL09207-Scan-Report-Do-Veiculo-3) agrupa dirección EPS, cámara FFCM y airbag ORC en CAN-CH, y ACC y tablero IPC en CAN-C. Los registros de la ruta 6 del MY25 muestran respuestas de EPS y ORC en el bus 0 y del IPC en el bus 1 durante la identificación inicial. La asignación física del bus 1 fuera de esa ventana sigue abierta por la conmutación OBD. El [manual técnico del Commander, pp. 161–164](https://pt.scribd.com/document/999366134/Guia-Tecnico-Jeep-Commander) aporta otra pista sobre la participación del radar frontal en ADA. Ambos antecedentes requieren verificación específica en el Compass MY25.

No se encontró un esquema público del MY25 LATAM que identifique al emisor de la orden lateral ni evidencia suficiente para ubicar o descartar un CADM separado. La hipótesis prioritaria es investigar el módulo ACC del radar frontal y su relación con FFCM y EPS. La comprobación pendiente es conseguir la topología de ECU y las hojas de conexiones para el VIN, incluyendo redes privadas y variantes de equipamiento. El [portal técnico de Stellantis](https://www.technicalinformation.fiat.com/tech-info-web/web/easyAccess.do) describe el acceso a documentación de Jeep por suscripción. No se verificó la cobertura del VIN brasileño.

## Reproducción desde la raíz del espacio de trabajo

Los comandos suponen los directorios hermanos `opendbc/`, `openpilot/` y `rlogs-all/`, con segmentos de las rutas 0 a 8 en el formato original del 3X.

Usar el entorno de opendbc con NumPy y pycapnp, además de zstd. La extracción guarda CAN sin filtrar por dirección en un directorio temporal local. No subir estos archivos.

```sh
cache=$(mktemp -d)
opendbc/.venv/bin/python openpilot/tools/car_porting/compass/extraer.py "$cache"
PYTHONPATH=opendbc opendbc/.venv/bin/python openpilot/tools/car_porting/compass/replay.py "$cache"
opendbc/.venv/bin/python openpilot/tools/car_porting/compass/informe.py "$cache"
(cd opendbc && .venv/bin/python -m unittest opendbc.car.fca_giorgio.tests.test_compass -v)
```
