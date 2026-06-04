import re
from pathlib import Path
from tkinter import filedialog, messagebox
import tkinter as tk
import customtkinter as ctk

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

SIGNATURE = "Asb3Eg/4H81ZSBhwhBJULhU2JQBcH17U7eXaw8RffR1E2wbyiAAlg3cHS9EjjgNNkQmr+r6c/KPiUrR5J3rr10OIye5c/De2Yhojo+P8f1B0lwDgIdRR8S7goUAWCxhlYSC9GMnYQYfMiDFzLfLr1M5n/YIPL7uXls/WgrdMdeXAPDmaw7/KWB+NK1ZH8jfYg6J3FhJc/A5pjpQ4B1uMJMkk1pS+cIrpfxBFXQmDs1G5vZjLT8z31VRcO3dIh8+SAPmXX/MN3fRV36NPzt8xytkGIyTMm7JEVvs2Cm3PTBRgTMFGhcI8I3vXZIOkyiJpVUvyO/jhZ3F+3BdyNkN1+Q=="

SYSTEM_CODE = "PMS"
EMPLOYER_ID = "00072384   "
EMPLOYER_ACCOUNT = "SA3380000510608016271879"
CURRENCY = "SAR"
FILE_DATE = "20260604"
MAIN_REF = "17 - 4071377 18-"
REJECT_CODE = "P000  "
FILE_NO = "12-1007479"
DEFAULT_CENTRAL_REF = "998764172"

def clean_amount(v):
    v = str(v or "").replace(",", "").replace("ريال", "").replace("ر.س", "").strip()
    m = re.search(r"\d+(?:\.\d+)?", v)
    return float(m.group(0)) if m else 0.0

def amount_dot(v):
    return f"{int(round(float(v or 0))):013d}.00"

def amount_comma(v):
    return f"{int(round(float(v or 0))):010d},00"

def extract_iban(text):
    s = text.upper().replace(" ", "").replace("-", "").replace(":", "").replace("：", "")
    m = re.search(r"(SA[A-Z0-9]{14,30})", s)
    return m.group(1) if m else ""

def parse_workers(raw, default_salary):
    blocks = re.split(r"(?=\s*(?:الاسم|اسم)\s*[:：])", raw)
    workers = []
    for block in blocks:
        block = block.strip()
        if not block:
            continue

        name_match = re.search(r"(?:الاسم|اسم)\s*[:：]\s*([^\n\r]+)", block)
        id_match = re.search(r"(?:رقم\s*الهوية|الهوية|الإقامة|الاقامة)\s*[:：]?\s*(\d{7,15})", block)
        iban_value = extract_iban(block)

        amounts = []
        for line in block.splitlines():
            line = line.strip()
            if re.fullmatch(r"[\d,]+(?:\.\d+)?(?:\s*ريال)?", line):
                amounts.append(clean_amount(line))
        salary = amounts[-1] if amounts else default_salary

        if name_match or id_match or iban_value:
            workers.append({
                "name": (name_match.group(1).strip() if name_match else "Jan"),
                "id": (id_match.group(1).strip() if id_match else ""),
                "iban": iban_value,
                "salary": float(salary or default_salary or 0),
            })
    return workers

def validate(workers):
    errors = []
    if not workers:
        errors.append("لم يتم استخراج أي عامل")
    for i, w in enumerate(workers, 1):
        if not w["id"]:
            errors.append(f"العامل {i}: رقم الهوية مفقود")
        if not w["iban"]:
            errors.append(f"العامل {i}: الآيبان مفقود")
        elif not w["iban"].startswith("SA"):
            errors.append(f"العامل {i}: الآيبان لازم يبدأ بـ SA")
        if w["salary"] <= 0:
            errors.append(f"العامل {i}: الراتب مفقود أو صفر")
    return errors

