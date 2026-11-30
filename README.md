# Juego de cartas — prototipo

Juego vertical, pensado para jugarse con el teléfono parado. Batallas en tiempo real con personajes de la mitología y la cultura popular de
El Salvador. Para jugar cartas se usa **Fresco de Horchata**.

![Menú](docs/capturas/1_menu.png)

## Personajes del prototipo

| Personaje | Costo | Vida | Daño | Rol |
|-----------|:----:|:----:|:----:|-----|
| El Cipitío | 2 | 300 | 55 | Tira puñados de ceniza que **ciegan** (el cegado falla la mitad de sus golpes) |
| La Siguanaba | 4 | 480 | 85 | Lanza fuego verde a distancia que **frena** al enemigo |
| El Cadejo Negro | 5 | 1100 | 120 | Tanque: da dos zarpazos seguidos |
| Don Lencho | 3 | 520 | 66 | Machetazos rápidos, como talando un árbol |

Cada personaje tiene su forma de moverse: el Cipitío va dando saltitos, la
Siguanaba flota, el Cadejo galopa agachado y Don Lencho camina meciéndose.

Video de una pelea (con sonido): [docs/pelea.mp4](docs/pelea.mp4)

## Progreso (lo que te hace volver)

| Qué | Cómo funciona |
|-----|---------------|
| **Copas** | +30 al ganar, −15 al perder. Con copas se abren escenarios y personajes. |
| **Escenarios** | El potrero (0 copas) → Parque Libertad (60) → Plaza Gerardo Barrios (200). Tu casa está abajo y la del rival arriba. |
| **Personajes** | Empezás con el Cipitío, la Siguanaba y Don Lencho. El Cadejo Negro se abre con 120 copas. |
| **Cántaros** | Cada victoria da un cántaro de barro; cada 4 victorias, uno pintado. Traen monedas y cartas. Se guardan hasta 4. |
| **Niveles** | Con cartas repetidas + monedas subís de nivel a un personaje (+10% vida y daño por nivel, hasta nivel 5). |
| **Misiones del día** | 3 misiones nuevas cada día; completar las 3 da un cántaro pintado. |
| **Eventos** | Fin de año (28 nov–6 ene): monedas dobles y cuetes. Noche de ánimas (25 oct–5 nov): Cadejo y Siguanaba más fuertes y campo de noche. Agostinas (1–7 ago) y mes de la independencia (10–16 sep). |
| **Récords** | Récord de copas, mejor racha de victorias y total de victorias. |
| **Rival** | La CPU pelea al nivel promedio de tus personajes (+1 cada 400 copas) y solo usa los personajes que vos ya tenés. |

El progreso se guarda solo: en el navegador de cada teléfono, o en la compu en
`~/.juego_de_cartas_progreso.json`. Está todo en `progreso.py`.

Al pelear: la pantalla tiembla con los golpes fuertes, el golpe final va en cámara
lenta y los personajes hablan ("¡Ahí te va!", "¿Dónde está mi hijo?", "¡Jijiji!"…).

## Escenarios

Elegís dónde pelear en el menú (los que todavía no abriste muestran cuántas copas faltan):

| Escenario | Lugar |
|-----------|-------|
| Parque Libertad | Santa Ana — calle central con la catedral y la alcaldía |
| Plaza Gerardo Barrios | Centro Histórico de San Salvador — entre los palacios |
| El potrero | Campo dibujado por código |

![Batalla](docs/capturas/7_batalla.png)

Para agregar uno nuevo: guardá la imagen en `assets/images/escenario_<nombre>.jpg`,
agregá su recorte en `RECORTES` de `tools/preparar_escenarios.py`, corré ese script y
sumalo a `ESCENARIOS` en `main.py`. Lo ideal es pedir la imagen en formato **vertical 9:16**
con un camino o plaza libre que suba por el centro (ahí es donde pelean).

## Reglas

