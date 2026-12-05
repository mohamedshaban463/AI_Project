"""
Enhanced Graphical User Interface for Cubic Game
Condensed version - same behavior, texts and look as the original.
"""

import tkinter as tk
from tkinter import messagebox
from typing import Optional, Tuple
import threading
from cubic_game import CubicGame, Player
from ai_player import AIPlayer


class CubicGUIEnhanced:
    """Enhanced GUI for Cubic game with better visuals"""

    def __init__(self):
        """Initialize the enhanced GUI"""
        self.root = tk.Tk()
        self.root.title("Cubic - 3D Tic-Tac-Toe")

        # Window = 90% of screen (max 1400x900), centered
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        w, h = min(1400, int(sw * 0.9)), min(900, int(sh * 0.9))
        self.root.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")
        self.root.configure(bg="#1a1a2e")

        # Game state
        self.game = None
        self.ai = None
        self.current_player = Player.HUMAN
        self.ai_difficulty = 'medium'
        self.buttons = {}
        self.game_active = False
        self.ai_thinking = False

        # Modern color scheme
        self.colors = {
            'bg': '#1a1a2e',
            'secondary_bg': '#16213e',
            'accent': '#0f3460',
            'layer_bg': '#0f3460',
            'empty': '#e94560',
            'empty_hover': '#ff6b81',
            'human': '#00d9ff',
            'ai': '#ff006e',
            'text': '#ffffff',
            'text_secondary': '#a8b2d1',
            'success': '#06ffa5',
            'warning': '#ffd60a',
        }

        self.create_ui()
        self.root.after(300, self.show_welcome)

    def _lbl(self, parent, text, size, bold=False, bg='bg', fg='text', **kw):
        """Label with the project's font and colors"""
        return tk.Label(parent, text=text,
                        font=("Arial", size, "bold" if bold else "normal"),
                        bg=self.colors[bg], fg=self.colors[fg], **kw)

    # ---------------------------------------------------------------- UI
    def create_ui(self):
        """Create the enhanced user interface"""
        c = self.colors
        main = tk.Frame(self.root, bg=c['bg'])
        main.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)

        self.create_header(main)

        content = tk.Frame(main, bg=c['bg'])
        content.pack(fill=tk.BOTH, expand=True, pady=8)

        self.create_sidebar(content)

        board_container = tk.Frame(content, bg=c['bg'])
        board_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=15)
        self.create_status_area(board_container)
        self.create_board(board_container)

    def create_header(self, parent):
        """Create header section"""
        header = tk.Frame(parent, bg=self.colors['bg'])
        header.pack(fill=tk.X, pady=(5, 15))
        self._lbl(header, "C U B I C", 38, True).pack()
        self._lbl(header, "3D Tic-Tac-Toe • 4×4×4 Grid", 11,
                    fg='text_secondary').pack(pady=(2, 0))

    def create_sidebar(self, parent):
        """Create sidebar with controls"""
        c = self.colors
        sidebar = tk.Frame(parent, bg=c['secondary_bg'], width=280)
        sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 15))
        sidebar.pack_propagate(False)  # Fixed width

        self._lbl(sidebar, "Game Controls", 15, True,
                    'secondary_bg').pack(pady=15, padx=15)

        def make_btn(text, bg, fg, active, cmd, state=tk.NORMAL):
            return tk.Button(sidebar, text=text, bg=bg, fg=fg,
                            activebackground=active, command=cmd, state=state,
                            font=("Arial", 10, "bold"), width=20, height=2,
                            relief=tk.FLAT, cursor='hand2', borderwidth=0)

        self.new_game_btn = make_btn("🎮 New Game", c['success'], '#000000',
                                    '#05e69c', self.show_new_game_dialog)
        self.hint_btn = make_btn("💡 Get Hint", c['warning'], '#000000',
                                '#ffc700', self.show_hint, tk.DISABLED)
        self.undo_btn = make_btn("↶ Undo Move", c['accent'], c['text'],
                                '#0d2c4f', self.undo_move, tk.DISABLED)
        for b in (self.new_game_btn, self.hint_btn, self.undo_btn):
            b.pack(pady=6, padx=15)

        # Separator
        tk.Frame(sidebar, bg=c['accent'], height=2).pack(fill=tk.X, pady=15, padx=15)

        # Stats area
        self._lbl(sidebar, "Statistics", 13, True,
                'secondary_bg').pack(pady=(8, 10), padx=15)
        self.stats_text = tk.Text(sidebar, width=28, height=10,
                                font=("Courier", 8), bg=c['accent'],
                                fg=c['text'], relief=tk.FLAT, borderwidth=0,
                                padx=8, pady=8, state=tk.DISABLED,
                                wrap=tk.WORD)
        self.stats_text.pack(pady=5, padx=15, fill=tk.BOTH, expand=True)

        # Spacer
        tk.Frame(sidebar, bg=c['secondary_bg']).pack(expand=True)

        # Quit button at bottom
        make_btn("❌ Quit Game", '#8b0000', c['text'], '#660000',
                self.quit_game).pack(pady=15, padx=15, side=tk.BOTTOM)

    def create_status_area(self, parent):
        """Create status display area"""
        frame = tk.Frame(parent, bg=self.colors['secondary_bg'], relief=tk.FLAT)
        frame.pack(fill=tk.X, pady=(0, 12))

        self.status_label = self._lbl(frame, "Click 'New Game' to start playing",
                                        13, True, 'secondary_bg', pady=10)
        self.status_label.pack()
        self.info_label = self._lbl(frame, "", 9, False, 'secondary_bg',
                                        'text_secondary', pady=4)
        self.info_label.pack()

    def create_board(self, parent):
        """Create the game board (scrollable area holding the 4 layers)"""
        area = tk.Frame(parent, bg=self.colors['bg'])
        area.pack(fill=tk.BOTH, expand=True)

        self.board_canvas = tk.Canvas(area, bg=self.colors['bg'],
                                        highlightthickness=0)
        scrollbar = tk.Scrollbar(area, orient=tk.VERTICAL,
                                    command=self.board_canvas.yview)
        self.board_canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.board_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        board_frame = tk.Frame(self.board_canvas, bg=self.colors['bg'])
        self.board_window = self.board_canvas.create_window(
            (0, 0), window=board_frame, anchor=tk.NW)
        board_frame.bind("<Configure>", lambda _e: self.board_canvas.configure(
            scrollregion=self.board_canvas.bbox("all")))
        self.board_canvas.bind("<Configure>", lambda e: self.board_canvas.itemconfigure(
            self.board_window, width=e.width))
        self.root.bind_all("<MouseWheel>", self.scroll_board, add="+")

        board_frame.grid_columnconfigure(0, weight=1)
        board_frame.grid_columnconfigure(1, weight=1)

        # Create 4 layers in 2x2 grid
        for z in range(4):
            self.create_layer(board_frame, z, z // 2, z % 2)

    def scroll_board(self, event):
        """Scroll the board when the mouse wheel is over its viewport."""
        cv = self.board_canvas
        if (cv.winfo_rooty() <= event.y_root <= cv.winfo_rooty() + cv.winfo_height()
                and cv.winfo_rootx() <= event.x_root <= cv.winfo_rootx() + cv.winfo_width()):
            cv.yview_scroll(-int(event.delta / 120), "units")

    def create_layer(self, parent, z: int, grid_row: int, grid_col: int):
        """Create a single layer"""
        c = self.colors
        layer = tk.Frame(parent, bg=c['layer_bg'], relief=tk.FLAT, borderwidth=0)
        layer.grid(row=grid_row, column=grid_col, padx=12, pady=12)

        self._lbl(layer, f"LAYER {z + 1}", 11, True, 'layer_bg').pack(pady=(8, 6))

        grid = tk.Frame(layer, bg=c['layer_bg'])
        grid.pack(padx=8, pady=(0, 8))

        for x in range(4):
            for y in range(4):
                btn = tk.Button(
                    grid, text="", width=6, height=3, font=("Arial", 16, "bold"),
                    bg=c['empty'], fg='#ffffff', activebackground=c['empty_hover'],
                    relief=tk.FLAT, borderwidth=0, cursor="hand2",
                    command=lambda x=x, y=y, z=z: self.on_cell_click(x, y, z))
                btn.grid(row=x, column=y, padx=2, pady=2)

                # Hover effects
                btn.bind("<Enter>", lambda e, b=btn: self.on_hover_enter(b))
                btn.bind("<Leave>", lambda e, b=btn: self.on_hover_leave(b))

                self.buttons[(x, y, z)] = btn

    def on_hover_enter(self, button: tk.Button):
        """Mouse hover enter"""
        if button["text"] == "" and self.game_active and not self.ai_thinking:
            button.configure(bg=self.colors['empty_hover'])

    def on_hover_leave(self, button: tk.Button):
        """Mouse hover leave"""
        if button["text"] == "":
            button.configure(bg=self.colors['empty'])

    # ------------------------------------------------------------ Dialogs
    def show_welcome(self):
        """Show welcome message"""
        messagebox.showinfo(
            "Welcome!",
            "🎮 Welcome to CUBIC!\n\n"
            "The ultimate 3D Tic-Tac-Toe experience!\n\n"
            "🎯 Objective:\n"
            "Get 4 marks in a row in ANY direction:\n"
            "  • Horizontal, vertical, or through layers\n"
            "  • Diagonal within a layer\n"
            "  • Space diagonal through the cube\n\n"
            "✨ 76 different ways to win!\n\n"
            "Click 'New Game' to start your challenge!")

    def show_new_game_dialog(self):
        """Show new game configuration dialog"""
        c = self.colors
        dialog = tk.Toplevel(self.root)
        dialog.title("New Game Setup")
        dialog.geometry("450x380")
        dialog.configure(bg=c['secondary_bg'])
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)

        # Center dialog
        dialog.update_idletasks()
        x = dialog.winfo_screenwidth() // 2 - dialog.winfo_width() // 2
        y = dialog.winfo_screenheight() // 2 - dialog.winfo_height() // 2
        dialog.geometry(f"+{x}+{y}")

        self._lbl(dialog, "⚙️ Game Configuration", 18, True,
                    'secondary_bg').pack(pady=25)

        def radio_group(title, options, var, top_pad):
            self._lbl(dialog, title, 13, True,
                        'secondary_bg').pack(pady=(top_pad, 8))
            for text, value in options:
                tk.Radiobutton(
                    dialog, text=text, variable=var, value=value,
                    font=("Arial", 11), bg=c['secondary_bg'], fg=c['text'],
                    selectcolor=c['accent'], activebackground=c['secondary_bg'],
                    activeforeground=c['text'], borderwidth=0,
                    highlightthickness=0).pack(anchor=tk.W, padx=60, pady=3)

        difficulty_var = tk.StringVar(value="medium")
        radio_group("Select AI Difficulty:", [
            ("🟢 Easy - Perfect for beginners", "easy"),
            ("🟡 Medium - Balanced challenge", "medium"),
            ("🔴 Hard - Expert level AI", "hard")], difficulty_var, 10)

        first_player_var = tk.StringVar(value="human")
        radio_group("Who plays first?", [
            ("👤 Human (You)", "human"),
            ("🤖 AI (Computer)", "ai")], first_player_var, 20)

        # Start button
        def start():
            self.ai_difficulty = difficulty_var.get()
            first = Player.HUMAN if first_player_var.get() == "human" else Player.AI
            dialog.destroy()
            self.start_new_game(first)

        tk.Button(dialog, text="🚀 Start Game", font=("Arial", 13, "bold"),
                    bg=c['success'], fg='#000000', activebackground='#05e69c',
                    padx=40, pady=12, relief=tk.FLAT, cursor="hand2",
                    command=start).pack(pady=25)

    # ---------------------------------------------------------- Game flow
    def start_new_game(self, first_player: Player):
        """Start a new game"""
        self.game = CubicGame()
        self.ai = AIPlayer(self.ai_difficulty)
        self.current_player = first_player
        self.game_active = True
        self.ai_thinking = False

        # Reset board
        for btn in self.buttons.values():
            btn.configure(text="", bg=self.colors['empty'], state=tk.NORMAL)

        # Update controls
        self.hint_btn.configure(state=tk.NORMAL)
        self.undo_btn.configure(state=tk.DISABLED)
        self.update_stats(None)

        # Update status
        diff_map = {'easy': '🟢 Easy', 'medium': '🟡 Medium', 'hard': '🔴 Hard'}
        self.info_label.configure(
            text=f"Difficulty: {diff_map[self.ai_difficulty]} | "
                    f"First: {'You' if first_player == Player.HUMAN else 'AI'}")

        if first_player == Player.HUMAN:
            self.status_label.configure(text="🎮 Your Turn! Click any empty cell.")
        else:
            self.ai_thinking = True
            self.status_label.configure(text="🤖 AI is thinking...")
            self.root.after(800, self.ai_make_move)

    def on_cell_click(self, x: int, y: int, z: int):
        """Handle cell click"""
        if not self.game_active or self.ai_thinking:
            return
        if self.current_player != Player.HUMAN:
            return
        if not self.game.is_valid_move(x, y, z):
            messagebox.showwarning(
                "Invalid Move",
                "❌ This cell is already occupied!\n\nChoose an empty cell.")
            return

        self.make_move(x, y, z, Player.HUMAN)
        if self.check_game_over():
            return

        # AI turn (background thread so the window doesn't freeze)
        self.current_player = Player.AI
        self.ai_thinking = True
        self.status_label.configure(text="🤖 AI is thinking...")
        self.undo_btn.configure(state=tk.DISABLED)
        threading.Thread(target=self.ai_make_move, daemon=True).start()

    def make_move(self, x: int, y: int, z: int, player: Player):
        """Make a move"""
        self.game.make_move(x, y, z, player)
        symbol, color = (("✕", self.colors['human']) if player == Player.HUMAN
                            else ("◯", self.colors['ai']))
        self.buttons[(x, y, z)].configure(text=symbol, bg=color, fg='#ffffff',
                                            state=tk.DISABLED)
        if player == Player.HUMAN:
            self.undo_btn.configure(state=tk.NORMAL)

    def ai_make_move(self):
        """AI makes a move"""
        if not self.game_active:
            return
        move = self.ai.get_move(self.game)
        if move:
            x, y, z = move
            stats = self.ai.get_statistics()
            self.root.after(0, lambda: self.ai_move_callback(x, y, z, stats))

    def ai_move_callback(self, x: int, y: int, z: int, stats: dict):
        """AI move callback"""
        self.make_move(x, y, z, Player.AI)
        self.update_stats(stats)
        self.ai_thinking = False

        if self.check_game_over():
            return

        self.current_player = Player.HUMAN
        self.status_label.configure(text="🎮 Your Turn! Click any empty cell.")
        self.undo_btn.configure(
            state=tk.NORMAL if self._has_human_move() else tk.DISABLED)

    def update_stats(self, stats: Optional[dict]):
        """Update statistics display"""
        self.stats_text.configure(state=tk.NORMAL)
        self.stats_text.delete(1.0, tk.END)

        moves_made = len(self.game.move_history) if self.game else 0
        text = f"Moves Played: {moves_made}\n"
        text += f"Difficulty: {self.ai_difficulty.title()}\n"
        text += "-" * 25 + "\n"

        if stats:
            text += "AI Analysis:\n"
            text += f"  Nodes: {stats['nodes_evaluated']:,}\n"
            text += f"  Time: {stats['time_seconds']}s\n"
            text += f"  Speed: {stats['nodes_per_second']:,}/s\n"
        else:
            text += "\nWaiting for AI\nto make move...\n"

        self.stats_text.insert(1.0, text)
        self.stats_text.configure(state=tk.DISABLED)

    def check_game_over(self) -> bool:
        """Check game over"""
        winner = self.game.check_winner()

        if winner == Player.HUMAN:
            result = ("🎉 YOU WIN! 🎉", "Victory!",
                        "🎉 Congratulations! 🎉\n\n"
                        "You have defeated the AI!\n\n"
                        "Excellent strategic thinking!")
        elif winner:
            result = ("💻 AI WINS! 💻", "Defeat",
                        "💻 AI Wins! 💻\n\n"
                        "The computer outsmarted you this time.\n\n"
                        "Try again with a different strategy!")
        elif self.game.is_board_full():
            result = ("🤝 Draw! 🤝", "Draw",
                        "🤝 It's a Draw! 🤝\n\n"
                        "The board is full.\n\n"
                        "Both players played well!")
        else:
            return False

        self.game_active = False
        self.disable_all()
        self.status_label.configure(text=result[0])
        messagebox.showinfo(result[1], result[2])
        return True

    def disable_all(self):
        """Disable all controls"""
        for btn in self.buttons.values():
            btn.configure(state=tk.DISABLED)
        self.hint_btn.configure(state=tk.DISABLED)
        self.undo_btn.configure(state=tk.DISABLED)

    # ------------------------------------------------- Hint / Undo / Quit
    def show_hint(self):
        """Show hint"""
        if not self.game_active or self.current_player != Player.HUMAN:
            return

        self.status_label.configure(text="💭 Calculating best move...")
        self.hint_btn.configure(state=tk.DISABLED)

        def calc():
            move = self.ai.get_move(self.game)
            self.root.after(0, lambda: self.hint_callback(move))
        threading.Thread(target=calc, daemon=True).start()

    def hint_callback(self, move: Optional[Tuple[int, int, int]]):
        """Hint callback"""
        if move:
            x, y, z = move
            btn = self.buttons[move]
            original_bg = btn['bg']

            def flash(count=0):
                if count < 6:
                    btn.configure(bg=self.colors['warning'] if count % 2 == 0
                                    else original_bg)
                    self.root.after(300, lambda: flash(count + 1))
                else:
                    btn.configure(bg=original_bg)

            flash()

            messagebox.showinfo(
                "💡 Hint",
                f"AI suggests this strong move:\n\n"
                f"📍 Position: ({x}, {y}, {z})\n"
                f"   Layer {z + 1}, Row {x}, Column {y}\n\n"
                f"The cell has been highlighted!")
        else:
            messagebox.showwarning("Hint", "No hint available.")

        self.status_label.configure(text="🎮 Your Turn! Click any empty cell.")
        self.hint_btn.configure(state=tk.NORMAL)

    def _has_human_move(self) -> bool:
        return any(m[3] == Player.HUMAN for m in self.game.move_history)

    def undo_move(self):
        """Undo the human's last move AND the AI's reply to it."""
        if not self.game_active or self.ai_thinking:
            return
        if not self._has_human_move():
            return

        # Remove moves from the end (AI reply first, then your move)
        while self.game.move_history:
            x, y, z, player = self.game.move_history[-1]
            self.game.undo_move(x, y, z)
            self.buttons[(x, y, z)].configure(
                text="", bg=self.colors['empty'], state=tk.NORMAL)
            if player == Player.HUMAN:
                break

        self.current_player = Player.HUMAN
        self.status_label.configure(text="↶ Moves undone. Your turn!")
        self.undo_btn.configure(
            state=tk.NORMAL if self._has_human_move() else tk.DISABLED)
        self.update_stats(None)

    def quit_game(self):
        """Quit application"""
        if messagebox.askyesno("Quit", "Are you sure you want to quit?"):
            self.root.quit()

    def run(self):
        """Run the application"""
        self.root.mainloop()


def main():
    """Entry point"""
    CubicGUIEnhanced().run()


if __name__ == "__main__":
    main()
