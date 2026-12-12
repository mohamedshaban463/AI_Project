import tkinter as tk
from tkinter import messagebox
from typing import Optional, Tuple
import threading
from cubic_game import CubicGame, Player
from ai_player import AIPlayer


class CubicGUIEnhanced:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Cubic - 3D Tic-Tac-Toe")
        
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        window_width = min(1400, int(screen_width * 0.9))
        window_height = min(900, int(screen_height * 0.9))
        
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.root.configure(bg="#1a1a2e")
        
        self.game = None
        self.ai = None
        self.current_player = Player.HUMAN
        self.ai_difficulty = 'medium'
        self.ai_heuristic = 'h1'
        self.ai_use_alpha_beta = True
        self.buttons = {}
        self.game_active = False
        self.ai_thinking = False
        self.last_move = None
        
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
        
    def create_ui(self):
        main_container = tk.Frame(self.root, bg=self.colors['bg'])
        main_container.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        self.create_header(main_container)
        
        content_frame = tk.Frame(main_container, bg=self.colors['bg'])
        content_frame.pack(fill=tk.BOTH, expand=True, pady=8)
        
        self.create_sidebar(content_frame)
        
        board_container = tk.Frame(content_frame, bg=self.colors['bg'])
        board_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=15)
        
        self.create_status_area(board_container)
        
        self.create_board(board_container)
        
    def create_header(self, parent):
        header = tk.Frame(parent, bg=self.colors['bg'])
        header.pack(fill=tk.X, pady=(5, 15))
        
        title = tk.Label(
            header,
            text="C U B I C",
            font=("Arial", 38, "bold"),
            bg=self.colors['bg'],
            fg=self.colors['text']
        )
        title.pack()
        
        subtitle = tk.Label(
            header,
            text="3D Tic-Tac-Toe • 4×4×4 Grid",
            font=("Arial", 11),
            bg=self.colors['bg'],
            fg=self.colors['text_secondary']
        )
        subtitle.pack(pady=(2, 0))
        
    def create_sidebar(self, parent):
        sidebar = tk.Frame(
            parent,
            bg=self.colors['secondary_bg'],
            relief=tk.FLAT,
            borderwidth=0,
            width=280
        )
        sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 15))
        sidebar.pack_propagate(False)
        
        tk.Label(
            sidebar,
            text="Game Controls",
            font=("Arial", 15, "bold"),
            bg=self.colors['secondary_bg'],
            fg=self.colors['text']
        ).pack(pady=15, padx=15)
        
        button_config = {
            'font': ("Arial", 10, "bold"),
            'width': 20,
            'height': 2,
            'relief': tk.FLAT,
            'cursor': 'hand2',
            'borderwidth': 0
        }
        
        self.new_game_btn = tk.Button(
            sidebar,
            text="🎮 New Game",
            bg=self.colors['success'],
            fg='#000000',
            activebackground='#05e69c',
            command=self.show_new_game_dialog,
            **button_config
        )
        self.new_game_btn.pack(pady=6, padx=15)
        
        self.hint_btn = tk.Button(
            sidebar,
            text="💡 Get Hint",
            bg=self.colors['warning'],
            fg='#000000',
            activebackground='#ffc700',
            command=self.show_hint,
            state=tk.DISABLED,
            **button_config
        )
        self.hint_btn.pack(pady=6, padx=15)
        
        self.undo_btn = tk.Button(
            sidebar,
            text="↶ Undo Move",
            bg=self.colors['accent'],
            fg=self.colors['text'],
            activebackground='#0d2c4f',
            command=self.undo_move,
            state=tk.DISABLED,
            **button_config
        )
        self.undo_btn.pack(pady=6, padx=15)
        
        tk.Frame(
            sidebar,
            bg=self.colors['accent'],
            height=2
        ).pack(fill=tk.X, pady=15, padx=15)
        
        tk.Label(
            sidebar,
            text="Statistics",
            font=("Arial", 13, "bold"),
            bg=self.colors['secondary_bg'],
            fg=self.colors['text']
        ).pack(pady=(8, 10), padx=15)
        
        self.stats_text = tk.Text(
            sidebar,
            width=28,
            height=10,
            font=("Courier", 8),
            bg=self.colors['accent'],
            fg=self.colors['text'],
            relief=tk.FLAT,
            borderwidth=0,
            padx=8,
            pady=8,
            state=tk.DISABLED,
            wrap=tk.WORD
        )
        self.stats_text.pack(pady=5, padx=15, fill=tk.BOTH, expand=True)
        
        tk.Frame(sidebar, bg=self.colors['secondary_bg']).pack(expand=True)
        
        tk.Button(
            sidebar,
            text="❌ Quit Game",
            bg='#8b0000',
            fg=self.colors['text'],
            activebackground='#660000',
            command=self.quit_game,
            **button_config
        ).pack(pady=15, padx=15, side=tk.BOTTOM)
        
    def create_status_area(self, parent):
        status_frame = tk.Frame(
            parent,
            bg=self.colors['secondary_bg'],
            relief=tk.FLAT
        )
        status_frame.pack(fill=tk.X, pady=(0, 12))
        
        self.status_label = tk.Label(
            status_frame,
            text="Click 'New Game' to start playing",
            font=("Arial", 13, "bold"),
            bg=self.colors['secondary_bg'],
            fg=self.colors['text'],
            pady=10
        )
        self.status_label.pack()
        
        self.info_label = tk.Label(
            status_frame,
            text="",
            font=("Arial", 9),
            bg=self.colors['secondary_bg'],
            fg=self.colors['text_secondary'],
            pady=4
        )
        self.info_label.pack()
        
    def create_board(self, parent):
        board_area = tk.Frame(parent, bg=self.colors['bg'])
        board_area.pack(fill=tk.BOTH, expand=True)

        self.board_canvas = tk.Canvas(
            board_area,
            bg=self.colors['bg'],
            highlightthickness=0
        )
        scrollbar = tk.Scrollbar(
            board_area,
            orient=tk.VERTICAL,
            command=self.board_canvas.yview
        )
        self.board_canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.board_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        board_frame = tk.Frame(self.board_canvas, bg=self.colors['bg'])
        self.board_window = self.board_canvas.create_window(
            (0, 0),
            window=board_frame,
            anchor=tk.NW
        )
        board_frame.bind(
            "<Configure>",
            lambda _event: self.board_canvas.configure(
                scrollregion=self.board_canvas.bbox("all")
            )
        )
        self.board_canvas.bind(
            "<Configure>",
            lambda event: self.board_canvas.itemconfigure(
                self.board_window,
                width=event.width
            )
        )
        self.root.bind_all("<MouseWheel>", self.scroll_board, add="+")

        board_frame.grid_columnconfigure(0, weight=1)
        board_frame.grid_columnconfigure(1, weight=1)

        for z in range(4):
            row = z // 2
            col = z % 2
            self.create_layer(board_frame, z, row, col)

    def scroll_board(self, event):
        canvas = self.board_canvas
        if (
            canvas.winfo_rooty() <= event.y_root
            <= canvas.winfo_rooty() + canvas.winfo_height()
            and canvas.winfo_rootx() <= event.x_root
            <= canvas.winfo_rootx() + canvas.winfo_width()
        ):
            canvas.yview_scroll(-int(event.delta / 120), "units")
            
    def create_layer(self, parent, z: int, grid_row: int, grid_col: int):
        layer_frame = tk.Frame(
            parent,
            bg=self.colors['layer_bg'],
            relief=tk.FLAT,
            borderwidth=0
        )
        layer_frame.grid(row=grid_row, column=grid_col, padx=12, pady=12)
        
        header = tk.Frame(layer_frame, bg=self.colors['layer_bg'])
        header.pack(pady=(8, 6))
        
        tk.Label(
            header,
            text=f"LAYER {z + 1}",
            font=("Arial", 11, "bold"),
            bg=self.colors['layer_bg'],
            fg=self.colors['text']
        ).pack()
        
        grid_container = tk.Frame(layer_frame, bg=self.colors['layer_bg'])
        grid_container.pack(padx=8, pady=(0, 8))
        
        for x in range(4):
            for y in range(4):
                btn = tk.Button(
                    grid_container,
                    text="",
                    width=6,
                    height=3,
                    font=("Arial", 16, "bold"),
                    bg=self.colors['empty'],
                    fg='#ffffff',
                    activebackground=self.colors['empty_hover'],
                    relief=tk.FLAT,
                    borderwidth=0,
                    cursor="hand2",
                    command=lambda x=x, y=y, z=z: self.on_cell_click(x, y, z)
                )
                btn.grid(row=x, column=y, padx=2, pady=2)
                
                btn.bind("<Enter>", lambda e, b=btn: self.on_hover_enter(b))
                btn.bind("<Leave>", lambda e, b=btn: self.on_hover_leave(b))
                
                self.buttons[(x, y, z)] = btn
                
    def on_hover_enter(self, button: tk.Button):
        if button["text"] == "" and self.game_active and not self.ai_thinking:
            button.configure(bg=self.colors['empty_hover'])
            
    def on_hover_leave(self, button: tk.Button):
        if button["text"] == "":
            button.configure(bg=self.colors['empty'])
            
    def show_welcome(self):
        msg = (
            "🎮 Welcome to CUBIC!\n\n"
            "The ultimate 3D Tic-Tac-Toe experience!\n\n"
            "🎯 Objective:\n"
            "Get 4 marks in a row in ANY direction:\n"
            "  • Horizontal, vertical, or through layers\n"
            "  • Diagonal within a layer\n"
            "  • Space diagonal through the cube\n\n"
            "✨ 76 different ways to win!\n\n"
            "Click 'New Game' to start your challenge!"
        )
        messagebox.showinfo("Welcome!", msg)
        
    def show_new_game_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("New Game Setup")
        dialog.geometry("450x670")
        dialog.configure(bg=self.colors['secondary_bg'])
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (dialog.winfo_width() // 2)
        y = (dialog.winfo_screenheight() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")
        
        tk.Label(
            dialog,
            text="⚙️ Game Configuration",
            font=("Arial", 18, "bold"),
            bg=self.colors['secondary_bg'],
            fg=self.colors['text']
        ).pack(pady=25)
        
        tk.Label(
            dialog,
            text="Select AI Difficulty:",
            font=("Arial", 13, "bold"),
            bg=self.colors['secondary_bg'],
            fg=self.colors['text']
        ).pack(pady=(10, 8))
        
        difficulty_var = tk.StringVar(value="medium")
        
        diff_options = [
            ("🟢 Easy - Perfect for beginners", "easy"),
            ("🟡 Medium - Balanced challenge", "medium"),
            ("🔴 Hard - Expert level AI", "hard")
        ]
        
        for text, value in diff_options:
            tk.Radiobutton(
                dialog,
                text=text,
                variable=difficulty_var,
                value=value,
                font=("Arial", 11),
                bg=self.colors['secondary_bg'],
                fg=self.colors['text'],
                selectcolor=self.colors['accent'],
                activebackground=self.colors['secondary_bg'],
                activeforeground=self.colors['text'],
                borderwidth=0,
                highlightthickness=0
            ).pack(anchor=tk.W, padx=60, pady=3)
            
        tk.Label(
            dialog,
            text="AI Heuristic:",
            font=("Arial", 13, "bold"),
            bg=self.colors['secondary_bg'],
            fg=self.colors['text']
        ).pack(pady=(20, 8))

        heuristic_var = tk.StringVar(value=self.ai_heuristic)

        heuristic_options = [
            ("H1 - Line counting", "h1"),
            ("H2 - Line counting + forks + centre control", "h2")
        ]

        for text, value in heuristic_options:
            tk.Radiobutton(
                dialog,
                text=text,
                variable=heuristic_var,
                value=value,
                font=("Arial", 11),
                bg=self.colors['secondary_bg'],
                fg=self.colors['text'],
                selectcolor=self.colors['accent'],
                activebackground=self.colors['secondary_bg'],
                activeforeground=self.colors['text'],
                borderwidth=0,
                highlightthickness=0
            ).pack(anchor=tk.W, padx=60, pady=3)

        tk.Label(
            dialog,
            text="Alpha-Beta Pruning:",
            font=("Arial", 13, "bold"),
            bg=self.colors['secondary_bg'],
            fg=self.colors['text']
        ).pack(pady=(20, 8))

        pruning_var = tk.StringVar(value="on" if self.ai_use_alpha_beta else "off")

        pruning_options = [
            ("On - prune the search tree", "on"),
            ("Off - plain Minimax, no pruning", "off")
        ]

        for text, value in pruning_options:
            tk.Radiobutton(
                dialog,
                text=text,
                variable=pruning_var,
                value=value,
                font=("Arial", 11),
                bg=self.colors['secondary_bg'],
                fg=self.colors['text'],
                selectcolor=self.colors['accent'],
                activebackground=self.colors['secondary_bg'],
                activeforeground=self.colors['text'],
                borderwidth=0,
                highlightthickness=0
            ).pack(anchor=tk.W, padx=60, pady=3)

        tk.Label(
            dialog,
            text="Who plays first?",
            font=("Arial", 13, "bold"),
            bg=self.colors['secondary_bg'],
            fg=self.colors['text']
        ).pack(pady=(20, 8))
        
        first_player_var = tk.StringVar(value="human")
        
        player_options = [
            ("👤 Human (You)", "human"),
            ("🤖 AI (Computer)", "ai")
        ]
        
        for text, value in player_options:
            tk.Radiobutton(
                dialog,
                text=text,
                variable=first_player_var,
                value=value,
                font=("Arial", 11),
                bg=self.colors['secondary_bg'],
                fg=self.colors['text'],
                selectcolor=self.colors['accent'],
                activebackground=self.colors['secondary_bg'],
                activeforeground=self.colors['text'],
                borderwidth=0,
                highlightthickness=0
            ).pack(anchor=tk.W, padx=60, pady=3)
            
        def start():
            self.ai_difficulty = difficulty_var.get()
            self.ai_heuristic = heuristic_var.get()
            self.ai_use_alpha_beta = (pruning_var.get() == "on")
            first = Player.HUMAN if first_player_var.get() == "human" else Player.AI
            dialog.destroy()
            self.start_new_game(first)
            
        tk.Button(
            dialog,
            text="🚀 Start Game",
            font=("Arial", 13, "bold"),
            bg=self.colors['success'],
            fg='#000000',
            activebackground='#05e69c',
            padx=40,
            pady=12,
            relief=tk.FLAT,
            cursor="hand2",
            command=start
        ).pack(pady=25)
        
    def start_new_game(self, first_player: Player):
        """Start a new game"""
        self.game = CubicGame()
        self.ai = AIPlayer(self.ai_difficulty, heuristic_type=self.ai_heuristic,
                           use_alpha_beta=self.ai_use_alpha_beta)
        self.current_player = first_player
        self.game_active = True
        self.ai_thinking = False
        self.last_move = None
        
        for btn in self.buttons.values():
            btn.configure(
                text="",
                bg=self.colors['empty'],
                state=tk.NORMAL
            )
            
        self.hint_btn.configure(state=tk.NORMAL)
        self.undo_btn.configure(state=tk.DISABLED)
        
        self.update_stats(None)
        
        diff_map = {'easy': '🟢 Easy', 'medium': '🟡 Medium', 'hard': '🔴 Hard'}
        self.info_label.configure(
            text=f"Difficulty: {diff_map[self.ai_difficulty]} | "
                 f"Heuristic: {self.ai_heuristic.upper()} | "
                 f"Alpha-Beta: {'ON' if self.ai_use_alpha_beta else 'OFF'} | "
                 f"First: {'You' if first_player == Player.HUMAN else 'AI'}"
        )
        
        if first_player == Player.HUMAN:
            self.status_label.configure(
                text="🎮 Your Turn! Click any empty cell."
            )
        else:
            self.ai_thinking = True
            self.status_label.configure(text="🤖 AI is thinking...")
            self.root.after(800, self.ai_make_move)
            
    def on_cell_click(self, x: int, y: int, z: int):
        if not self.game_active or self.ai_thinking:
            return
            
        if self.current_player != Player.HUMAN:
            return
            
        if not self.game.is_valid_move(x, y, z):
            messagebox.showwarning(
                "Invalid Move",
                "❌ This cell is already occupied!\n\nChoose an empty cell."
            )
            return
            
        self.make_move(x, y, z, Player.HUMAN)
        
        if self.check_game_over():
            return
            
        self.current_player = Player.AI
        self.ai_thinking = True
        self.status_label.configure(text="🤖 AI is thinking...")
        self.undo_btn.configure(state=tk.DISABLED)
        
        threading.Thread(target=self.ai_make_move, daemon=True).start()
        
    def make_move(self, x: int, y: int, z: int, player: Player):
        self.game.make_move(x, y, z, player)
        self.last_move = (x, y, z)
        
        btn = self.buttons[(x, y, z)]
        if player == Player.HUMAN:
            btn.configure(
                text="✕",
                bg=self.colors['human'],
                fg='#ffffff',
                state=tk.DISABLED
            )
        else:
            btn.configure(
                text="◯",
                bg=self.colors['ai'],
                fg='#ffffff',
                state=tk.DISABLED
            )
            
        if player == Player.HUMAN:
            self.undo_btn.configure(state=tk.NORMAL)
            
    def ai_make_move(self):
        if not self.game_active:
            return
            
        move = self.ai.get_move(self.game)
        
        if move:
            x, y, z = move
            stats = self.ai.get_statistics()
            self.root.after(0, lambda: self.ai_move_callback(x, y, z, stats))
            
    def ai_move_callback(self, x: int, y: int, z: int, stats: dict):
        self.make_move(x, y, z, Player.AI)
        self.update_stats(stats)
        self.ai_thinking = False
        
        if self.check_game_over():
            return
            
        self.current_player = Player.HUMAN
        self.status_label.configure(text="🎮 Your Turn! Click any empty cell.")
        self.undo_btn.configure(
            state=tk.NORMAL if self._has_human_move() else tk.DISABLED
        )
        
    def update_stats(self, stats: Optional[dict]):
        self.stats_text.configure(state=tk.NORMAL)
        self.stats_text.delete(1.0, tk.END)
        
        moves_made = len(self.game.move_history) if self.game else 0
        
        text = f"Moves Played: {moves_made}\n"
        text += f"Difficulty: {self.ai_difficulty.title()}\n"
        text += f"Heuristic: {self.ai_heuristic.upper()}\n"
        text += "Alpha-Beta: " + ("ON" if self.ai_use_alpha_beta else "OFF") + "\n"
        text += "-" * 25 + "\n"
        
        if stats:
            text += f"AI Analysis:\n"
            text += f"  Nodes: {stats['nodes_evaluated']:,}\n"
            text += f"  Time: {stats['time_seconds']}s\n"
            text += f"  Speed: {stats['nodes_per_second']:,}/s\n"
        else:
            text += f"\nWaiting for AI\nto make move...\n"
            
        self.stats_text.insert(1.0, text)
        self.stats_text.configure(state=tk.DISABLED)
        
    def check_game_over(self) -> bool:
        winner = self.game.check_winner()
        
        if winner:
            self.game_active = False
            self.disable_all()
            
            if winner == Player.HUMAN:
                self.status_label.configure(text="🎉 YOU WIN! 🎉")
                messagebox.showinfo(
                    "Victory!",
                    "🎉 Congratulations! 🎉\n\n"
                    "You have defeated the AI!\n\n"
                    "Excellent strategic thinking!"
                )
            else:
                self.status_label.configure(text="💻 AI WINS! 💻")
                messagebox.showinfo(
                    "Defeat",
                    "💻 AI Wins! 💻\n\n"
                    "The computer outsmarted you this time.\n\n"
                    "Try again with a different strategy!"
                )
            return True
            
        elif self.game.is_board_full():
            self.game_active = False
            self.disable_all()
            self.status_label.configure(text="🤝 Draw! 🤝")
            messagebox.showinfo(
                "Draw",
                "🤝 It's a Draw! 🤝\n\n"
                "The board is full.\n\n"
                "Both players played well!"
            )
            return True
            
        return False
        
    def disable_all(self):
        for btn in self.buttons.values():
            btn.configure(state=tk.DISABLED)
        self.hint_btn.configure(state=tk.DISABLED)
        self.undo_btn.configure(state=tk.DISABLED)
        
    def show_hint(self):
        if not self.game_active or self.current_player != Player.HUMAN:
            return
            
        self.status_label.configure(text="💭 Calculating best move...")
        self.hint_btn.configure(state=tk.DISABLED)
        
        def calc():
            move = self.ai.get_move(self.game)
            self.root.after(0, lambda: self.hint_callback(move))
            
        threading.Thread(target=calc, daemon=True).start()
        
    def hint_callback(self, move: Optional[Tuple[int, int, int]]):
        if move:
            x, y, z = move
            btn = self.buttons[move]
            original_bg = btn['bg']
            
            def flash(count=0):
                if count < 6:
                    color = self.colors['warning'] if count % 2 == 0 else original_bg
                    btn.configure(bg=color)
                    self.root.after(300, lambda: flash(count + 1))
                else:
                    btn.configure(bg=original_bg)
                    
            flash()
            
            messagebox.showinfo(
                "💡 Hint",
                f"AI suggests this strong move:\n\n"
                f"📍 Position: ({x}, {y}, {z})\n"
                f"   Layer {z + 1}, Row {x}, Column {y}\n\n"
                f"The cell has been highlighted!"
            )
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

        while self.game.move_history:
            x, y, z, player = self.game.move_history[-1]
            self.game.undo_move(x, y, z)
            self.buttons[(x, y, z)].configure(
                text="", bg=self.colors['empty'], state=tk.NORMAL
            )
            if player == Player.HUMAN:
                break

        self.last_move = None
        self.current_player = Player.HUMAN
        self.status_label.configure(text="↶ Moves undone. Your turn!")
        self.undo_btn.configure(
            state=tk.NORMAL if self._has_human_move() else tk.DISABLED
        )
        self.update_stats(None)
        
    def quit_game(self):
        if messagebox.askyesno("Quit", "Are you sure you want to quit?"):
            self.root.quit()
            
    def run(self):
        self.root.mainloop()


def main():
    app = CubicGUIEnhanced()
    app.run()


if __name__ == "__main__":
    main()
