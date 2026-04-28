import os, sys, shutil, subprocess, time, psutil, threading
import customtkinter as ctk

class PercheckEngine:
    def __init__(self):
        self.is_linux = sys.platform.startswith("linux")

    def get_gpu_usage(self):
        try:
            if shutil.which("nvidia-smi"):
                out = subprocess.check_output(["nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"]).decode()
                return f"{out.strip()}%"
            if sys.platform == "darwin":
                return "Dynamic"
            return "0%"
        except: return "0%"

    def profile_code(self, lang, code):
        start_time = time.perf_counter()
        
        if lang == "Python":
            cmd = ["python3", "-c", code]
        else:
            with open("Temp.java", "w") as f:
                f.write(code)
            subprocess.run(["javac", "Temp.java"])
            cmd = ["java", "Temp"]

        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        p_stats = psutil.Process(proc.pid)
        
        max_mem, max_cpu = 0, 0
        while proc.poll() is None:
            try:
                max_mem = max(max_mem, p_stats.memory_info().rss)
                max_cpu = max(max_cpu, p_stats.cpu_percent(interval=0.05))
            except: break

        duration = (time.perf_counter() - start_time) * 1000
        gpu = self.get_gpu_usage()
        
        try:
            ssd = p_stats.io_counters().write_bytes
        except:
            ssd = 0

        return {
            "CPU": f"{max_cpu}%",
            "GPU": gpu,
            "RAM": f"{max_mem} B",
            "SSD": f"{ssd} B",
            "Time": f"{duration:.2f} ms"
        }

class PercheckGUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.engine = PercheckEngine()
        self.title("PERCHECK")
        self.geometry("800x600")
        ctk.set_appearance_mode("dark")

        self.grid_columnconfigure(0, weight=1)
        
        self.title_lbl = ctk.CTkLabel(self, text="PERCHECK", font=("Impact", 40), text_color="#d35400")
        self.title_lbl.pack(pady=20)

        self.code_input = ctk.CTkTextbox(self, width=700, height=250, font=("Courier New", 12))
        self.code_input.pack(pady=10)
        self.code_input.insert("0.0", "import time\nprint('Testing...')\n[x**2 for x in range(10**6)]")

        self.lang_var = ctk.StringVar(value="Python")
        self.lang_sel = ctk.CTkOptionMenu(self, values=["Python", "Java"], variable=self.lang_var, fg_color="#d35400", button_color="#a04000")
        self.lang_sel.pack(pady=10)

        self.run_btn = ctk.CTkButton(self, text="EXECUTE & ANALYZE", command=self.start, font=("Arial", 14, "bold"))
        self.run_btn.pack(pady=20)

        self.res_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.res_frame.pack(pady=10, fill="x")

        self.metrics = {}
        for m in ["CPU", "GPU", "RAM", "SSD", "Time"]:
            container = ctk.CTkFrame(self.res_frame, width=120, height=80, fg_color="#2c3e50")
            container.pack(side="left", padx=10, expand=True)
            
            title = ctk.CTkLabel(container, text=m, font=("Arial", 12, "bold"))
            title.pack(pady=5)
            
            val = ctk.CTkLabel(container, text="--", font=("Arial", 14))
            val.pack(pady=5)
            self.metrics[m] = val

    def start(self):
        self.run_btn.configure(state="disabled", text="RUNNING...")
        threading.Thread(target=self.analyze, daemon=True).start()

    def analyze(self):
        code = self.code_input.get("0.0", "end").strip()
        lang = self.lang_var.get()
        res = self.engine.profile_code(lang, code)
        
        for k, v in res.items():
            self.metrics[k].configure(text=v)
        
        self.run_btn.configure(state="normal", text="EXECUTE & ANALYZE")

if __name__ == "__main__":
    app = PercheckGUI()
    app.mainloop()
