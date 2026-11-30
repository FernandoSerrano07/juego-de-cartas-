# Juego de cartas — prototipo

Batallas en tiempo real con personajes de la mitología y la cultura popular de
El Salvador. Para jugar cartas se usa **Fresco de Horchata**.

![Batalla](docs/capturas/3_batalla.png)

## Personajes del prototipo

| Personaje | Costo | Vida | Daño | Rol |
|-----------|:----:|:----:|:----:|-----|
| El Cipitío | 2 | 300 | 55 | Rápido y travieso |
| La Siguanaba | 4 | 480 | 85 | Lanza fuego verde a distancia que frena al enemigo |
| El Cadejo Negro | 5 | 1100 | 120 | Tanque brutal |
| Don Lencho | 3 | 520 | 105 | Machetazo pesado |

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
tools/preparar_sprites.py  convierte un boceto nuevo en sprite
tools/capturas.py        corre una partida simulada y guarda capturas en docs/capturas/
```

### Agregar un personaje nuevo

1. Guardá el boceto con fondo blanco en `assets/images/<nombre>.jpg`.
2. Corré `python tools/preparar_sprites.py` (crea `assets/sprites/<nombre>.png`).
3. Agregá sus datos en `PERSONAJES` y su nombre en `ORDEN` dentro de `main.py`.

## Pendiente

- Ponerle nombre al juego.
- Regenerar el boceto del Cadejo Negro sin el texto que dejó la IA en el brazo.
- Más personajes: Niña Mari, la Pupusa Loca, Carmelo, el Bolo del Parque,
  Juan el Albañil, la Llorona, la Carreta Chillona…
- Mapas de lugares reales (Parque Central de Santa Ana, centro de San Salvador).
- Sonidos y música.
- Multijugador en línea.
