# -*- coding: utf-8 -*-
"""
Генератор случайных кодов со штрихкодом, QR-кодом и экспортом в PDF.

Автор: сгенерировано с помощью Claude
"""

import io
import random
import string
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from PIL import Image, ImageTk
import qrcode
import barcode
from barcode.writer import ImageWriter
from reportlab.lib.pagesizes import A5
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader


APP_TITLE = "Генератор кодов"


# ----------------------------------------------------------------------
# Логика генерации
# ----------------------------------------------------------------------

def generate_code(length: int, use_letters: bool, use_digits: bool) -> str:
    pool = ""
    if use_letters:
        pool += string.ascii_letters  # латинские буквы (A-Z, a-z)
    if use_digits:
        pool += string.digits
    if not pool:
        raise ValueError("Нужно выбрать хотя бы один тип символов (буквы или цифры).")
    return "".join(random.choice(pool) for _ in range(length))


def make_qr_image(text: str) -> Image.Image:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(text)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").convert("RGB")


def make_barcode_image(text: str) -> Image.Image:
    # Code128 поддерживает полный ASCII (латинские буквы + цифры)
    code128 = barcode.get_barcode_class("code128")
    writer = ImageWriter()
    writer.set_options({
        "module_height": 15.0,
        "font_size": 10,
        "text_distance": 3,
        "quiet_zone": 4,
    })
    obj = code128(text, writer=writer)
    buf = io.BytesIO()
    obj.write(buf)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


# ----------------------------------------------------------------------
# GUI
# ----------------------------------------------------------------------

class ImageWindow(tk.Toplevel):
    """Отдельное окно для показа картинки (штрихкод / QR) с возможностью сохранить как PNG."""

    def __init__(self, master, title: str, pil_image: Image.Image):
        super().__init__(master)
        self.title(title)
        self.resizable(False, False)
        self.pil_image = pil_image

        # Ограничим размер отображения, чтобы окно не было гигантским
        display_img = pil_image.copy()
        max_w = 500
        if display_img.width > max_w:
            ratio = max_w / display_img.width
            display_img = display_img.resize(
                (max_w, int(display_img.height * ratio)), Image.LANCZOS
            )

        self.tk_image = ImageTk.PhotoImage(display_img)
        lbl = tk.Label(self, image=self.tk_image, bg="white")
        lbl.pack(padx=10, pady=10)

        btn = ttk.Button(self, text="Сохранить как PNG...", command=self.save_png)
        btn.pack(pady=(0, 10))

    def save_png(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG изображение", "*.png")],
            title="Сохранить изображение",
        )
        if path:
            self.pil_image.save(path)
            messagebox.showinfo(APP_TITLE, "Изображение сохранено.")


class CodeGeneratorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.resizable(False, False)
        self.current_code = ""

        pad = {"padx": 10, "pady": 6}

        main = ttk.Frame(self)
        main.pack(fill="both", expand=True, padx=10, pady=10)

        # --- Настройки ---
        settings = ttk.LabelFrame(main, text="Настройки генерации")
        settings.pack(fill="x", **pad)

        row1 = ttk.Frame(settings)
        row1.pack(fill="x", padx=8, pady=6)
        ttk.Label(row1, text="Количество символов:").pack(side="left")
        self.length_var = tk.IntVar(value=8)
        spin = ttk.Spinbox(row1, from_=1, to=128, width=6, textvariable=self.length_var)
        spin.pack(side="left", padx=8)

        row2 = ttk.Frame(settings)
        row2.pack(fill="x", padx=8, pady=(0, 8))
        self.letters_var = tk.BooleanVar(value=True)
        self.digits_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(row2, text="Латинские буквы (A-Z, a-z)",
                         variable=self.letters_var).pack(side="left", padx=(0, 15))
        ttk.Checkbutton(row2, text="Цифры (0-9)",
                         variable=self.digits_var).pack(side="left")

        # --- Кнопка генерации ---
        gen_btn = ttk.Button(main, text="Сгенерировать код", command=self.on_generate)
        gen_btn.pack(fill="x", **pad)

        # --- Результат ---
        result_frame = ttk.LabelFrame(main, text="Результат")
        result_frame.pack(fill="x", **pad)

        self.result_var = tk.StringVar(value="")
        entry = ttk.Entry(result_frame, textvariable=self.result_var,
                           font=("Consolas", 14), justify="center", state="readonly")
        entry.pack(fill="x", padx=8, pady=8)

        copy_btn = ttk.Button(result_frame, text="Копировать в буфер обмена",
                               command=self.copy_code)
        copy_btn.pack(fill="x", padx=8, pady=(0, 8))

        # --- Действия ---
        actions = ttk.Frame(main)
        actions.pack(fill="x", **pad)

        self.barcode_btn = ttk.Button(actions, text="Показать штрихкод",
                                       command=self.show_barcode, state="disabled")
        self.barcode_btn.pack(side="left", expand=True, fill="x", padx=(0, 5))

        self.qr_btn = ttk.Button(actions, text="Показать QR-код",
                                  command=self.show_qr, state="disabled")
        self.qr_btn.pack(side="left", expand=True, fill="x", padx=5)

        self.pdf_btn = ttk.Button(main, text="Сохранить в PDF (код + штрихкод + QR)",
                                   command=self.save_pdf, state="disabled")
        self.pdf_btn.pack(fill="x", **pad)

    # ------------------------------------------------------------------

    def on_generate(self):
        try:
            length = int(self.length_var.get())
            code = generate_code(length, self.letters_var.get(), self.digits_var.get())
        except ValueError as e:
            messagebox.showerror(APP_TITLE, str(e))
            return
        except tk.TclError:
            messagebox.showerror(APP_TITLE, "Введите корректное количество символов.")
            return

        self.current_code = code
        self.result_var.set(code)
        self.barcode_btn.config(state="normal")
        self.qr_btn.config(state="normal")
        self.pdf_btn.config(state="normal")

    def copy_code(self):
        if not self.current_code:
            return
        self.clipboard_clear()
        self.clipboard_append(self.current_code)
        messagebox.showinfo(APP_TITLE, "Код скопирован в буфер обмена.")

    def show_barcode(self):
        if not self.current_code:
            return
        try:
            img = make_barcode_image(self.current_code)
        except Exception as e:
            messagebox.showerror(APP_TITLE, f"Не удалось построить штрихкод:\n{e}")
            return
        ImageWindow(self, "Штрихкод", img)

    def show_qr(self):
        if not self.current_code:
            return
        img = make_qr_image(self.current_code)
        ImageWindow(self, "QR-код", img)

    def save_pdf(self):
        if not self.current_code:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF документ", "*.pdf")],
            title="Сохранить PDF",
            initialfile=f"code_{self.current_code}.pdf",
        )
        if not path:
            return

        try:
            qr_img = make_qr_image(self.current_code)
            barcode_img = make_barcode_image(self.current_code)
            self._build_pdf(path, self.current_code, qr_img, barcode_img)
        except Exception as e:
            messagebox.showerror(APP_TITLE, f"Не удалось сохранить PDF:\n{e}")
            return

        messagebox.showinfo(APP_TITLE, "PDF успешно сохранён.")

    @staticmethod
    def _build_pdf(path: str, code: str, qr_img: Image.Image, barcode_img: Image.Image):
        page_w, page_h = A5
        c = canvas.Canvas(path, pagesize=A5)

        c.setFont("Helvetica-Bold", 16)
        c.drawCentredString(page_w / 2, page_h - 25 * mm, "Сгенерированный код")

        c.setFont("Courier-Bold", 18)
        c.drawCentredString(page_w / 2, page_h - 35 * mm, code)

        # Штрихкод
        bc_w = 90 * mm
        bc_h = bc_w * barcode_img.height / barcode_img.width
        bc_x = (page_w - bc_w) / 2
        bc_y = page_h - 55 * mm - bc_h
        c.drawImage(ImageReader(barcode_img), bc_x, bc_y, width=bc_w, height=bc_h)

        # QR-код
        qr_size = 70 * mm
        qr_x = (page_w - qr_size) / 2
        qr_y = bc_y - 15 * mm - qr_size
        c.drawImage(ImageReader(qr_img), qr_x, qr_y, width=qr_size, height=qr_size)

        c.setFont("Helvetica", 9)
        c.drawCentredString(page_w / 2, 10 * mm, "Сгенерировано приложением 'Генератор кодов'")

        c.showPage()
        c.save()


if __name__ == "__main__":
    app = CodeGeneratorApp()
    app.mainloop()