def build_file(workers, central_start):
    total = sum(w["salary"] for w in workers)
    lines = []
    lines.append("\t".join([
        SYSTEM_CODE, EMPLOYER_ID, EMPLOYER_ACCOUNT, CURRENCY, FILE_DATE,
        amount_dot(total), FILE_DATE, MAIN_REF, REJECT_CODE, FILE_NO
    ]))

    try:
        base_ref = int(central_start)
    except Exception:
        base_ref = int(DEFAULT_CENTRAL_REF)

    for i, w in enumerate(workers, 1):
        gross_dot = amount_dot(w["salary"])
        salary_comma = amount_comma(w["salary"])
        central = f"Centralization Ref:{base_ref + i - 1}"
        ref_no = f"260227515189306{i}"
        lines.append("\t".join([
            gross_dot,
            f"{w['iban']:<37}",
            f"{'Jan':<142}",
            f"{'RJHI':<142}",
            f"{central:<140}",
            "      ",
            salary_comma,
            "0000000000,00",
            "0000000000,00",
            "0000000000,00",
            w["id"],
            ref_no,
            "Success ",
            FILE_DATE,
        ]))

    lines.append("-")
    lines.append(SIGNATURE)
    return "\n".join(lines)

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("السيف")
        self.geometry("470x690")
        self.minsize(455, 650)
        self.configure(fg_color="#171717")

        ctk.CTkLabel(self, text="السيف", font=("Arial", 30, "bold"), text_color="#00c8ff").pack(pady=(10, 0))
        ctk.CTkLabel(self, text="أداة تجهيز ملف الأجور", font=("Arial", 12), text_color="#eeeeee").pack(pady=(0, 8))

        self.e_ref = ctk.CTkEntry(self, width=420, height=34, justify="center", placeholder_text="Centralization Ref")
        self.e_ref.insert(0, DEFAULT_CENTRAL_REF)
        self.e_ref.pack(pady=3)

        self.e_salary = ctk.CTkEntry(self, width=420, height=34, justify="center", placeholder_text="الراتب الافتراضي")
        self.e_salary.insert(0, "4000")
        self.e_salary.pack(pady=3)

        ctk.CTkLabel(self, text="القالب: PMS / 12-1007479 / 4173653", font=("Arial", 11), text_color="#ffd84d").pack(pady=2)

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=20, pady=(5, 5))
        top.grid_columnconfigure((0,1,2,3), weight=1)
        ctk.CTkButton(top, text="لصق", height=32, command=self.paste).grid(row=0, column=0, padx=3, sticky="ew")
        ctk.CTkButton(top, text="الكل تحديد", height=32, fg_color="#555", command=self.select_all).grid(row=0, column=1, padx=3, sticky="ew")
        ctk.CTkButton(top, text="فحص", height=32, fg_color="#777", command=self.check).grid(row=0, column=2, padx=3, sticky="ew")
        ctk.CTkButton(top, text="توليد", height=32, fg_color="#18c8e8", command=self.generate).grid(row=0, column=3, padx=3, sticky="ew")

        frame = ctk.CTkFrame(self, fg_color="#202020", border_width=1, border_color="#666")
        frame.pack(fill="both", expand=True, padx=20, pady=(2, 6))
        self.text = tk.Text(frame, bg="#202020", fg="white", insertbackground="white", font=("Arial", 12), relief="flat", wrap="word", padx=10, pady=10)
        self.text.pack(fill="both", expand=True, padx=8, pady=8)
        self.text.bind("<Control-v>", self.paste_event)
        self.text.bind("<Control-a>", self.select_all_event)
        self.text.bind("<Button-3>", self.menu_popup)

        self.menu = tk.Menu(self, tearoff=0)
        self.menu.add_command(label="تحديد الكل", command=self.select_all)
        self.menu.add_command(label="لصق", command=self.paste)
        self.menu.add_command(label="نسخ", command=lambda: self.text.event_generate("<<Copy>>"))

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(fill="x", padx=20, pady=(0, 8))
        bottom.grid_columnconfigure((0,1), weight=1)
        ctk.CTkButton(bottom, text="حذف", height=38, fg_color="#b0182f", command=lambda: self.text.delete("1.0", "end")).grid(row=0, column=0, padx=4, sticky="ew")
        ctk.CTkButton(bottom, text="توليد ملف", height=38, fg_color="#18c8e8", font=("Arial", 13, "bold"), command=self.generate).grid(row=0, column=1, padx=4, sticky="ew")

        self.status = ctk.CTkLabel(self, text="جاهز", text_color="#ffd84d", font=("Arial", 11, "bold"))
        self.status.pack(pady=(0, 5))

    def select_all_event(self, event=None):
        self.select_all()
        return "break"

    def select_all(self):
        self.text.tag_add("sel", "1.0", "end")
        self.text.focus_set()

    def paste_event(self, event=None):
        self.paste()
        return "break"

    def paste(self):
        try:
            self.text.insert("insert", self.clipboard_get())
        except:
            messagebox.showwarning("تنبيه", "لا يوجد نص منسوخ")

    def menu_popup(self, event):
        self.menu.tk_popup(event.x_root, event.y_root)

    def workers(self):
        return parse_workers(self.text.get("1.0", "end"), clean_amount(self.e_salary.get()))

    def check(self):
        workers = self.workers()
        errors = validate(workers)
        if errors:
            messagebox.showerror("نواقص", "\n".join(errors[:40]))
        else:
            messagebox.showinfo("الفحص", f"الفحص سليم\nعدد العمال: {len(workers)}")

    def generate(self):
        workers = self.workers()
        errors = validate(workers)
        if errors:
            messagebox.showerror("لا يمكن توليد ملف ناقص", "\n".join(errors[:40]))
            return

        path = filedialog.asksaveasfilename(
            title="اختار مكان حفظ ملف الأجور",
            defaultextension=".txt",
            initialfile="1007479.txt",
            filetypes=[("Text Files", "*.txt")]
        )
        if not path:
            return

        Path(path).write_text(build_file(workers, self.e_ref.get().strip()), encoding="utf-8")
        self.status.configure(text="تم توليد الملف")
        messagebox.showinfo("تم", f"تم توليد الملف بنجاح:\n{path}")

if __name__ == "__main__":
    App().mainloop()
