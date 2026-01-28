import tkinter as tk
from tkinter import ttk, messagebox
import fitz
from PIL import Image, ImageTk

class FlashcardPro:
    def __init__(self, root, pdf_path):
        self.root = root
        self.root.title("VLSI Flashcard Pro (Mac Optimized)")
        self.root.geometry("1250x950")
        self.root.configure(bg="#2c3e50") 

        try:
            self.doc = fitz.open(pdf_path)
        except Exception as e:
            messagebox.showerror("Error", f"Could not open PDF: {e}")
            self.root.destroy()
            return
            
        self.num_questions = len(self.doc) // 2
        self.states = [0] * self.num_questions 
        self.current_idx = 0
        self.show_answer = False

        self.setup_ui()
        self.bind_keys()
        self.update_view()

    def setup_ui(self):
        # --- SIDEBAR ---
        self.sidebar = tk.Frame(self.root, width=260, bg="#1a252f", padx=20, pady=30)
        self.sidebar.pack(side="left", fill="y")

        tk.Label(self.sidebar, text="STATISTICS", fg="white", bg="#1a252f", font=("Arial", 16, "bold")).pack(pady=(0,30))
        
        self.stat_vars = {s: tk.StringVar(value="0") for s in ["Total", "Correct", "Incorrect", "Remaining"]}
        for stat in ["Total", "Correct", "Incorrect", "Remaining"]:
            f = tk.Frame(self.sidebar, bg="#1a252f")
            f.pack(fill="x", pady=5)
            tk.Label(f, text=f"{stat}:", fg="white", bg="#1a252f", font=("Arial", 11)).pack(side="left")
            tk.Label(f, textvariable=self.stat_vars[stat], fg="white", bg="#1a252f", font=("Arial", 11, "bold")).pack(side="right")

        self.progress_bar = ttk.Progressbar(self.sidebar, length=200, mode='determinate')
        self.progress_bar.pack(pady=(20, 5))

        self.accuracy_bar = ttk.Progressbar(self.sidebar, length=200, mode='determinate')
        self.accuracy_bar.pack(pady=5)
        self.accuracy_label = tk.Label(self.sidebar, text="0% Accuracy", fg="white", bg="#1a252f", font=("Arial", 10, "bold"))
        self.accuracy_label.pack()

        # MAC FIX: Use Label for the Reset button to force color
        self.reset_btn = tk.Label(self.sidebar, text="RESET PROGRESS", bg="#FF0000", fg="white", 
                                 font=("Arial", 10, "bold"), pady=10, cursor="pointinghand")
        self.reset_btn.pack(side="bottom", fill="x")
        self.reset_btn.bind("<Button-1>", lambda e: self.reset_all())

        # --- MAIN AREA ---
        self.main_area = tk.Frame(self.root, bg="#2c3e50")
        self.main_area.pack(side="right", expand=True, fill="both")

        # COMPLETED INDICATOR (Visual bar at the top)
        self.top_indicator = tk.Label(self.main_area, text="NOT COMPLETED", bg="#34495e", fg="white", font=("Arial", 12, "bold"), pady=10)
        self.top_indicator.pack(fill="x")

        self.img_label = tk.Label(self.main_area, bg="#2c3e50")
        self.img_label.pack(expand=True, pady=10)

        # --- CONTROL PANEL ---
        self.ctrl_frame = tk.Frame(self.main_area, bg="#2c3e50", pady=20)
        self.ctrl_frame.pack(fill="x", side="bottom")

        # Navigation Labels (Acting as Buttons)
        nav_box = tk.Frame(self.ctrl_frame, bg="#2c3e50")
        nav_box.pack()

        # Styling for our "Fake" buttons
        def create_fake_btn(parent, text, cmd, width=15, bg="#000000"):
            lbl = tk.Label(parent, text=text, bg=bg, fg="white", font=("Arial", 11, "bold"), 
                          width=width, pady=12, highlightthickness=0, bd=0)
            lbl.pack(side="left", padx=5)
            lbl.bind("<Button-1>", lambda e: cmd())
            return lbl

        self.prev_lbl = create_fake_btn(nav_box, "◀ PREVIOUS", self.prev_q)
        self.flip_lbl = create_fake_btn(nav_box, "SHOW ANSWER", self.toggle_flip, width=22)
        self.next_lbl = create_fake_btn(nav_box, "NEXT ▶", self.next_q)

        # Grading Labels
        self.grade_box = tk.Frame(self.ctrl_frame, bg="#2c3e50")
        self.grade_box.pack(pady=15)

        self.correct_lbl = create_fake_btn(self.grade_box, "CORRECT (C)", lambda: self.mark(1))
        self.incorrect_lbl = create_fake_btn(self.grade_box, "INCORRECT (I)", lambda: self.mark(2))
        self.unmark_lbl = create_fake_btn(self.grade_box, "UNMARK (U)", lambda: self.mark(0))

    def bind_keys(self):
        self.root.bind('<space>', lambda e: self.toggle_flip())
        self.root.bind('<Right>', lambda e: self.next_q())
        self.root.bind('<Left>', lambda e: self.prev_q())
        self.root.bind('c', lambda e: self.mark(1))
        self.root.bind('i', lambda e: self.mark(2))
        self.root.bind('u', lambda e: self.mark(0))

    def update_view(self):
        # Image
        page_idx = (self.current_idx * 2) + (1 if self.show_answer else 0)
        page = self.doc[page_idx]
        pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5))
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        img.thumbnail((950, 650))
        self.photo = ImageTk.PhotoImage(img)
        self.img_label.config(image=self.photo)

        # Flip text
        self.flip_lbl.config(text="HIDE ANSWER" if self.show_answer else "SHOW ANSWER")
        
        # Color & Completion Logic
        state = self.states[self.current_idx]
        
        # Indicator Bar
        if state == 1:
            self.top_indicator.config(text=f"COMPLETED: CORRECT ✓", bg="#27ae60")
        elif state == 2:
            self.top_indicator.config(text=f"COMPLETED: INCORRECT ✗", bg="#c0392b")
        else:
            self.top_indicator.config(text=f"QUESTION {self.current_idx + 1} - NOT COMPLETED", bg="#34495e")

        # Handle "Fake Button" colors
        # Correct/Incorrect only work when answer is shown
        if self.show_answer:
            self.correct_lbl.config(bg="#000000")
            self.incorrect_lbl.config(bg="#000000")
            # Unmark only works if state is 1 or 2
            self.unmark_lbl.config(bg="#000000" if state in [1, 2] else "#808080")
        else:
            self.correct_lbl.config(bg="#808080")
            self.incorrect_lbl.config(bg="#808080")
            self.unmark_lbl.config(bg="#808080")

        # Stats logic
        correct = self.states.count(1)
        incorrect = self.states.count(2)
        remaining = self.states.count(0)
        answered = correct + incorrect
        
        self.stat_vars["Total"].set(str(self.num_questions))
        self.stat_vars["Correct"].set(str(correct))
        self.stat_vars["Incorrect"].set(str(incorrect))
        self.stat_vars["Remaining"].set(str(remaining))

        self.progress_bar['value'] = (answered / self.num_questions) * 100
        if answered > 0:
            acc = (correct / answered) * 100
            self.accuracy_bar['value'] = acc
            self.accuracy_label.config(text=f"{int(acc)}% Accuracy")
        else:
            self.accuracy_bar['value'] = 0
            self.accuracy_label.config(text="0% Accuracy")

    def toggle_flip(self):
        self.show_answer = not self.show_answer
        self.update_view()

    def mark(self, status):
        # Unmark logic: Only allowed if answer is shown AND question is already marked
        if self.show_answer:
            if status == 0 and self.states[self.current_idx] == 0:
                return 
            self.states[self.current_idx] = status
            self.update_view()

    def next_q(self):
        self.current_idx = (self.current_idx + 1) % self.num_questions
        self.show_answer = False
        self.update_view()

    def prev_q(self):
        self.current_idx = (self.current_idx - 1) % self.num_questions
        self.show_answer = False
        self.update_view()

    def reset_all(self):
        if messagebox.askyesno("Reset", "Wipe all progress data?"):
            self.states = [0] * self.num_questions
            self.update_view()

if __name__ == "__main__":
    PDF = "Review_Master.pdf"
    root = tk.Tk()
    app = FlashcardPro(root, PDF)
    root.mainloop()