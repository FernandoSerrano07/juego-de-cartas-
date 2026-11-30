# ⚔️ Leyendas SV — Juego de Cartas Salvadoreño

Juego de batallas en tiempo real basado en la mitología y cultura popular de El Salvador.

## 🃏 Personajes (Prototipo v1)
| Personaje | Costo 🍹 | Rol |
|-----------|----------|-----|
| 🧢 El Cipitío | 2 | Atacante rápido y evasivo |
| 👻 La Siguanaba | 4 | Ataque a distancia, confusión |
| 🐕 El Cadejo Negro | 5 | Tanque con daño brutal |
| 🌾 Don Lencho | 3 | Golpe de machete, equilibrado |

## 🍹 Sistema de Fresco de Horchata
- Recurso principal del juego (como el elixir en Clash Royale)
- Se regenera automáticamente: **+1 cada segundo**
- Máximo: **10 frescos**
- Cada carta tiene un costo diferente

## 🎮 Cómo jugar
1. Seleccioná una carta del panel inferior
2. Hacé clic en tu zona (lado izquierdo del campo)
3. Tu unidad avanzará sola hacia la torre enemiga
4. ¡Destruí la torre del rival antes de que destruya la tuya!

## 🖥️ Opción A — Jugar directo en el navegador (Web)
> Próximamente en itch.io con pygbag

## 💻 Opción B — Jugar en tu computadora (Local)

### Requisitos
- Python 3.8 o superior
- pip

### Instalación
```bash
# Clonar el repositorio
git clone https://github.com/FernandoSerrano07/juego-de-cartas-.git
cd juego-de-cartas-

# Instalar dependencias
pip install -r requirements.txt

# Ejecutar el juego
python main.py
```

### Controles
- **Click** en carta → seleccionar
- **Click** en campo izquierdo → colocar unidad
- **R** → Reiniciar partida
- **ESC** → Salir

## 🗺️ Roadmap
- [ ] Arte de personajes (bocetos ya generados con IA)
- [ ] Mapas: Parque Central de Santa Ana, Lago Coatepeque
- [ ] Más personajes: La Llorona, La Carreta Chillona, Niña Mari...
- [ ] Multijugador en línea
- [ ] Versión web con pygbag
- [ ] Sonidos y música típica salvadoreña
