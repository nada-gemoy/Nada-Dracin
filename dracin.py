import tkinter as tk
from tkinter import messagebox, filedialog
from PIL import Image, ImageTk
import sqlite3
import os
import time
import threading
import shutil 

# ---------------- Konfigurasi & Database setup ----------------
DB_FILE = "film_princess.db"
POSTER_DIR = "assets/posters"
os.makedirs(POSTER_DIR, exist_ok=True)

# Fungsi untuk membuat tabel database
def setup_database():
    """Menginisialisasi tabel film di database SQLite."""
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS film (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                judul TEXT NOT NULL,
                genre TEXT,
                episode TEXT,
                rating TEXT,
                tahun TEXT,
                poster TEXT
            )
            """)
            conn.commit()
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"Gagal menghubungkan atau membuat tabel database: {e}")

# ---------------- Style / Theme ----------------
BG_MAIN = "#fff0f6"      # pastel pink background
BG_FRAME = "#ffffff"     # white panels
BTN_MAIN = "#ff99cc"      # button base
BTN_HOVER = "#ff66b2"     # hover color
TEXT_MAIN = "#c2185b"     # main text pink
ACCENT = "#ffcce6"

FONT_TITLE = ("Comic Sans MS", 22, "bold")
FONT_NORMAL = ("Comic Sans MS", 10)
FONT_BUTTON = ("Comic Sans MS", 11, "bold")

# ---------------- Tk root & FULL SCREEN ----------------
root = tk.Tk()
root.title("Princess Dracin Movie App 👑🌸")
root.attributes('-fullscreen', True) # <<< AKTIFKAN FULL SCREEN

def toggle_fullscreen(event=None):
    """Fungsi untuk keluar dari mode Full Screen dengan tombol ESC."""
    if root.attributes('-fullscreen'):
        root.attributes('-fullscreen', False)
        # Kembali ke ukuran jendela default
        root.geometry("950x560") 
    else:
        root.attributes('-fullscreen', True)
        
root.bind('<Escape>', toggle_fullscreen)

root.configure(bg=BG_MAIN)
setup_database()

# ---------------- Global Variables & References ----------------
# Variabel global untuk widgets utama
listbox = None
preview_label = None
poster_large_label = None
displayed_ids = []
entries = []
entry_judul, entry_genre, entry_episode, entry_rating, entry_tahun, entry_poster = [None] * 6
btn_add = None
search_status_lbl = None
entry_search = None

# Referensi gambar untuk mencegah garbage collection
preview_img_ref = {"img": None} 
poster_img_ref = {"img": None} 

# ---------------- Utility: Database Functions ----------------
# Menggunakan 'with' statement untuk koneksi database yang aman

def insert_film_db(judul, genre, episode, rating, tahun, poster):
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO film (judul, genre, episode, rating, tahun, poster) VALUES (?, ?, ?, ?, ?, ?)",
                            (judul, genre, episode, rating, tahun, poster))
            conn.commit()
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"Gagal menambahkan film: {e}")

def fetch_all_films_db():
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, judul, genre, episode, rating, tahun, poster FROM film ORDER BY id DESC")
            return cursor.fetchall()
    except sqlite3.Error:
        return []

def fetch_films_by_keyword_db(keyword):
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            kw = f"%{keyword}%"
            cursor.execute("SELECT id, judul, genre, episode, rating, tahun, poster FROM film WHERE judul LIKE ? ORDER BY id DESC", (kw,))
            return cursor.fetchall()
    except sqlite3.Error:
        return []

def fetch_poster_by_id_db(film_id):
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT poster FROM film WHERE id=?", (film_id,))
            row = cursor.fetchone()
            return row[0] if row else None
    except sqlite3.Error:
        return None

def fetch_film_by_id_db(film_id):
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT judul, genre, episode, rating, tahun, poster FROM film WHERE id=?", (film_id,))
            return cursor.fetchone()
    except sqlite3.Error:
        return None

def delete_film_db(film_id):
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM film WHERE id=?", (film_id,))
            conn.commit()
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"Gagal menghapus film: {e}")

def update_film_db(film_id, judul, genre, episode, rating, tahun, poster):
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE film SET judul=?, genre=?, episode=?, rating=?, tahun=?, poster=? WHERE id=?",
                            (judul, genre, episode, rating, tahun, poster, film_id))
            conn.commit()
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"Gagal mengupdate film: {e}")


# ---------------- Fungsi Tampilan dan Interaksi ----------------
def preview_image(path):
    global preview_label, preview_img_ref
    try:
        if path and os.path.exists(path):
            img = Image.open(path)
            img.thumbnail((120,160)) # Ukuran kecil untuk preview (tetap)
            img_tk = ImageTk.PhotoImage(img)
            preview_img_ref["img"] = img_tk
            preview_label.config(image=img_tk, text="")
        else:
            preview_label.config(image="", text="No\nPoster", font=("Arial",10), fg="#7a0036")
    except Exception:
        preview_label.config(image="", text="Invalid\nImage", font=("Arial",10), fg="#7a0036")

def pilih_gambar_local():
    path = filedialog.askopenfilename(title="Pilih Poster", filetypes=[("Image files","*.jpg *.jpeg *.png")])
    if path:
        entry_poster.delete(0, tk.END)
        entry_poster.insert(0, path)
        preview_image(path)

def refresh_list(keyword=""):
    global displayed_ids, listbox, poster_large_label, search_status_lbl
    listbox.delete(0, tk.END)
    displayed_ids = []
    
    rows = fetch_all_films_db() if not keyword else fetch_films_by_keyword_db(keyword)
    
    if keyword:
        search_status_lbl.config(text=f"Menampilkan hasil untuk: '{keyword}' ✨", fg="#c2185b")
    else:
        search_status_lbl.config(text="Menampilkan semua film 🌟", fg="#888888")

    if not rows:
        listbox.insert(tk.END, "Belum ada film yang tersimpan.")
        poster_large_label.config(image="", text="")
        return
        
    for r in rows:
        fid, judul, genre, episode, rating, tahun, poster = r
        listbox.insert(tk.END, f"{judul} | {genre} | {episode} eps | Rating {rating} | {tahun}")
        displayed_ids.append(fid)

def on_select_show_poster(evt):
    global poster_large_label, poster_img_ref
    sel = listbox.curselection()
    if not sel or not displayed_ids: 
        poster_large_label.config(image="", text="")
        return
    
    idx = sel[0]
    if idx >= len(displayed_ids):
        poster_large_label.config(image="", text="")
        return
        
    film_id = displayed_ids[idx]
    poster_path = fetch_poster_by_id_db(film_id)
    
    if poster_path and os.path.exists(poster_path):
        try:
            img = Image.open(poster_path)
            # Ukuran thumbnail poster 200x270
            img.thumbnail((200, 270)) 
            img_tk = ImageTk.PhotoImage(img)
            poster_img_ref["img"] = img_tk
            poster_large_label.config(image=img_tk, text="")
        except Exception:
            poster_large_label.config(image="", text="Gagal muat poster")
    else:
        poster_large_label.config(image="", text="(No Poster / File Hilang)")

def add_film_action_inner():
    global entries, btn_add
    judul = entry_judul.get().strip()
    genre = entry_genre.get().strip()
    episode = entry_episode.get().strip()
    rating = entry_rating.get().strip()
    tahun = entry_tahun.get().strip()
    poster = entry_poster.get().strip()

    if not (judul and genre and episode and rating and tahun):
        messagebox.showwarning("Incomplete", "Isi semua data (kecuali poster bisa kosong).")
        return
    
    poster_to_save = ""
    if poster and os.path.exists(poster) and shutil:
        try:
            filename = str(int(time.time())) + "_" + os.path.basename(poster)
            dest_path = os.path.join(POSTER_DIR, filename)
            shutil.copy2(poster, dest_path) 
            poster_to_save = dest_path 
        except Exception:
            poster_to_save = poster 

    insert_film_db(judul, genre, episode, rating, tahun, poster_to_save)

    for e in entries:
        e.delete(0, tk.END)
    preview_image(None) 
    refresh_list()
    messagebox.showinfo("Sukses", f"Film '{judul}' berhasil ditambahkan 💖")

def delete_selected():
    sel = listbox.curselection()
    if not sel or not displayed_ids:
        messagebox.showwarning("Peringatan", "Pilih film dulu!")
        return
    idx = sel[0]
    film_id = displayed_ids[idx]
    film_title = listbox.get(idx).split(" | ")[0]
    
    if messagebox.askyesno("Hapus", f"Yakin ingin menghapus film '{film_title}' ini?"):
        # Ambil path poster untuk dihapus
        poster_path = fetch_poster_by_id_db(film_id)
        
        # Hapus data dari DB
        delete_film_db(film_id)
        
        # Hapus file poster jika ada dan ada di POSTER_DIR
        if poster_path and os.path.exists(poster_path) and POSTER_DIR in poster_path:
             try:
                os.remove(poster_path)
             except Exception as e:
                 print(f"Gagal menghapus file poster: {e}")
                 
        refresh_list()
        poster_large_label.config(image="", text="")

def edit_selected():
    global btn_add, entries
    sel = listbox.curselection()
    if not sel or not displayed_ids:
        messagebox.showwarning("Peringatan", "Pilih film dulu!")
        return
    idx = sel[0]
    film_id = displayed_ids[idx]
    
    row = fetch_film_by_id_db(film_id)
    if not row:
        messagebox.showerror("Error", "Data tidak ditemukan.")
        return
    
    old_poster_path = row[5]

    entry_judul.delete(0, tk.END); entry_judul.insert(0, row[0])
    entry_genre.delete(0, tk.END); entry_genre.insert(0, row[1])
    entry_episode.delete(0, tk.END); entry_episode.insert(0, row[2])
    entry_rating.delete(0, tk.END); entry_rating.insert(0, row[3])
    entry_tahun.delete(0, tk.END); entry_tahun.insert(0, row[4])
    entry_poster.delete(0, tk.END); entry_poster.insert(0, row[5] or "")
    preview_image(row[5] or "")

    def save_edit():
        new_judul = entry_judul.get().strip()
        new_genre = entry_genre.get().strip()
        new_episode = entry_episode.get().strip()
        new_rating = entry_rating.get().strip()
        new_tahun = entry_tahun.get().strip()
        new_poster = entry_poster.get().strip()
        
        if not (new_judul and new_genre and new_episode and new_rating and new_tahun):
            messagebox.showwarning("Incomplete", "Isi semua field.")
            return
            
        poster_to_save = new_poster
        is_new_poster_file = False
        
        # Cek apakah poster baru berbeda dengan poster lama dan file ada
        if new_poster and os.path.exists(new_poster) and new_poster != old_poster_path:
              try:
                filename = str(int(time.time())) + "_" + os.path.basename(new_poster)
                dest_path = os.path.join(POSTER_DIR, filename)
                shutil.copy2(new_poster, dest_path) 
                poster_to_save = dest_path
                is_new_poster_file = True
              except Exception:
                poster_to_save = new_poster # Simpan path asli jika gagal copy
                is_new_poster_file = False
        elif not new_poster:
            poster_to_save = ""
        else: # Jika poster path sama, gunakan yang lama
            poster_to_save = old_poster_path
        
        # Hapus poster lama jika poster baru berhasil di-copy DAN poster lama ada di POSTER_DIR
        if is_new_poster_file and old_poster_path and os.path.exists(old_poster_path) and POSTER_DIR in old_poster_path:
            try:
                os.remove(old_poster_path)
            except Exception as e:
                print(f"Gagal menghapus file poster lama: {e}")
        
        update_film_db(film_id, new_judul, new_genre, new_episode, new_rating, new_tahun, poster_to_save)
        messagebox.showinfo("Sukses", f"Data '{new_judul}' berhasil diupdate. ✨")
        
        btn_add.config(text="Tambah Film 💖", command=add_film_action_inner)
        for e in entries: e.delete(0, tk.END)
        preview_image(None)
        refresh_list()
    
    btn_add.config(text="Simpan Perubahan ✨", command=save_edit)


def start_app():
    global listbox, preview_label, poster_large_label, entries
    global entry_judul, entry_genre, entry_episode, entry_rating, entry_tahun, entry_poster
    global btn_add, search_status_lbl, entry_search
    
    # --- PUSAT LAYOUT (Menggunakan Place untuk Full Screen) ---
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    
    # Ukuran container utama 
    MAIN_W, MAIN_H = 950, 580 
    MAIN_X = (screen_width - MAIN_W) // 2
    MAIN_Y = (screen_height - MAIN_H) // 2
    
    # Frame Utama untuk menampung semua frame agar berada di tengah layar penuh
    main_container = tk.Frame(root, bg=BG_MAIN, width=MAIN_W, height=MAIN_H)
    main_container.place(x=MAIN_X, y=MAIN_Y)
    
    # --- Try to load background image ---
    bg_img = None
    try:
        bg_path = os.path.join("assets", "bg.png")
        if os.path.exists(bg_path):
            # Resize ke ukuran layar penuh
            tmp = Image.open(bg_path).resize((screen_width, screen_height))
            bg_img_ref = ImageTk.PhotoImage(tmp) # Jaga referensi
            bg_label = tk.Label(root, image=bg_img_ref)
            bg_label.place(x=0, y=0, relwidth=1, relheight=1)
    except Exception:
        pass


    # --- Left: form frame ---
    form_frame = tk.Frame(main_container, bg=BG_FRAME, padx=10, pady=10, highlightbackground=ACCENT, highlightthickness=2)
    form_frame.place(x=10, y=10) # Posisi di container

    tk.Label(form_frame, text="💞 Input Data Film Princess 💞", font=("Comic Sans MS", 13, "bold"),
              bg=BG_FRAME, fg=TEXT_MAIN).grid(row=0, column=0, columnspan=3, pady=6)

    labels = ["Judul", "Genre", "Episode", "Rating", "Tahun", "Poster"]
    for i, text in enumerate(labels):
        tk.Label(form_frame, text=text, font=FONT_NORMAL, bg=BG_FRAME).grid(row=i+1, column=0, sticky="w", pady=3)
        ent = tk.Entry(form_frame, width=28)
        ent.grid(row=i+1, column=1, pady=3)
        entries.append(ent)

    entry_judul, entry_genre, entry_episode, entry_rating, entry_tahun, entry_poster = entries

    # Poster preview small
    preview_label = tk.Label(form_frame, bg=BG_FRAME, bd=1, relief="sunken", width=18, height=10)
    preview_label.grid(row=1, column=2, rowspan=6, padx=8)
    preview_image(None)

    btn_choose = tk.Button(form_frame, text="Pilih Gambar 🌸", bg=BTN_MAIN, fg="white", font=FONT_BUTTON, borderwidth=0,
                            command=pilih_gambar_local)
    btn_choose.grid(row=7, column=0, pady=6)
    btn_choose.bind("<Enter>", lambda e: btn_choose.config(bg=BTN_HOVER))
    btn_choose.bind("<Leave>", lambda e: btn_choose.config(bg=BTN_MAIN))

    btn_add = tk.Button(form_frame, text="Tambah Film 💖", bg=BTN_MAIN, fg="white", font=FONT_BUTTON, borderwidth=0,
                          command=add_film_action_inner)
    btn_add.grid(row=8, column=0, columnspan=2, pady=6)
    btn_add.bind("<Enter>", lambda e: btn_add.config(bg=BTN_HOVER))
    btn_add.bind("<Leave>", lambda e: btn_add.config(bg=BTN_MAIN))

    # --- Middle: list + search ---
    list_frame = tk.Frame(main_container, bg=BG_FRAME, padx=8, pady=8, highlightbackground=ACCENT, highlightthickness=2)
    list_frame.place(x=340, y=10) # Posisikan di tengah

    tk.Label(list_frame, text="Daftar Film 💗", font=("Comic Sans MS", 12, "bold"), bg=BG_FRAME, fg=TEXT_MAIN).pack()

    search_status_lbl = tk.Label(list_frame, text="Menampilkan semua film 🌟", font=("Arial", 9, "italic"), bg=BG_FRAME, fg="#888888")
    search_status_lbl.pack()

    search_frame = tk.Frame(list_frame, bg=BG_FRAME)
    search_frame.pack(pady=6)
    entry_search = tk.Entry(search_frame, width=28)
    entry_search.pack(side="left", padx=(0,6))
    
    def on_search():
        kw = entry_search.get().strip()
        refresh_list(keyword=kw)
        
    tk.Button(search_frame, text="Cari 🔎", bg=BTN_MAIN, fg="white", font=FONT_BUTTON, borderwidth=0, command=on_search).pack(side="left")
    
    tk.Button(list_frame, text="Tampilkan Semua 🔄", bg=BTN_MAIN, fg="white", font=FONT_BUTTON, borderwidth=0,
              command=lambda: [entry_search.delete(0, tk.END), refresh_list()]).pack(pady=4)

    listbox = tk.Listbox(list_frame, width=60, height=12) 
    listbox.pack()
    listbox.bind("<<ListboxSelect>>", on_select_show_poster)

    # Hook edit/delete buttons - Posisinya disesuaikan di bawah listbox
    action_frame = tk.Frame(list_frame, bg=BG_FRAME)
    action_frame.pack(fill='x', pady=5)
    
    btn_delete = tk.Button(action_frame, text="Hapus Terpilih 🗑️", bg=BTN_MAIN, fg="white", font=FONT_BUTTON, borderwidth=0, command=delete_selected)
    btn_delete.pack(side="left", padx=5, expand=True)
    btn_delete.bind("<Enter>", lambda e: btn_delete.config(bg=BTN_HOVER))
    btn_delete.bind("<Leave>", lambda e: btn_delete.config(bg=BTN_MAIN))

    btn_edit = tk.Button(action_frame, text="Edit Terpilih ✏️", bg=BTN_MAIN, fg="white", font=FONT_BUTTON, borderwidth=0, command=edit_selected)
    btn_edit.pack(side="right", padx=5, expand=True)
    btn_edit.bind("<Enter>", lambda e: btn_edit.config(bg=BTN_HOVER))
    btn_edit.bind("<Leave>", lambda e: btn_edit.config(bg=BTN_MAIN))

    # --- Right: poster large ---
    POSTER_FRAME_W, POSTER_FRAME_H = 220, 350
    poster_frame = tk.Frame(main_container, bg=BG_FRAME, padx=6, pady=6, highlightbackground=ACCENT, highlightthickness=2, 
                            width=POSTER_FRAME_W, height=POSTER_FRAME_H)
    poster_frame.place(x=720, y=10) # Di sebelah kanan list_frame

    poster_large_label = tk.Label(poster_frame, bg=BG_FRAME, text="(Poster Akan Muncul Di Sini)", fg="#7a0036")
    poster_large_label.pack(pady=10) 

    refresh_list()

    # Place "Exit" button
    def on_exit():
        if messagebox.askokcancel("Keluar", "Yakin ingin keluar dari Princess App?\nTekan ESC untuk keluar dari layar penuh sementara."):
            root.destroy()

    # PERBAIKAN: Tombol Keluar dipindahkan ke pojok kanan bawah main_container
    EXIT_BTN_W = 120
    EXIT_BTN_H = 30
    exit_btn = tk.Button(main_container, text="Keluar ❌", bg=BTN_MAIN, fg="white", font=FONT_BUTTON, borderwidth=0, command=on_exit)
    exit_btn.place(x=MAIN_W - EXIT_BTN_W - 10, y=MAIN_H - EXIT_BTN_H - 10) 
    exit_btn.bind("<Enter>", lambda e: exit_btn.config(bg=BTN_HOVER))
    exit_btn.bind("<Leave>", lambda e: exit_btn.config(bg=BTN_MAIN))

# ---------------- Run app ----------------
start_app() 
root.mainloop()