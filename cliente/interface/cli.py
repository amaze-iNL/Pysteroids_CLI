import time
import os
import uuid
import msvcrt
from cliente.broadcast_receiver import BroadcastReceiver
from middleware.socket_helpers import send_object

class InterfaceTexto:
    """Interface that shows information of the client and handles keyboard input"""

    def __init__(self, connection):
        self.connection = connection
        self.p_id = str(uuid.uuid4())[:8]
        self.receiver = BroadcastReceiver(connection)
        self.receiver.start()
        self.running = True
        self.display_filters = {"ships": True, "asteroids": True}
        self.show_filters_help = True
        
        # Enviar mensagem de ligação inicial
        print(f"[CLI] A registar jogador {self.p_id}...")
        send_object(self.connection, {
            "type": "connect",
            "player_id": self.p_id
        })

    def _get_input(self):
        """Captures keys from msvcrt and maps them to game commands."""
        keys = []
        while msvcrt.kbhit():
            ch = msvcrt.getch()
            if ch == b'\xe0':  # Special keys (arrows)
                ch = msvcrt.getch()
                if ch == b'H': keys.append("up")
                elif ch == b'P': keys.append("down")
                elif ch == b'K': keys.append("left")
                elif ch == b'M': keys.append("right")
            elif ch == b' ':
                keys.append("fire")
            elif ch.lower() == b'q':
                self.running = False
            # Filter toggles
            elif ch.lower() == b's':
                self.display_filters["ships"] = not self.display_filters["ships"]
            elif ch.lower() == b'a':
                self.display_filters["asteroids"] = not self.display_filters["asteroids"]
            elif ch.lower() == b'f':
                self.show_filters_help = not self.show_filters_help

        return list(set(keys)) # Remove duplicates

    def show_info(self):
        while self.running:
            # Capturar e enviar inputs
            keys = self._get_input()
            if keys:
                send_object(self.connection, {
                    "type": "input",
                    "player_id": self.p_id,
                    "keys": keys
                })

            # Gets the updated state of the receiver
            state = self.receiver.obter_estado()
            ships = state.get("ships", {})
            asteroids = state.get("asteroids", [])
            winner = state.get("winner")

            # Clear the console using ANSI escape codes for a flicker-free update
            print("\033[2J\033[H", end="")

            # Display the game state
            print("=== PYSTEROIDS - Text Interface ===")
            print(f"My Player ID: {self.p_id}")

            if self.display_filters["ships"]:
                print(f"Active players: {len(ships)}")
            if self.display_filters["asteroids"]:
                print(f"Asteroids in orbit: {len(asteroids)}")

            print("-" * 20)

            for p_id, ship in ships.items():
                is_me = p_id == self.p_id
                # Always show own ship info, otherwise respect filter
                if is_me or self.display_filters["ships"]:
                    status = "Alive" if ship["alive"] else "Respawning"
                    me_text = " (YOU)" if is_me else ""
                    print(f"Player {p_id}{me_text}: Score={ship['score']} | Status={status}")

            if winner:
                print(f"\nWinner: Player {winner}")

            if self.show_filters_help:
                print("\n" + "=" * 20)
                print("FILTERS (Press to toggle)")
                print(f"[S] Ships: {'ON' if self.display_filters['ships'] else 'OFF'}")
                print(f"[A] Asteroids: {'ON' if self.display_filters['asteroids'] else 'OFF'}")
                print("[F] Hide this help")
                print("Controls: Arrows to move, Space to fire, 'Q' to quit")
            
            time.sleep(0.1)  # Higher refresh rate for responsiveness

    def stop(self):
            self.running = False
            self.receiver.running = False
