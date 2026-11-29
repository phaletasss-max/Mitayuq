# Mitayuq

**Un explorador de quipus arqueológicos a partir del modelo de Huánuco de 1549.** Compara la posición relativa de las cuerdas, sus proporciones de valor y los cambios de color. Puedes revisar qué evidencia sostiene cada puesto del ranking.

[**Abrir la demo interactiva**](https://phaletasss-max.github.io/Mitayuq/site/) · [Ver el video de 55 s](https://phaletasss-max.github.io/Mitayuq/video.html) · [Ver la presentación](https://phaletasss-max.github.io/Mitayuq/pitch.html)

![Explorador de Mitayuq con QU0175 seleccionado. Se muestran el modelo y las cuerdas del candidato en filas paralelas. El grupo G2 aparece destacado.](images/explorador-quipu.png)

## Qué puedes comprobar en la demo

1. **Compara una ficha con Huánuco.** Elige QU0175, el primero del ranking. El explorador pone ambos quipus en paralelo, resalta las cuerdas con valores semejantes y señala los datos faltantes.
2. **Compara el quinto con el sexto.** QU0192 supera a QU0229 por **0,00181** en el escenario base. La posición empata y la ventaja cromática de QU0192 compensa su menor semejanza numérica. Con otros pesos, QU0229 toma el quinto puesto.
3. **Pon el puntaje en contexto.** Para QU0192, **36 de 999** permutaciones igualaron o superaron el puntaje observado. Su valor ajustado fue **q = 0,611**.

![Histograma de las 999 permutaciones para QU0192. La línea vertical marca el puntaje del orden registrado.](images/control-permutaciones.png)

## Qué encontró el análisis

Mitayuq responde al **nivel 2 de la Hackatón Global del Quipu 2026**. Se puntuaron **578 fichas de 574 quipus** de Open Quipu Medium y se identificaron cinco candidatos para revisión arqueológica. Ninguna ficha alcanzó **q ≤ 0,05** tras el ajuste de Benjamini–Hochberg. La pertenencia al tipo Huánuco sigue sin demostrarse.

## Archivos de la demo

`site/` contiene un único HTML autocontenido con el modelo QU1001 y seis fichas del ranking. El corpus completo, sus archivos originales y las salidas de trabajo quedan fuera del repositorio.

Para comprobar la exportación, genera primero el reporte local con los pasos siguientes y ejecuta `python verificar_site.py`. Para regenerarla desde un reporte validado, usa `python verificar_site.py --build`. GitHub Pages sirve `site/` como subruta al configurar la fuente en `main` y `/(root)`.

## Reproducir

Usa Python 3.10 o posterior y ejecuta los comandos desde la raíz del proyecto.

1. **Modelo QU1001.** Usa el archivo oficial `quipus.sqlite` entregado en el paquete de materiales de la hackatón. Si no tienes acceso al paquete, solicítalo a la organización por el canal oficial. Coloca el archivo en la raíz del proyecto o indica su ubicación con `--model RUTA`. La copia usada en la corrida tiene SHA-256 `82cb5dd139af633f6d0dabca54ab7802842e1b4c6acc7e6c2ac841d2dbe75e89`.
2. **Corpus Medium.** Descarga [el SQLite de la edición Medium en el commit fijado](https://raw.githubusercontent.com/open-quipu/quipus/00f56d77fd021ead55177dd046c34340638c2609/medium/quipus.sqlite) y guárdalo como `data/medium.sqlite`. Su SHA-256 es `68e521b04b7e2b97e17e0615b3e3f497d7a3ba9e4dbf9a83e755535ba4128404`. El modelo y el corpus se usan como archivos locales excluidos de Git.

```powershell
python quipu.py --corpus data/medium.sqlite --permutations 999 --seed 1549
Start-Process output/index.html
```

Para crear una base local con el modelo y Medium o Large, agrega `--combined output/combinada.sqlite` con una ruta nueva.

El programa admite SQLite o CSV de cuerdas. Small identifica fichas por `okr_id` y carece de columnas de estado. Sus celdas llenas se usan como observadas. Sin corpus se muestra el modelo. El notebook usa IPython incluido en Jupyter y lee el JSON de la corrida.

El corpus, los materiales oficiales locales y `output/` están excluidos de Git. El HTML y el JSON de trabajo contienen las cuerdas de QU1001 y de los seis primeros candidatos. La versión para GitHub Pages se genera por separado en `site/`. El cálculo y el hash siguen abarcando todo el ranking.

Ambos comandos aceptan `--weights 0.45 0.35 0.20` en orden posición, valor y color, `--match-threshold 0.8` y `--group-threshold 0.5`. Estos son sus valores por defecto. Los umbrales controlan qué se resalta y qué grupos se muestran como destacados. El orden del ranking depende de los pesos.

## Regla y supuestos

- **Posición (45 %).** Se emparejan cuerdas principales por posición relativa con muestreo uniforme sin repetir cuerdas, incluidos los extremos. La cobertura es el número de pares dividido por la longitud mayor. Cuerdas de orden repetido o ausente aparecen como indeterminadas y cuentan para la longitud.
- **Valor (35 %).** Se divide cada valor observado por la media de magnitudes de su secuencia. La semejanza es uno menos la diferencia absoluta dividida por la suma de magnitudes. Dos ceros observados coinciden. Se divide la suma de semejanzas por todos los pares posibles y se multiplica por cobertura. Los faltantes reducen la cobertura. Se resaltan semejanzas numéricas de 0,8 o más. Un grupo se destaca cuando alcanza el umbral en al menos la mitad de sus cuerdas de referencia.
- **Color (20 %).** Se muestrean transiciones a intervalos equidistantes de posición relativa. Se comparan repeticiones y cambios entre vecinos dentro de cada secuencia. Las transiciones con color faltante o parcial reducen cobertura. La paleta distingue códigos dentro de cada ficha.
- Se requieren dos posiciones utilizables y alguna evidencia comparable. Se retiene la mejor ficha por quipu y se resuelven empates por identificador. El quinto y sexto se comparan por diferencias ponderadas.
- Se permutan juntos valor y color, incluidos los faltantes, dentro de las posiciones utilizables. Se calcula p empírico con corrección de una unidad y q de Benjamini–Hochberg sobre todas las fichas puntuadas. La prueba evalúa el aporte del orden bajo esta regla. Se comprobó la sensibilidad a los pesos. Queda pendiente variar el umbral de resaltado.

## Corrida inicial

Medium contiene 600 entradas de inventario. Se puntuaron 578 fichas de 574 quipus, se excluyeron 9 fichas con cuerdas principales por falta de evidencia comparable y el resto del inventario carecía de fichas utilizables en este nivel. Se realizaron 999 permutaciones por ficha con semilla 1549.

Los primeros cinco fueron QU0175, QU0329, QU0537, QU0550 y QU0192. La ventaja de QU0192 sobre QU0229 fue 0,00181. El patrón de color aportó +0,02311 y el valor −0,02130. La posición empató.

El efecto frente a las permutaciones es el puntaje observado menos la media de los 999 puntajes permutados de la misma ficha.

| Puesto | Quipu | Puntaje | Efecto frente a permutaciones |
|---:|---|---:|---:|
| 1 | QU0175 | 0,73461 | +0,02154 |
| 2 | QU0329 | 0,73065 | +0,01698 |
| 3 | QU0537 | 0,72698 | +0,00299 |
| 4 | QU0550 | 0,72288 | +0,04108 |
| 5 | QU0192 | 0,71448 | +0,04830 |

El sexto, QU0229, obtuvo 0,71267. La brecha entre el primero y el sexto fue **0,02194**, calculada antes de redondear los puntajes.

## Sensibilidad y pitch

Ejecuta `python sensibilidad.py data/medium.sqlite` para reproducir el top cinco con los pesos posición/valor/color 45/35/20, 55/30/15, 40/45/15, 40/30/30 y 50/40/10. QU0175, QU0329 y QU0550 aparecen en los cinco escenarios. El top cinco de las alternativas comparte entre tres y cuatro candidatos con el escenario base. QU0192 cede el quinto puesto a QU0229 con 55/30/15.

Abre `pitch.html` para las seis diapositivas y usa las flechas para avanzar. En la demo local, alterna entre QU0192 y QU0229 para explicar el efecto del color y muestra el histograma de QU0192. La presentación se puede imprimir en PDF desde el navegador.

## Referencia

SQLite conserva 26 principales, dos subsidiarias y siete grupos. Los bloques suman 2000, 1880 y 148. El espaciado es ilustrativo y solo se usa para contextualizar los grupos. La cuerda 23 conserva 40 frente a 80 en Murra y la tabla de Rojas. La versión abreviada omite las tres del tambo y ambas subsidiarias. La reconstrucción reubica la minería y convierte las partidas 10 y 20 en subsidiarias, con vínculos invertidos entre la tabla de Rojas y SQLite. Para la sal, Murra registra 60 o 45 y SQLite conserva 40. Las filas del subtotal 700 de Rojas suman 580. Murra agrupa 22–25 y SQLite separa la 25.

La [tabla Ascher de Large](https://github.com/open-quipu/quipus/blob/00f56d77fd021ead55177dd046c34340638c2609/large/csv/okr_ascher_color_dc.csv) registra los cinco códigos contrastados con OKR: AB marrón claro, BL azul pálido, GG verde grisáceo, KB marrón oscuro y W blanco. La figura y SQLite difieren en varios tramos blancos y ocres. El cálculo conserva el patrón de SQLite.

## Fuentes

- Rojas, A. (2026). *Quipu Huánuco* [presentación]. Inkalab/KHIPU, Hackatón Global del Quipu 2026.
- Murra, J. V. (1983). *La mit’a al Tawantinsuyu: prestaciones de los grupos étnicos*. Revista Chungará, 10, pp. 77–94.
- Open Quipu. *Open Quipu Research Database*, edición Medium, commit `00f56d77fd021ead55177dd046c34340638c2609`, basado en Open Khipu Repository (OKR) 2.1.0. [Versión consultada](https://github.com/open-quipu/quipus/tree/00f56d77fd021ead55177dd046c34340638c2609).

## Uso de IA

- **ChatGPT/Codex** se usó para el código, el cálculo, la demo y las diapositivas.
- **Claude de Anthropic** se usó para los documentos de contexto, la lectura de las bases, la redacción de prompts y la auditoría.
