import ast
import math
import operator
import re
import tkinter as tk


# Safe AST-based math evaluator (avoids unsafe eval())
OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def safe_eval(expr: str) -> float:
    """Safely evaluate a basic arithmetic expression."""
    tree = ast.parse(expr, mode="eval")

    def _eval(node):
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            left = _eval(node.left)
            right = _eval(node.right)
            if isinstance(node.op, ast.Div) and right == 0:
                raise ZeroDivisionError("Cannot divide by zero")
            return OPERATORS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](_eval(node.operand))
        raise ValueError("Unsupported expression")

    return _eval(tree)


class RoundedButton(tk.Canvas):
    """Cross-platform rounded button with hover and press feedback."""

    def __init__(
        self,
        parent,
        text: str,
        command,
        bg_color: str,
        hover_color: str,
        active_color: str,
        fg_color: str = "#FFFFFF",
        canvas_bg: str = "#121214",
        font=("Segoe UI", 18, "bold"),
        radius: int = 28,
        **kwargs,
    ):
        super().__init__(
            parent,
            bg=canvas_bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            **kwargs,
        )
        self.text = text
        self.command = command
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.active_color = active_color
        self.fg_color = fg_color
        self.font = font
        self.radius = radius
        self._is_hovered = False

        self.bind("<Configure>", self._redraw)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def _draw_rounded_rect(self, x1, y1, x2, y2, r, fill):
        r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
        self.create_oval(x1, y1, x1 + 2 * r, y1 + 2 * r, fill=fill, outline="", tags="bg")
        self.create_oval(x2 - 2 * r, y1, x2, y1 + 2 * r, fill=fill, outline="", tags="bg")
        self.create_oval(x1, y2 - 2 * r, x1 + 2 * r, y2, fill=fill, outline="", tags="bg")
        self.create_oval(x2 - 2 * r, y2 - 2 * r, x2, y2, fill=fill, outline="", tags="bg")
        self.create_rectangle(x1 + r, y1, x2 - r, y2, fill=fill, outline="", tags="bg")
        self.create_rectangle(x1, y1 + r, x2, y2 - r, fill=fill, outline="", tags="bg")

    def _redraw(self, _event=None):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 2 or h <= 2:
            return
        pad = 3
        fill = self.hover_color if self._is_hovered else self.bg_color
        self._draw_rounded_rect(pad, pad, w - pad, h - pad, self.radius, fill)
        self.create_text(
            w / 2,
            h / 2,
            text=self.text,
            fill=self.fg_color,
            font=self.font,
            tags="label",
        )

    def _on_enter(self, _event):
        self._is_hovered = True
        self.itemconfig("bg", fill=self.hover_color)

    def _on_leave(self, _event):
        self._is_hovered = False
        self.itemconfig("bg", fill=self.bg_color)

    def _on_press(self, _event):
        self.itemconfig("bg", fill=self.active_color)

    def _on_release(self, event):
        in_bounds = 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height()
        self.itemconfig("bg", fill=self.hover_color if in_bounds else self.bg_color)
        if in_bounds and self.command:
            self.command()


