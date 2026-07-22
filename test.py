import customtkinter as ctk
import sqlite3
from datetime import datetime, timedelta
import os

# ==========================================
# 1. DATABASE NASCOSTO (OTTIMIZZATO PER MACOS)
# ==========================================
# Su Mac, i dati delle app si salvano in ~/Library/Application Support/
cartella_home_mac = os.path.expanduser('~')
cartella_appdata = os.path.join(cartella_home_mac, 'Library', 'Application Support')
cartella_app = os.path.join(cartella_appdata, 'ProjectFlow')

# Crea la cartella ProjectFlow se non esiste
if not os.path.exists(cartella_app):
    os.makedirs(cartella_app)

# Il file di salvataggio vivrà in modo invisibile nel sistema Mac
percorso_db = os.path.join(cartella_app, 'dati_studio.db')

conn = sqlite3.connect(percorso_db)
cursor = conn.cursor()

cursor.execute('''
    CREATE TABLE IF NOT EXISTS attivita (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        nome TEXT, 
        tipo TEXT,
        data_scadenza TEXT, 
        secondi_studiati INTEGER
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS impostazioni (
        chiave TEXT PRIMARY KEY, 
        valore TEXT
    )
''')
# Inserimento impostazioni di default
cursor.execute("INSERT OR IGNORE INTO impostazioni (chiave, valore) VALUES ('obiettivo_ore', '4')")
cursor.execute("INSERT OR IGNORE INTO impostazioni (chiave, valore) VALUES ('orario_reset', '00:00')")

cursor.execute('''
    CREATE TABLE IF NOT EXISTS statistiche_giornaliere (
        data TEXT PRIMARY KEY, 
        secondi INTEGER
    )
''')
conn.commit()

def ottieni_data_logica():
    cursor.execute("SELECT valore FROM impostazioni WHERE chiave = 'orario_reset'")
    risultato = cursor.fetchone()
    orario_str = risultato[0] if risultato else "00:00"
    
    try:
        ore_reset, min_reset = map(int, orario_str.split(':'))
    except:
        ore_reset, min_reset = 0, 0
        
    adesso = datetime.now()
    if adesso.hour < ore_reset or (adesso.hour == ore_reset and adesso.minute < min_reset):
        data_logica = adesso - timedelta(days=1)
    else:
        data_logica = adesso
        
    return data_logica.strftime("%d/%m/%Y")

