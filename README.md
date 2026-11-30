# Juego de cartas — prototipo

Batallas en tiempo real con personajes de la mitología y la cultura popular de
El Salvador. Para jugar cartas se usa **Fresco de Horchata**.

![Batalla](docs/capturas/3_batalla.png)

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

## Escenarios

Al empezar elegís dónde pelear:

| Escenario | Lugar |
|-----------|-------|
| Parque Libertad | Santa Ana — calle central con la catedral y la alcaldía |
| Plaza Gerardo Barrios | Centro Histórico de San Salvador — entre los palacios |
| El potrero | Campo dibujado por código |

![San Salvador](docs/capturas/5_san_salvador.png)

Para agregar uno nuevo: guardá la imagen en `assets/images/escenario_<nombre>.jpg`,
agregá `"<nombre>": <altura donde empieza la franja>` en `tools/preparar_escenarios.py`,
corré ese script y sumalo a `ESCENARIOS` en `main.py`. Lo ideal es pedir la imagen en
formato horizontal 16:9 y con la franja del medio libre (ahí es donde pelean).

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

La primera vez tarda unos segundos en cargar. Cuando aparezca el botón, tocalo
para empezar.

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
- Casitas de defensa para que las partidas no se decidan en el primer choque.
- Mazo de 6 cartas (4 en la mano).
- Multijugador en línea.