class CalculatorApp(tk.Tk):
    BG = "#121214"
    DISPLAY_BG = "#1C1C1E"
    TEXT_PRIMARY = "#FFFFFF"
    TEXT_SECONDARY = "#8E8E93"

    # Button themes: (normal, hover, active, text)
    THEME_NUM = ("#2C2C2E", "#3A3A3C", "#48484A", "#FFFFFF")
    THEME_UTIL = ("#3A3A3C", "#48484A", "#58585A", "#E5E5EA")
    THEME_OP = ("#FF9F0A", "#FFB340", "#CC7A00", "#FFFFFF")
    THEME_EQ = ("#30D158", "#4CD964", "#248A3D", "#FFFFFF")

    DISPLAY_OPS = {"+": "+", "-": "−", "*": "×", "/": "÷"}
    PRETTY_TO_RAW = str.maketrans({"−": "-", "×": "*", "÷": "/"})

    def __init__(self):
        super().__init__()
        self.title("Calculator")
        self.geometry("350x560")
        self.minsize(310, 480)
        self.configure(bg=self.BG)

        self.current_expr = "0"
        self.just_evaluated = False

        self._build_ui()
        self._bind_keys()

    def _build_ui(self):
        # Display card
        display_frame = tk.Frame(self, bg=self.DISPLAY_BG, padx=20, pady=18)
        display_frame.pack(fill="x", padx=16, pady=(18, 12))

        self.history_var = tk.StringVar(value="")
        self.history_label = tk.Label(
            display_frame,
            textvariable=self.history_var,
            bg=self.DISPLAY_BG,
            fg=self.TEXT_SECONDARY,
            font=("Segoe UI", 13),
            anchor="e",
        )
        self.history_label.pack(fill="x", pady=(0, 6))

        self.display_var = tk.StringVar(value="0")
        self.display_label = tk.Label(
            display_frame,
            textvariable=self.display_var,
            bg=self.DISPLAY_BG,
            fg=self.TEXT_PRIMARY,
            font=("Segoe UI", 36, "bold"),
            anchor="e",
        )
        self.display_label.pack(fill="x")

        # Button grid
        grid_frame = tk.Frame(self, bg=self.BG)
        grid_frame.pack(fill="both", expand=True, padx=12, pady=(0, 16))

        layout = [
            [("AC", self.THEME_UTIL, self.clear), ("⌫", self.THEME_UTIL, self.backspace), ("%", self.THEME_UTIL, self.apply_percent), ("÷", self.THEME_OP, lambda: self.append_operator("/"))],
            [("7", self.THEME_NUM, lambda: self.append_digit("7")), ("8", self.THEME_NUM, lambda: self.append_digit("8")), ("9", self.THEME_NUM, lambda: self.append_digit("9")), ("×", self.THEME_OP, lambda: self.append_operator("*"))],
            [("4", self.THEME_NUM, lambda: self.append_digit("4")), ("5", self.THEME_NUM, lambda: self.append_digit("5")), ("6", self.THEME_NUM, lambda: self.append_digit("6")), ("−", self.THEME_OP, lambda: self.append_operator("-"))],
            [("1", self.THEME_NUM, lambda: self.append_digit("1")), ("2", self.THEME_NUM, lambda: self.append_digit("2")), ("3", self.THEME_NUM, lambda: self.append_digit("3")), ("+", self.THEME_OP, lambda: self.append_operator("+"))],
            [("±", self.THEME_NUM, self.toggle_sign), ("0", self.THEME_NUM, lambda: self.append_digit("0")), (".", self.THEME_NUM, self.append_decimal), ("=", self.THEME_EQ, self.evaluate)],
        ]

        for r, row in enumerate(layout):
            grid_frame.rowconfigure(r, weight=1)
            for c, (label, theme, cmd) in enumerate(row):
                grid_frame.columnconfigure(c, weight=1)
                bg, hover, active, fg = theme
                btn = RoundedButton(
                    grid_frame,
                    text=label,
                    command=cmd,
                    bg_color=bg,
                    hover_color=hover,
                    active_color=active,
                    fg_color=fg,
                    canvas_bg=self.BG,
                    font=("Segoe UI", 18, "bold"),
                    radius=22,
                )
                btn.grid(row=r, column=c, sticky="nsew", padx=3, pady=3)

    def _bind_keys(self):
        for digit in "0123456789":
            self.bind(digit, lambda e, d=digit: self.append_digit(d))
        for op in "+-*/":
            self.bind(op, lambda e, o=op: self.append_operator(o))
        self.bind(".", lambda e: self.append_decimal())
        self.bind("%", lambda e: self.apply_percent())
        self.bind("<Return>", lambda e: self.evaluate())
        self.bind("<KP_Enter>", lambda e: self.evaluate())
        self.bind("=", lambda e: self.evaluate())
        self.bind("<BackSpace>", lambda e: self.backspace())
        self.bind("<Escape>", lambda e: self.clear())
        self.bind("c", lambda e: self.clear())
        self.bind("C", lambda e: self.clear())

    def _refresh_display(self):
        text = self.current_expr
        self.display_var.set(text)

        # Auto-scale font so long expressions stay readable
        length = len(text)
        if length <= 9:
            size = 36
        elif length <= 13:
            size = 28
        elif length <= 18:
            size = 22
        else:
            size = 17
        self.display_label.config(font=("Segoe UI", size, "bold"))

    def _is_error(self) -> bool:
        return self.current_expr in ("Error", "Cannot ÷ 0")

    def clear(self):
        self.current_expr = "0"
        self.history_var.set("")
        self.just_evaluated = False
        self._refresh_display()

    def backspace(self):
        if self._is_error() or self.just_evaluated:
            self.clear()
            return
        if len(self.current_expr) > 1:
            self.current_expr = self.current_expr[:-1]
        else:
            self.current_expr = "0"
        self._refresh_display()

    def append_digit(self, digit: str):
        if self._is_error() or self.just_evaluated:
            self.current_expr = digit
            self.just_evaluated = False
        elif self.current_expr == "0":
            self.current_expr = digit
        else:
            self.current_expr += digit
        self._refresh_display()

    def append_decimal(self):
        if self._is_error() or self.just_evaluated:
            self.current_expr = "0."
            self.just_evaluated = False
            self._refresh_display()
            return

        # Only add a decimal if the active number segment doesn't already have one
        parts = re.split(r"[+−×÷]", self.current_expr)
        if "." not in parts[-1]:
            if parts[-1] == "":
                self.current_expr += "0."
            else:
                self.current_expr += "."
            self._refresh_display()

    def append_operator(self, raw_op: str):
        if self._is_error():
            self.current_expr = "0"
        self.just_evaluated = False
        pretty_op = self.DISPLAY_OPS[raw_op]

        if self.current_expr[-1] in "+−×÷":
            self.current_expr = self.current_expr[:-1] + pretty_op
        else:
            self.current_expr += pretty_op
        self._refresh_display()

    def toggle_sign(self):
        if self._is_error() or self.current_expr == "0":
            return
        self.just_evaluated = False

        # Toggle sign of the final number token
        match = re.search(r"(\d+\.?\d*)$", self.current_expr)
        if not match:
            return
        start = match.start()
        num = match.group(1)
        prefix = self.current_expr[:start]

        if prefix.endswith("−") and (len(prefix) == 1 or prefix[-2] in "+−×÷"):
            self.current_expr = prefix[:-1] + num
        else:
            self.current_expr = prefix + "−" + num
        self._refresh_display()

    def apply_percent(self):
        if self._is_error():
            return
        match = re.search(r"(\d+\.?\d*)$", self.current_expr)
        if not match:
            return
        value = float(match.group(1)) / 100
        formatted = self._format_number(value)
        self.current_expr = self.current_expr[: match.start()] + formatted
        self._refresh_display()

    def evaluate(self):
        if self._is_error():
            return
        expr_display = self.current_expr.rstrip("+−×÷")
        if not expr_display:
            return

        raw_expr = expr_display.translate(self.PRETTY_TO_RAW)
        try:
            result = safe_eval(raw_expr)
            if math.isnan(result) or math.isinf(result):
                raise ValueError("Overflow")
            self.history_var.set(f"{expr_display} =")
            self.current_expr = self._format_number(result)
            self.just_evaluated = True
        except ZeroDivisionError:
            self.history_var.set(f"{expr_display} =")
            self.current_expr = "Cannot ÷ 0"
            self.just_evaluated = True
        except Exception:
            self.current_expr = "Error"
            self.just_evaluated = True

        self._refresh_display()

    @staticmethod
    def _format_number(value: float) -> str:
        # Clean floating-point noise (e.g., 0.1 + 0.2 -> 0.3) and drop trailing .0
        if value == int(value) and abs(value) < 1e12:
            return str(int(value))
        return f"{value:.10g}"


if __name__ == "__main__":
    app = CalculatorApp()
    app.mainloop()