# ==========================================
# 2. FINESTRE SECONDARIE E POPUP DI CONFERMA
# ==========================================
class FinestraCronologia(ctk.CTkToplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Cronologia")
        self.geometry("380x500")
        self.resizable(False, False)
        # Assicura che i bottoni della finestra (chiudi, riduci) in stile Mac si comportino bene
        #self.attributes("-topmost", True)

        self.lbl_titolo = ctk.CTkLabel(self, text="📊 Ultimi 30 Giorni", font=("Arial", 18, "bold"))
        self.lbl_titolo.pack(pady=(20, 10))

        self.scroll_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll_frame.pack(fill="both", expand=True, padx=15, pady=(0, 20))

        self.carica_dati()

    def carica_dati(self):
        cursor.execute("SELECT valore FROM impostazioni WHERE chiave = 'obiettivo_ore'")
        obiettivo_ore = int(cursor.fetchone()[0])

        cursor.execute("SELECT data, secondi FROM statistiche_giornaliere")
        dati_db = dict(cursor.fetchall()) 

        data_logica_str = ottieni_data_logica()
        data_logica_obj = datetime.strptime(data_logica_str, "%d/%m/%Y")
        
        date_ultimi_30 = [(data_logica_obj - timedelta(days=i)).strftime("%d/%m/%Y") for i in range(30)]

        for data_str in date_ultimi_30:
            secondi = dati_db.get(data_str, 0)
            
            frame_riga = ctk.CTkFrame(self.scroll_frame, corner_radius=8, fg_color="#1e1e1e")
            frame_riga.pack(fill="x", pady=4)

            ore = secondi // 3600
            minuti = (secondi % 3600) // 60
            if ore > 0:
                tempo_str = f"{ore}h {minuti}m"
            elif minuti > 0:
                tempo_str = f"{minuti}m"
            else:
                tempo_str = "0m"

            if secondi == 0:
                colore_testo = "#555555" 
            elif secondi >= (obiettivo_ore * 3600):
                colore_testo = "#4CAF50" 
            else:
                colore_testo = "#f59e0b" 

            testo_data = data_str
            if data_str == data_logica_str:
                testo_data = f"{data_str} (Oggi)"

            lbl_data = ctk.CTkLabel(frame_riga, text=testo_data, font=("Arial", 14), text_color="#ffffff" if secondi > 0 else "#888888")
            lbl_data.pack(side="left", padx=15, pady=12)

            lbl_tempo = ctk.CTkLabel(frame_riga, text=tempo_str, font=("Arial", 14, "bold"), text_color=colore_testo)
            lbl_tempo.pack(side="right", padx=15, pady=12)

class FinestraConferma(ctk.CTkToplevel):
    def __init__(self, master, titolo, messaggio, callback_conferma):
        super().__init__(master)
        self.title(titolo)
        self.geometry("350x180")
        self.resizable(False, False)
        self.attributes("-topmost", True)

        self.lbl_msg = ctk.CTkLabel(self, text=messaggio, font=("Arial", 14), wraplength=300)
        self.lbl_msg.pack(pady=(25, 20))

        frame_btn = ctk.CTkFrame(self, fg_color="transparent")
        frame_btn.pack(fill="x", padx=20)

        btn_annulla = ctk.CTkButton(frame_btn, text="Annulla", width=120, fg_color="#333333", hover_color="#444444", font=("Arial", 13, "bold"), command=self.destroy)
        btn_annulla.pack(side="left", padx=10)

        btn_conferma = ctk.CTkButton(frame_btn, text="Conferma", width=120, fg_color="#ef4444", hover_color="#dc2626", font=("Arial", 13, "bold"), command=lambda: [callback_conferma(), self.destroy()])
        btn_conferma.pack(side="right", padx=10)

class FinestraAggiungi(ctk.CTkToplevel):
    def __init__(self, master, callback_aggiorna):
        super().__init__(master)
        self.title("Nuova Attività")
        self.geometry("350x350")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.callback_aggiorna = callback_aggiorna
        
        self.lbl_titolo = ctk.CTkLabel(self, text="Crea nuova attività", font=("Arial", 18, "bold"))
        self.lbl_titolo.pack(pady=(20, 15))
        
        self.lbl_tipo = ctk.CTkLabel(self, text="Tipo di attività:", font=("Arial", 12))
        self.lbl_tipo.pack(anchor="w", padx=30)
        self.combo_tipo = ctk.CTkOptionMenu(self, values=["🎓 Esame", "💼 Progetto"], fg_color="#3b82f6")
        self.combo_tipo.pack(fill="x", padx=30, pady=(0, 15))
        
        self.lbl_nome = ctk.CTkLabel(self, text="Nome (es. Analisi II, Sito Web):", font=("Arial", 12))
        self.lbl_nome.pack(anchor="w", padx=30)
        self.entry_nome = ctk.CTkEntry(self, placeholder_text="Inserisci nome...")
        self.entry_nome.pack(fill="x", padx=30, pady=(0, 15))
        
        self.lbl_data = ctk.CTkLabel(self, text="Data / Scadenza (GG/MM/AAAA):", font=("Arial", 12))
        self.lbl_data.pack(anchor="w", padx=30)
        self.entry_data = ctk.CTkEntry(self, placeholder_text="Es: 15/07/2026")
        self.entry_data.pack(fill="x", padx=30, pady=(0, 20))
        
        self.btn_salva = ctk.CTkButton(self, text="💾 Salva Attività", font=("Arial", 14, "bold"), fg_color="#4CAF50", hover_color="#45a049", command=self.salva_dati)
        self.btn_salva.pack(fill="x", padx=30, pady=5)

    def salva_dati(self):
        tipo = self.combo_tipo.get()
        nome = self.entry_nome.get()
        data = self.entry_data.get()
        if nome and data:
            cursor.execute("INSERT INTO attivita (nome, tipo, data_scadenza, secondi_studiati) VALUES (?, ?, ?, ?)", (nome, tipo, data, 0))
            conn.commit()
            self.callback_aggiorna()
            self.destroy()

class FinestraModifica(ctk.CTkToplevel):
    def __init__(self, master, a_id, nome_attuale, data_attuale, callback_aggiorna):
        super().__init__(master)
        self.title("Modifica Attività")
        self.geometry("350x280")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.callback_aggiorna = callback_aggiorna
        self.a_id = a_id
        
        self.lbl_titolo = ctk.CTkLabel(self, text="Modifica attività", font=("Arial", 18, "bold"))
        self.lbl_titolo.pack(pady=(20, 15))
        
        self.lbl_nome = ctk.CTkLabel(self, text="Nome:", font=("Arial", 12))
        self.lbl_nome.pack(anchor="w", padx=30)
        self.entry_nome = ctk.CTkEntry(self)
        self.entry_nome.insert(0, nome_attuale)
        self.entry_nome.pack(fill="x", padx=30, pady=(0, 15))
        
        self.lbl_data = ctk.CTkLabel(self, text="Data di scadenza (GG/MM/AAAA):", font=("Arial", 12))
        self.lbl_data.pack(anchor="w", padx=30)
        self.entry_data = ctk.CTkEntry(self)
        self.entry_data.insert(0, data_attuale)
        self.entry_data.pack(fill="x", padx=30, pady=(0, 20))
        
        self.btn_salva = ctk.CTkButton(self, text="💾 Aggiorna", font=("Arial", 14, "bold"), fg_color="#3b82f6", hover_color="#2563eb", command=self.aggiorna_dati)
        self.btn_salva.pack(fill="x", padx=30, pady=5)

    def aggiorna_dati(self):
        nome = self.entry_nome.get()
        data = self.entry_data.get()
        if nome and data:
            cursor.execute("UPDATE attivita SET nome = ?, data_scadenza = ? WHERE id = ?", (nome, data, self.a_id))
            conn.commit()
            self.callback_aggiorna()
            self.destroy()

# ==========================================
# 3. FINESTRA DEL TIMER (Pomodoro Auto-Run)
# ==========================================
class FinestraTimer(ctk.CTkToplevel):
    def __init__(self, master, a_id, nome, callback_aggiorna):
        super().__init__(master)
        self.title(f"Sessione: {nome}")
        self.geometry("340x380") 
        self.resizable(False, False)
        self.attributes("-topmost", True) 
        
        self.a_id = a_id
        self.callback_aggiorna = callback_aggiorna
        self.in_corso = False
        self.modalita = "cronometro"
        self.fase_pomodoro = "studio"
        self.secondi_sessione = 0     
        self.secondi_rimanenti = 0    
        
        self.lbl_titolo = ctk.CTkLabel(self, text=nome, font=("Arial", 16, "bold"))
        self.lbl_titolo.pack(pady=(15, 5))

        self.seg_modalita = ctk.CTkSegmentedButton(self, values=["Cronometro", "Pomodoro"], command=self.cambia_modalita)
        self.seg_modalita.set("Cronometro")
        self.seg_modalita.pack(pady=10)

        self.frame_impostazioni = ctk.CTkFrame(self, fg_color="transparent")
        self.lbl_studio = ctk.CTkLabel(self.frame_impostazioni, text="Studio (min):", font=("Arial", 12))
        self.lbl_studio.grid(row=0, column=0, padx=5)
        self.entry_studio = ctk.CTkEntry(self.frame_impostazioni, width=50)
        self.entry_studio.insert(0, "25")
        self.entry_studio.grid(row=0, column=1, padx=5)
        self.entry_studio.bind("<KeyRelease>", self.aggiorna_testo_da_input)

        self.lbl_pausa = ctk.CTkLabel(self.frame_impostazioni, text="Pausa (min):", font=("Arial", 12))
        self.lbl_pausa.grid(row=0, column=2, padx=5)
        self.entry_pausa = ctk.CTkEntry(self.frame_impostazioni, width=50)
        self.entry_pausa.insert(0, "5")
        self.entry_pausa.grid(row=0, column=3, padx=5)
        self.entry_pausa.bind("<KeyRelease>", self.aggiorna_testo_da_input)
        
        self.lbl_stato_pomodoro = ctk.CTkLabel(self, text="", font=("Arial", 14, "italic"))
        self.lbl_stato_pomodoro.pack(pady=5)
        
        self.lbl_orologio = ctk.CTkLabel(self, text="00:00:00", font=("Arial", 38, "bold"), text_color="#4CAF50")
        self.lbl_orologio.pack(pady=0)
        
        self.btn_avvia = ctk.CTkButton(self, text="▶ Avvia", fg_color="#3b82f6", font=("Arial", 14, "bold"), command=self.toggle_timer)
        self.btn_avvia.pack(pady=15)
        
        self.btn_salva = ctk.CTkButton(self, text="💾 Salva e Chiudi", fg_color="transparent", border_width=1, border_color="#ef4444", text_color="#ef4444", hover_color="#3b1313", command=self.salva_e_chiudi)
        self.btn_salva.pack(pady=5)
        
        self.protocol("WM_DELETE_WINDOW", self.salva_e_chiudi)

    def get_minuti_studio(self):
        try: return int(self.entry_studio.get())
        except ValueError: return 25

    def get_minuti_pausa(self):
        try: return int(self.entry_pausa.get())
        except ValueError: return 5

    def aggiorna_testo_da_input(self, event=None):
        if not self.in_corso and self.modalita == "pomodoro":
            if self.fase_pomodoro == "studio":
                m = self.get_minuti_studio()
                self.secondi_rimanenti = m * 60
                self.lbl_orologio.configure(text=f"{m:02d}:00")
            else:
                m = self.get_minuti_pausa()
                self.secondi_rimanenti = m * 60
                self.lbl_orologio.configure(text=f"{m:02d}:00")

    def cambia_modalita(self, valore):
        self.in_corso = False
        self.btn_avvia.configure(text="▶ Avvia", fg_color="#3b82f6")
        if valore == "Pomodoro":
            self.modalita = "pomodoro"
            self.fase_pomodoro = "studio"
            self.frame_impostazioni.pack(pady=5, after=self.seg_modalita)
            self.lbl_stato_pomodoro.configure(text="Fase: Studio 📚", text_color="#3b82f6")
            self.lbl_orologio.configure(text_color="#3b82f6")
            self.aggiorna_testo_da_input()
        else:
            self.modalita = "cronometro"
            self.frame_impostazioni.pack_forget()
            self.lbl_stato_pomodoro.configure(text="")
            self.lbl_orologio.configure(text_color="#4CAF50")
            ore = self.secondi_sessione // 3600
            minuti = (self.secondi_sessione % 3600) // 60
            secondi = self.secondi_sessione % 60
            self.lbl_orologio.configure(text=f"{ore:02d}:{minuti:02d}:{secondi:02d}")

    def toggle_timer(self):
        if not self.in_corso:
            self.in_corso = True
            self.btn_avvia.configure(text="⏸ Pausa Manuale", fg_color="#f59e0b")
            if self.modalita == "pomodoro":
                self.entry_studio.configure(state="disabled")
                self.entry_pausa.configure(state="disabled")
            self.aggiorna_orologio()
        else:
            self.in_corso = False
            self.btn_avvia.configure(text="▶ Riprendi", fg_color="#3b82f6")
            if self.modalita == "pomodoro":
                self.entry_studio.configure(state="normal")
                self.entry_pausa.configure(state="normal")

    def mostra_notifica(self, messaggio):
        # NOTIFICA SONORA NATIVA PER MACOS
        try:
            # Riproduce il classico suono di notifica Apple senza bloccare l'app
            os.system("afplay /System/Library/Sounds/Glass.aiff &")
        except:
            self.bell()
            
        notif = ctk.CTkToplevel(self)
        notif.title("⏰ Pomodoro")
        notif.geometry("300x120")
        notif.attributes("-topmost", True)
        lbl = ctk.CTkLabel(notif, text=messaggio, font=("Arial", 16, "bold"), wraplength=250)
        lbl.pack(expand=True, pady=15)
        btn_ok = ctk.CTkButton(notif, text="Ho capito", fg_color="#4CAF50", command=notif.destroy)
        btn_ok.pack(pady=5)
        notif.after(6000, notif.destroy)

    def aggiorna_orologio(self):
        if not self.in_corso: return

        if self.modalita == "cronometro":
            self.secondi_sessione += 1
            ore = self.secondi_sessione // 3600
            minuti = (self.secondi_sessione % 3600) // 60
            secondi = self.secondi_sessione % 60
            self.lbl_orologio.configure(text=f"{ore:02d}:{minuti:02d}:{secondi:02d}")
            self.after(1000, self.aggiorna_orologio)
            
        elif self.modalita == "pomodoro":
            self.secondi_rimanenti -= 1
            minuti = self.secondi_rimanenti // 60
            secondi = self.secondi_rimanenti % 60
            self.lbl_orologio.configure(text=f"{minuti:02d}:{secondi:02d}")
            
            if self.secondi_rimanenti <= 0:
                if self.fase_pomodoro == "studio":
                    self.secondi_sessione += (self.get_minuti_studio() * 60)
                    self.salva_su_db()
                    self.fase_pomodoro = "pausa"
                    self.secondi_rimanenti = self.get_minuti_pausa() * 60
                    self.lbl_stato_pomodoro.configure(text="Fase: Pausa ☕", text_color="#f59e0b")
                    self.lbl_orologio.configure(text=f"{self.get_minuti_pausa():02d}:00", text_color="#f59e0b")
                    self.mostra_notifica("Ottimo lavoro! 📚\nFase di studio terminata. Inizia la pausa!")
                else:
                    self.fase_pomodoro = "studio"
                    self.secondi_rimanenti = self.get_minuti_studio() * 60
                    self.lbl_stato_pomodoro.configure(text="Fase: Studio 📚", text_color="#3b82f6")
                    self.lbl_orologio.configure(text=f"{self.get_minuti_studio():02d}:00", text_color="#3b82f6")
                    self.mostra_notifica("Pausa finita ☕\nPreparati e ricomincia a studiare!")
                
                self.after(1000, self.aggiorna_orologio)
            else:
                self.after(1000, self.aggiorna_orologio)

    def salva_su_db(self):
        tempo_da_salvare = self.secondi_sessione
        if self.in_corso and self.modalita == "pomodoro" and self.fase_pomodoro == "studio":
            tempo_totale = self.get_minuti_studio() * 60
            tempo_fatto_parziale = tempo_totale - self.secondi_rimanenti
            tempo_da_salvare += tempo_fatto_parziale
            self.secondi_rimanenti = tempo_totale 
            
        if tempo_da_salvare > 0:
            cursor.execute("UPDATE attivita SET secondi_studiati = secondi_studiati + ? WHERE id = ?", (tempo_da_salvare, self.a_id))
            data_logica_str = ottieni_data_logica()
            cursor.execute("INSERT OR IGNORE INTO statistiche_giornaliere (data, secondi) VALUES (?, 0)", (data_logica_str,))
            cursor.execute("UPDATE statistiche_giornaliere SET secondi = secondi + ? WHERE data = ?", (tempo_da_salvare, data_logica_str))
            conn.commit()
            self.secondi_sessione = 0 

    def salva_e_chiudi(self):
        if self.in_corso and self.modalita == "pomodoro" and self.fase_pomodoro == "studio":
            tempo_totale = self.get_minuti_studio() * 60
            tempo_fatto_parziale = tempo_totale - self.secondi_rimanenti
            self.secondi_sessione += tempo_fatto_parziale

        self.in_corso = False 
        self.salva_su_db()
        self.callback_aggiorna()
        self.destroy()

# ==========================================
# 4. INTERFACCIA PRINCIPALE (ProjectFlow)
# ==========================================
class ProjectFlowApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("ProjectFlow")
        self.geometry("1000x650") 
        ctk.set_appearance_mode("dark")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=0)

        # --- SIDEBAR ---
        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")

        self.logo = ctk.CTkLabel(self.sidebar, text="ProjectFlow", font=("Arial", 26, "bold"), text_color="#ffffff")
        self.logo.grid(row=0, column=0, padx=20, pady=(30, 30))

        self.btn_nuovo = ctk.CTkButton(self.sidebar, text="+ Nuovo", font=("Arial", 14, "bold"), command=self.apri_finestra_aggiungi)
        self.btn_nuovo.grid(row=1, column=0, padx=20, pady=10)

        self.btn_cronologia = ctk.CTkButton(self.sidebar, text="📊 Cronologia", font=("Arial", 14, "bold"), fg_color="transparent", border_width=1, border_color="#555555", hover_color="#333333", command=self.apri_cronologia)
        self.btn_cronologia.grid(row=2, column=0, padx=20, pady=10)

        # --- DASHBOARD ---
        self.dashboard = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.dashboard.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)

        # --- FOOTER ---
        self.footer = ctk.CTkFrame(self, height=45, fg_color="#1a1a1a", corner_radius=0)
        self.footer.grid(row=1, column=1, sticky="ew")
        self.footer.grid_columnconfigure(4, weight=1) 
        
        self.lbl_obiettivo = ctk.CTkLabel(self.footer, text="Caricamento...", font=("Arial", 13, "bold"), text_color="#4CAF50")
        self.lbl_obiettivo.grid(row=0, column=0, padx=20, pady=10, sticky="w")
        
        self.btn_modifica_ob = ctk.CTkButton(self.footer, text="⚙️ Obiettivo", width=80, height=25, fg_color="transparent", border_width=1, border_color="#555", command=self.modifica_obiettivo)
        self.btn_modifica_ob.grid(row=0, column=1, padx=5, sticky="w")
        
        self.btn_modifica_reset = ctk.CTkButton(self.footer, text="⏰ Reset: 00:00", width=80, height=25, fg_color="transparent", border_width=1, border_color="#555", command=self.modifica_reset)
        self.btn_modifica_reset.grid(row=0, column=2, padx=5, sticky="w")
        
        self.btn_azzera_oggi = ctk.CTkButton(self.footer, text="🔄 Azzera Oggi", width=80, height=25, fg_color="transparent", border_width=1, border_color="#ef4444", text_color="#ef4444", hover_color="#3b1313", command=self.chiedi_conferma_azzeramento)
        self.btn_azzera_oggi.grid(row=0, column=3, padx=5, sticky="w")

        self.lbl_meme = ctk.CTkLabel(self.footer, text="Ti amo Chiari da Jaco ❤️", font=("Arial", 11, "italic"), text_color="#555555")
        self.lbl_meme.grid(row=0, column=4, padx=20, pady=10, sticky="e")

        self.aggiorna_dashboard()

    def modifica_obiettivo(self):
        dialogo = ctk.CTkInputDialog(text="Quante ore vuoi studiare/lavorare al giorno?", title="Obiettivo Giornaliero")
        valore = dialogo.get_input()
        if valore and valore.isdigit():
            cursor.execute("UPDATE impostazioni SET valore = ? WHERE chiave = 'obiettivo_ore'", (valore,))
            conn.commit()
            self.aggiorna_dashboard()

    def modifica_reset(self):
        dialogo = ctk.CTkInputDialog(text="A che ora finisce la tua giornata?\n(Formato HH:MM, es. 04:00)", title="Orario di Reset")
        valore = dialogo.get_input()
        if valore and ":" in valore:
            cursor.execute("UPDATE impostazioni SET valore = ? WHERE chiave = 'orario_reset'", (valore,))
            conn.commit()
            self.aggiorna_dashboard()

    def chiedi_conferma_azzeramento(self):
        FinestraConferma(self, "Azzera Statistiche", "Sei sicuro di voler azzerare il tempo totale accumulato nella giornata di oggi?\n\n(I tempi salvati nei singoli progetti rimarranno intatti, si resetta solo la barra giornaliera).", self.azzera_tempo_giornaliero)

    def azzera_tempo_giornaliero(self):
        data_logica_str = ottieni_data_logica()
        cursor.execute("UPDATE statistiche_giornaliere SET secondi = 0 WHERE data = ?", (data_logica_str,))
        conn.commit()
        self.aggiorna_dashboard()

    def formatta_tempo(self, secondi_totali):
        if secondi_totali == 0:
            return "0 minuti"
        ore = secondi_totali // 3600
        minuti = (secondi_totali % 3600) // 60
        if ore > 0:
            return f"{ore}h {minuti}m"
        else:
            return f"{minuti} minuti"

    def elimina_attivita(self, a_id):
        cursor.execute("DELETE FROM attivita WHERE id = ?", (a_id,))
        conn.commit()
        self.aggiorna_dashboard()

    def aggiorna_dashboard(self):
        for widget in self.dashboard.winfo_children():
            widget.destroy()

        cursor.execute("SELECT valore FROM impostazioni WHERE chiave = 'obiettivo_ore'")
        obiettivo_ore = int(cursor.fetchone()[0])
        
        cursor.execute("SELECT valore FROM impostazioni WHERE chiave = 'orario_reset'")
        orario_reset = cursor.fetchone()[0]
        self.btn_modifica_reset.configure(text=f"⏰ Reset: {orario_reset}")
        
        data_logica_str = ottieni_data_logica()
        cursor.execute("SELECT secondi FROM statistiche_giornaliere WHERE data = ?", (data_logica_str,))
        risultato_oggi = cursor.fetchone()
        secondi_fatti_oggi = risultato_oggi[0] if risultato_oggi else 0
        
        tempo_fatto_str = self.formatta_tempo(secondi_fatti_oggi)
        colore_ob = "#4CAF50" if (secondi_fatti_oggi >= obiettivo_ore * 3600) else "#f59e0b"
        self.lbl_obiettivo.configure(text=f"🎯 Obiettivo: {obiettivo_ore}h | Oggi: {tempo_fatto_str}", text_color=colore_ob)

        cursor.execute("SELECT id, nome, tipo, data_scadenza, secondi_studiati FROM attivita")
        attivita_list = cursor.fetchall()

        if not attivita_list:
            lbl_vuoto = ctk.CTkLabel(self.dashboard, text="Il tuo ProjectFlow è vuoto.\nClicca su '+ Nuovo' per iniziare.", text_color="gray", font=("Arial", 14))
            lbl_vuoto.pack(pady=50)
            return

        oggi = datetime.now().date()

        for attivita in attivita_list:
            a_id, nome, tipo, data_str, secondi = attivita
            
            giorni_rimanenti = ""
            colore_data = "gray"
            try:
                data_obj = datetime.strptime(data_str, "%d/%m/%Y").date()
                differenza = (data_obj - oggi).days
                if differenza < 0:
                    giorni_rimanenti = "(Scaduto)"
                    colore_data = "#ef4444"
                elif differenza == 0:
                    giorni_rimanenti = "(Oggi!)"
                    colore_data = "#f59e0b"
                else:
                    giorni_rimanenti = f"(Mancano {differenza} giorni)"
                    colore_data = "#4CAF50" if differenza > 5 else "#f59e0b"
            except ValueError:
                giorni_rimanenti = "(Formato data errato)"

            frame = ctk.CTkFrame(self.dashboard, corner_radius=12, fg_color="#1e1e1e")
            frame.pack(fill="x", pady=10, padx=10, ipady=12)

            frame_info = ctk.CTkFrame(frame, fg_color="transparent")
            frame_info.pack(side="left", padx=20, fill="both", expand=True)
            
            titolo_testo = f"{tipo} | {nome}"
            titolo = ctk.CTkLabel(frame_info, text=titolo_testo, font=("Arial", 18, "bold"))
            titolo.pack(anchor="w", pady=(10, 0))

            info_data = ctk.CTkLabel(frame_info, text=f"📅 Scadenza: {data_str} {giorni_rimanenti}", font=("Arial", 14), text_color=colore_data)
            info_data.pack(anchor="w", pady=(2, 8))

            tempo_str = self.formatta_tempo(secondi)
            lbl_stats = ctk.CTkLabel(frame_info, text=f"⏱ Tempo dedicato in totale: {tempo_str}", font=("Arial", 14), text_color="#3b82f6")
            lbl_stats.pack(anchor="w", pady=(0, 10))

            frame_bottoni = ctk.CTkFrame(frame, fg_color="transparent")
            frame_bottoni.pack(side="right", padx=15, pady=0)

            btn_timer = ctk.CTkButton(frame_bottoni, text="▶ Inizia", width=90, height=35, fg_color="#4CAF50", hover_color="#45a049", font=("Arial", 13, "bold"),
                                         command=lambda id=a_id, n=nome: self.apri_timer(id, n))
            btn_timer.grid(row=0, column=0, padx=5, sticky="ew")
            
            btn_modifica = ctk.CTkButton(frame_bottoni, text="✎ Modifica", width=90, height=35, fg_color="#2c2c2c", text_color="#e0e0e0", hover_color="#404040", font=("Arial", 13, "bold"),
                                         command=lambda id=a_id, n=nome, d=data_str: self.apri_finestra_modifica(id, n, d))
            btn_modifica.grid(row=0, column=1, padx=5, sticky="ew")

            btn_elimina = ctk.CTkButton(frame_bottoni, text="✕ Elimina", width=90, height=35, fg_color="transparent", border_width=1, border_color="#ef4444", text_color="#ef4444", hover_color="#3b1313", font=("Arial", 13, "bold"),
                                         command=lambda id=a_id: self.chiedi_conferma_elimina(id, nome))
            btn_elimina.grid(row=0, column=2, padx=5, sticky="ew")

    def chiedi_conferma_elimina(self, a_id, nome):
        FinestraConferma(self, "Elimina Attività", f"Sei sicuro di voler eliminare definitivamente '{nome}'?\n\nQuesta azione non può essere annullata.", lambda id=a_id: self.elimina_attivita(id))

    def apri_finestra_aggiungi(self):
        FinestraAggiungi(self, self.aggiorna_dashboard)
        
    def apri_finestra_modifica(self, a_id, nome, data):
        FinestraModifica(self, a_id, nome, data, self.aggiorna_dashboard)

    def apri_timer(self, a_id, nome):
        FinestraTimer(self, a_id, nome, self.aggiorna_dashboard)

    def apri_cronologia(self):
        FinestraCronologia(self)

if __name__ == "__main__":
    app = ProjectFlowApp()
    app.mainloop()
