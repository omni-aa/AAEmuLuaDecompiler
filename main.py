import subprocess
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import webbrowser

def is_lua_bytecode(data):
    return data[:4] == b'\x1bLua'

def decrypt_alb(data):
    for key in [0xAA, 0x1B, 0x73, 0x42, 0x89]:
        decrypted = bytes(b ^ key for b in data)
        if is_lua_bytecode(decrypted):
            return decrypted
    if data[:4] == b'ALB\x00':
        body = data[16:]
        for key in [0xAA, 0x1B, 0x73, 0x42, 0x89]:
            decrypted = bytes(b ^ key for b in body)
            if is_lua_bytecode(decrypted):
                return decrypted
    return data if is_lua_bytecode(data) else None

def run_unluac(unluac_jar_path, input_luac_path, output_lua_path):
    cmd = ['java', '-jar', unluac_jar_path, input_luac_path]
    with open(output_lua_path, 'w', encoding='utf-8') as out_file:
        subprocess.run(cmd, stdout=out_file, stderr=subprocess.DEVNULL)

def check_java_installed():
    try:
        result = subprocess.run(
            ['java', '-version'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        if result.returncode == 0 or b'version' in result.stderr:
            return True
        return False
    except FileNotFoundError:
        return False

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

class AlbDecompilerGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ArcheAge ALB Decompiler")
        self.geometry("700x500")

        base_dir = get_base_dir()
        default_jar_path = os.path.join(base_dir, "utils", "unluac.jar")

        self.alb_path = tk.StringVar()
        self.jar_path = tk.StringVar(value=default_jar_path)

        self.create_widgets()

    def create_widgets(self):
        tk.Label(self, text="Select .alb file:").pack(anchor="w", padx=10, pady=(10,0))
        frm_alb = tk.Frame(self)
        frm_alb.pack(fill="x", padx=10)
        tk.Entry(frm_alb, textvariable=self.alb_path).pack(side="left", fill="x", expand=True)
        tk.Button(frm_alb, text="Browse...", command=self.browse_alb).pack(side="left", padx=5)

        tk.Label(self, text="Using unluac.jar from dependencies folder:").pack(anchor="w", padx=10, pady=(10,0))
        jar_entry = tk.Entry(self, textvariable=self.jar_path, state="readonly")
        jar_entry.pack(fill="x", padx=10)

        tk.Button(self, text="Decrypt & Decompile", command=self.process_file).pack(pady=15)

        tk.Label(self, text="Output / Decompiled Lua:").pack(anchor="w", padx=10)
        self.txt_output = scrolledtext.ScrolledText(self, wrap="word", height=15)
        self.txt_output.pack(fill="both", expand=True, padx=10, pady=(0,10))

    def browse_alb(self):
        filename = filedialog.askopenfilename(filetypes=[("ALB files", "*.alb"), ("All files", "*.*")])
        if filename:
            self.alb_path.set(filename)

    def process_file(self):
        alb_file = self.alb_path.get()
        jar_file = self.jar_path.get()
        self.txt_output.delete("1.0", tk.END)

        if not alb_file or not os.path.isfile(alb_file):
            messagebox.showerror("Error", "Please select a valid .alb file")
            return

        if not os.path.isfile(jar_file):
            messagebox.showerror("Error", f"Could not find unluac.jar at:\n{jar_file}")
            return

        if not check_java_installed():
            if messagebox.askyesno(
                "Java Not Found",
                "Java Runtime Environment (JRE) is not installed or not found on your system.\n"
                "Do you want to open the Java download page in your browser?"
            ):
                webbrowser.open("https://adoptium.net/temurin/releases/")
            return

        self.txt_output.insert(tk.END, f"Reading file: {alb_file}\n")
        try:
            with open(alb_file, 'rb') as f:
                raw_data = f.read()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read .alb file:\n{e}")
            return

        self.txt_output.insert(tk.END, "Decrypting .alb data...\n")
        luac_data = decrypt_alb(raw_data)
        if not luac_data:
            messagebox.showerror("Error", "Failed to decrypt .alb file")
            return

        temp_luac = alb_file + ".luac"
        temp_lua = alb_file + ".lua"

        try:
            with open(temp_luac, 'wb') as f:
                f.write(luac_data)
            self.txt_output.insert(tk.END, f"✅ Decrypted bytecode saved to: {temp_luac}\n")
            self.txt_output.insert(tk.END, "▶ Running unluac.jar...\n")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to write decrypted .luac file:\n{e}")
            return

        try:
            run_unluac(jar_file, temp_luac, temp_lua)
            self.txt_output.insert(tk.END, f"✅ Decompiled Lua saved to: {temp_lua}\n\n")

            # Automatically delete the intermediate .luac file
            if os.path.exists(temp_luac):
                os.remove(temp_luac)
                self.txt_output.insert(tk.END, f"🗑️ Deleted intermediate file: {temp_luac}\n")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to run unluac.jar:\n{e}")
            return

        try:
            with open(temp_lua, 'r', encoding='utf-8') as f:
                decompiled_code = f.read()
            self.txt_output.insert(tk.END, "───────── Decompiled Lua ─────────\n")
            self.txt_output.insert(tk.END, decompiled_code)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read decompiled Lua file:\n{e}")

if __name__ == "__main__":
    app = AlbDecompilerGUI()
    app.mainloop()
