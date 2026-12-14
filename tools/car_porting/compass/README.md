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

## Bus 1 y acelerador — segunda revisión

El [manual de servicio para Compass Latitude 2025, sección Lane Departure Warning](https://lemon-manuals.la/Jeep/2025/Compass%20Latitude/Repair%20and%20Diagnosis%20%28Single%20Page%29/Accessories%20%26%20Equipment/Collision%2FAvoidance/Chime%2FBuzzer%2FDriver%20Assist%20%28Service%20Information%29/Description%20And%20Operation/Lane%20Departure%20Warning/Notes/) describe una red CAN privada entre la cámara frontal y el módulo ACC. Es una referencia de otra variante. Los datos del Compass brasileño son compatibles con esa topología. La ruta 6 registra 41.436 ciclos de 0x2C2 frente a 40.938 de 0x200 en unos 1.660 s. El bus contiene grupos con distintas cadencias.

El lector de Chrysler en `opendbc/car/chrysler/radar_interface.py` y el DBC de fusión privada de Pacifica sirvieron para identificar diez pares en el bus 1. La familia 0x2C2 a 0x2D4 lleva posición y la familia 0x2A2 a 0x2B4 lleva movimiento, ambas con paso 2. Se emparejaron 882.238 de 882.260 observaciones por contador y proximidad temporal. Los seis bits superiores del byte 4 de movimiento se comportan como identificador. No se repitió ningún ID positivo dentro de un mismo ciclo válido.

Se comparó la variación de distancia longitudinal con la velocidad relativa media en ventanas de 0,4 s, exigiendo ID estable, distancia positiva y contadores consecutivos. Las ventanas se superponen. En la ruta 6, usar 11 bits para distancia produjo 142 ventanas con diferencias mayores a 100 m/s. Con 12 bits no quedó ninguna. Las escalas provisionales son 0,25 m/s por unidad y 0,063 m por unidad. Para estimarlas se supuso que el grupo predominante de objetos que se acercan a velocidad similar en tramos de velocidad estable está fijo en el entorno. La escala de distancia depende de esa estimación de velocidad.

| Ruta | Ventanas | Correlación | Error absoluto mediano | Escala de velocidad estimada con GPS |
|---|---:|---:|---:|---:|
| 4 | 25.104 | 0,9842 | 0,240 m/s | 0,24981 |
| 6 | 125.407 | 0,9861 | 0,213 m/s | 0,25000 |
| 8 | 34.282 | 0,9829 | 0,227 m/s | 0,24831 |

La consistencia interna respalda la interpretación de objetos. Faltan una referencia externa de distancia y la validación lateral. En las rutas 6 y 8 ninguna predicción válida del primer vehículo de `modelV2.leadsV3` superó 0,9 de probabilidad. No se usó como referencia de distancia. La identificación de objetos no establece quién manda a la dirección. La configuración de radar de openpilot sigue sin cambios.

### Candidato a pedal del conductor

En bus 0, los 11 bits superiores de los primeros dos bytes de 0x1F0 coinciden a una unidad o menos con el campo ACCEL_PEDAL de 0xFC en 159.465 de 160.931 muestras con estado 0 o 1. En estado 2, 0x1F0 fue positivo en 455 de 15.586 muestras, frente a 15.271 de 0xFC. Con freno registrado, 0x1F0 quedó en cero en las 48.276 muestras alineadas. Se comparó con la siguiente trama dentro de 50 ms. Es compatible con una señal de demanda del conductor, pero también podría estar filtrada por otra ECU. Hace falta una referencia independiente de posición del pedal para distinguirlo. No se modificaron `gasPressed` ni las reglas de Panda.

Para repetir, después de la extracción anterior y con el mismo directorio temporal, ejecutar

```sh
opendbc/.venv/bin/python openpilot/tools/car_porting/compass/fusion.py "$cache"
PYTHONPATH=openpilot opendbc/.venv/bin/python -m unittest tools.car_porting.compass.test_fusion
```