- Empezás con **5 frescos de horchata**. Se llena **+1 cada 2 segundos**, hasta 10.
- Cada carta cuesta horchata. Si no te alcanza, la carta dice cuántos segundos faltan.
- Solo podés soltar personajes en **tu lado del campo** (el verde).
- Los personajes caminan solos hacia la casa rival y pelean con lo que encuentren.
- Las casas se defienden tirando piedras a los enemigos que se acercan.
- Gana el que **bote la casa del rival**. Si se acaban los 3 minutos, gana el que
  tenga más vida en su casa.

## Controles

| Acción | Mouse / dedo | Teclado |
|--------|--------------|---------|
| Elegir carta | Tocar la carta | 1, 2, 3, 4 |
| Soltar personaje | Tocar tu lado del campo | — |
| Cancelar | Tocar la carta otra vez | ESC |
| Reiniciar | — | R |
| Sonido sí / no | Botón de la bocina (arriba a la derecha) | M |

## Opción A — Jugar en el navegador

La versión web se publica en Render como sitio estático. Cada vez que se sube un
cambio a `main`, Render la vuelve a compilar sola.

Configuración del sitio en Render:

- **Build command:** `pip install pygbag==0.9.3 && python -m pygbag --build .`
- **Publish directory:** `build/web`

Mientras carga se ve la portada del juego. Cuando diga "¡Listo! Tocá la pantalla
para empezar", tocala: los navegadores piden ese toque antes de dejar sonar música.

La página de carga es `default.tmpl` (pygbag la usa en vez de la suya) y la portada
se genera con `python tools/crear_portada.py`.

Para probar la versión web en tu propia computadora:

```bash
pip install pygbag==0.9.3
python -m pygbag .
# abrí http://localhost:8000 en el navegador
```

## Opción B — Jugar en tu computadora

Necesitás Python 3.8 o más nuevo.

```bash
git clone https://github.com/FernandoSerrano07/juego-de-cartas-.git
cd juego-de-cartas-
pip install -r requirements.txt
python main.py
```

## Estructura

```
main.py                  el juego completo
assets/images/           bocetos originales (Leonardo AI)
assets/sprites/          personajes recortados con fondo transparente (los usa el juego)
assets/sounds/           efectos y música (.ogg)
assets/escenarios/       fondos de los escenarios ya recortados
tools/preparar_sprites.py  convierte un boceto nuevo en sprite
tools/preparar_escenarios.py  recorta las imágenes de escenarios al tamaño del campo
tools/crear_portada.py   arma la portada de carga y la mete en default.tmpl
progreso.py              copas, monedas, niveles, cántaros, misiones, eventos y guardado
default.tmpl             página web de carga (en español, con la portada)
tools/generar_sonidos.py   genera todos los sonidos y la música por síntesis
tools/capturas.py        corre una partida simulada y guarda capturas en docs/capturas/
tools/video.py           graba docs/pelea.mp4 con imagen y sonido del juego real
pygbag.ini               qué carpetas NO se meten en la versión web (para que cargue rápido)
```

### Agregar un personaje nuevo

1. Guardá el boceto con fondo blanco en `assets/images/<nombre>.jpg`.
2. Corré `python tools/preparar_sprites.py` (crea `assets/sprites/<nombre>.png`).
3. Agregá sus datos en `PERSONAJES` y su nombre en `ORDEN` dentro de `main.py`,
   incluyendo cómo camina (`andar`), cómo ataca (`ataque`) y sus poses de
   ataque (`cuadros`).

### Sonidos

Todos los sonidos y la música (un lazo tipo cumbia con marimba) se generan por
código con `tools/generar_sonidos.py`, sin grabaciones de terceros, así que no
hay problemas de derechos de autor.

## Pendiente

- Ponerle nombre al juego.
- Regenerar el boceto del Cadejo Negro sin el texto que dejó la IA en el brazo.
- Más personajes: Niña Mari, la Pupusa Loca, Carmelo, el Bolo del Parque,
  Juan el Albañil, la Llorona, la Carreta Chillona…
- Más escenarios (Lago de Coatepeque, El Tunco, Mercado Central…).
- Poses extra por personaje para que muevan los brazos.
- Voces grabadas.
- Multijugador contra amigos y ranking en línea (necesita un servidor).
- Casitas de defensa para que las partidas no se decidan en el primer choque.
- Mazo de 6 cartas (4 en la mano).
- Multijugador en línea.
