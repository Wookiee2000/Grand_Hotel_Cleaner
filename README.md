# Grand Hotel Cleaner

A standalone single-player retro arcade game built in Python and Pygame, inspired by 80s/90s *Gauntlet*. You play as a hotel cleaner battling messy guests and wandering ghosts across endless procedurally generated floors.

## Features
- **Endless Procedural Floors:** Every floor is randomly generated using corridor, suite-grid, or atrium layouts with BFS reachability verification so keys and doors are always solvable.
- **Classic *Gauntlet* Mechanics:** Constant energy drain (grab coffee cups to stay going), ghost laundry chutes and messy-guest minibar spawners, locked suite doors, and Mega-Flush screen-clearing bombs.
- **Synthesized Retro SFX:** Procedural chiptune sound effects generated in memory—no external `.wav` files required.
- **MIDI Soundtrack Support:** Optional streaming `.mid` soundtrack via `pygame.mixer.music` with PyInstaller-compatible resource loading.
- **Self-Contained Graphics:** Vintage hotel carpet, walls, sprites, and particles drawn procedurally with Pygame.

## Controls
| Action | Key |
| :--- | :--- |
| Move | `WASD` or Arrow Keys |
| Soap Blaster (shoot / clean) | `Space` |
| Mega-Flush (area clear) | `E` or `Left Shift` |
| Mute / Unmute Audio | `M` |
| Re-roll Current Floor / Restart | `R` |
| Quit | `Esc` |

## Installation & Running

1. **Install Python 3.9+** and Pygame:
   ```bash
   pip install -r requirements.txt
