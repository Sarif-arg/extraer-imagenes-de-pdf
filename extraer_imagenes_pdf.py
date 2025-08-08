# Extraer imágenes de un PDF usando PyMuPDF
# Uso: python extraer_imagenes_pdf.py archivo.pdf

import sys
import os
import fitz  # PyMuPDF
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog


def extraer_imagenes(pdf_path):
    pdf_dir = os.path.dirname(pdf_path)
    pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
    doc = fitz.open(pdf_path)
    img_count = 0
    for page_num in range(len(doc)):
        page = doc[page_num]
        images = page.get_images(full=True)
        for img_index, img in enumerate(images):
            xref = img[0]
            base_image = doc.extract_image(xref)
            image_bytes = base_image["image"]
            ext = base_image["ext"]
            img_count += 1
            img_name = f"{pdf_name}_{img_count:03d}.{ext}"
            img_path = os.path.join(pdf_dir, img_name)
            with open(img_path, "wb") as img_file:
                img_file.write(image_bytes)
    doc.close()
    return img_count

def exportar_paginas(pdf_path, paginas):
    pdf_dir = os.path.dirname(pdf_path)
    pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
    doc = fitz.open(pdf_path)
    total = len(doc)
    exportadas = 0
    for p in paginas:
        if 1 <= p <= total:
            page = doc[p-1]
            pix = page.get_pixmap()
            img_name = f"{pdf_name}_pagina_{p:03d}.png"
            img_path = os.path.join(pdf_dir, img_name)
            pix.save(img_path)
            exportadas += 1
    doc.close()
    return exportadas, total

def parsear_rango(rango_str, total_paginas):
    paginas = set()
    partes = rango_str.replace(' ', '').split(',')
    for parte in partes:
        if '-' in parte:
            ini, fin = parte.split('-')
            try:
                ini = int(ini)
                fin = int(fin)
                if ini > fin:
                    ini, fin = fin, ini
                paginas.update(range(ini, fin+1))
            except:
                continue
        else:
            try:
                num = int(parte)
                paginas.add(num)
            except:
                continue
    # Filtrar páginas fuera de rango
    return sorted([p for p in paginas if 1 <= p <= total_paginas])


def main():
    # Intentar usar tkinterdnd2 si está disponible
    try:
        import tkinterdnd2 as tkdnd
        root = tkdnd.TkinterDnD.Tk()
        dnd_available = True
    except ImportError:
        root = tk.Tk()
        dnd_available = False

    root.title("PDF a Imágenes")
    root.geometry("600x500")  # Ventana más grande para miniaturas y controles
    root.resizable(False, False)


    from PIL import Image, ImageTk

    pdf_path_var = tk.StringVar()
    paginas_var = tk.StringVar()
    total_paginas_var = tk.StringVar(value="Total de páginas: -")
    miniaturas = []  # Para mantener referencias a las imágenes

    # Frame para miniaturas
    thumbs_frame = None
    thumbs_canvas = None
    thumbs_scroll = None
    thumbs_inner = None

    def set_pdf_path(path):

        pdf_path_var.set(path)
        try:
            doc = fitz.open(path)
            total = len(doc)
            total_paginas_var.set(f"Total de páginas: {total}")
            # Miniaturas
            mostrar_miniaturas(doc)
            doc.close()
        except Exception as e:
            total_paginas_var.set("Total de páginas: -")
            limpiar_miniaturas()
            messagebox.showerror("Error", f"No se pudo abrir el PDF: {e}")

    def limpiar_miniaturas():
        nonlocal thumbs_inner, thumbs_canvas
        if thumbs_inner:
            for widget in thumbs_inner.winfo_children():
                widget.destroy()
        if thumbs_canvas:
            thumbs_canvas.yview_moveto(0)
        miniaturas.clear()

    def mostrar_miniaturas(doc):
        limpiar_miniaturas()
        for i in range(len(doc)):
            page = doc[i]
            pix = page.get_pixmap(matrix=fitz.Matrix(0.15, 0.15))
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            thumb = ImageTk.PhotoImage(img)
            miniaturas.append(thumb)
            frame_thumb = tk.Frame(thumbs_inner)
            lbl_num = tk.Label(frame_thumb, text=f"Página {i+1}", font=("Arial", 8))
            lbl_num.pack()
            lbl_img = tk.Label(frame_thumb, image=thumb, borderwidth=1, relief="solid")
            lbl_img.pack()
            frame_thumb.grid(row=i, column=0, padx=4, pady=2, sticky="w")

    def seleccionar_pdf():
        path = filedialog.askopenfilename(
            title="Selecciona un archivo PDF",
            filetypes=[("Archivos PDF", "*.pdf")]
        )
        if path:
            set_pdf_path(path)

    def accion_extraer_imagenes():
        pdf_path = pdf_path_var.get()
        if not pdf_path:
            messagebox.showwarning("Advertencia", "Selecciona un archivo PDF primero.")
            return
        if not os.path.isfile(pdf_path):
            messagebox.showerror("Error", "El archivo PDF no existe.")
            return
        cantidad = extraer_imagenes(pdf_path)
        carpeta = os.path.dirname(pdf_path)
        if cantidad == 0:
            messagebox.showinfo("Resultado", "No se encontraron imágenes en el PDF.")
        else:
            messagebox.showinfo("Resultado", f"Total de imágenes extraídas: {cantidad}")
        # Abrir carpeta de destino
        try:
            if sys.platform.startswith('win'):
                os.startfile(carpeta)
            elif sys.platform.startswith('darwin'):
                os.system(f'open "{carpeta}"')
            else:
                os.system(f'xdg-open "{carpeta}"')
        except Exception as e:
            print(f"No se pudo abrir la carpeta: {e}")

    def accion_exportar_paginas():
        pdf_path = pdf_path_var.get()
        if not pdf_path:
            messagebox.showwarning("Advertencia", "Selecciona un archivo PDF primero.")
            return
        if not os.path.isfile(pdf_path):
            messagebox.showerror("Error", "El archivo PDF no existe.")
            return
        try:
            doc = fitz.open(pdf_path)
            total = len(doc)
            doc.close()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir el PDF: {e}")
            return
        rango = paginas_var.get()
        if not rango:
            messagebox.showwarning("Advertencia", "Ingresa el rango de páginas a exportar.")
            return
        paginas = parsear_rango(rango, total)
        if not paginas:
            messagebox.showwarning("Advertencia", "No se seleccionó ninguna página válida.")
            return
        exportadas, _ = exportar_paginas(pdf_path, paginas)
        carpeta = os.path.dirname(pdf_path)
        messagebox.showinfo("Resultado", f"Total de páginas exportadas: {exportadas}")
        # Abrir carpeta de destino
        try:
            if sys.platform.startswith('win'):
                os.startfile(carpeta)
            elif sys.platform.startswith('darwin'):
                os.system(f'open "{carpeta}"')
            else:
                os.system(f'xdg-open "{carpeta}"')
        except Exception as e:
            print(f"No se pudo abrir la carpeta: {e}")

    # Soporte para arrastrar y soltar archivos PDF
    def drop(event):
        path = event.data.strip().strip('{}')
        if path.lower().endswith('.pdf'):
            set_pdf_path(path)
        else:
            messagebox.showwarning("Advertencia", "Solo se permiten archivos PDF.")

    # UI principal horizontal
    main_frame = tk.Frame(root, padx=10, pady=10)
    main_frame.pack(expand=True, fill="both")
    
    # Controles principales a la izquierda
    main_controls = tk.Frame(main_frame)
    main_controls.pack(side="left", fill="both", expand=True)
    
    if dnd_available:
        dnd_frame = tk.Frame(main_controls, width=400, height=50, bg="#e0e0e0", relief="ridge", bd=2)
        dnd_frame.pack(padx=0, pady=(0,10), fill="x")
        dnd_label = tk.Label(dnd_frame, text="Arrastra aquí tu archivo PDF", bg="#e0e0e0", font=("Arial", 11, "italic"))
        dnd_label.pack(expand=True, fill="both")
        dnd_frame.drop_target_register(tkdnd.DND_FILES)
        dnd_frame.dnd_bind('<<Drop>>', drop)
    
    btn_pdf = tk.Button(main_controls, text="Seleccionar PDF", command=seleccionar_pdf)
    btn_pdf.pack(fill="x")
    
    lbl_pdf = tk.Label(main_controls, textvariable=pdf_path_var, wraplength=380, anchor="w", justify="left", height=3, bg="#f0f0f0")
    lbl_pdf.pack(fill="x", pady=(5, 0))
    
    lbl_total = tk.Label(main_controls, textvariable=total_paginas_var, font=("Arial", 12, "bold"), fg="blue")
    lbl_total.pack(pady=(10, 0))
    
    btn_extraer = tk.Button(main_controls, text="Extraer imágenes embebidas", command=accion_extraer_imagenes)
    btn_extraer.pack(fill="x", pady=(15, 0))
    
    lbl_paginas = tk.Label(main_controls, text="Exportar páginas a imágenes (ej: 1-3,5,7):")
    lbl_paginas.pack(pady=(15, 0))
    entry_paginas = tk.Entry(main_controls, textvariable=paginas_var)
    entry_paginas.pack(fill="x")
    
    btn_exportar = tk.Button(main_controls, text="Exportar páginas seleccionadas", command=accion_exportar_paginas)
    btn_exportar.pack(fill="x", pady=(5, 0))
    
    # Galería de miniaturas a la derecha
    thumbs_frame = tk.Frame(main_frame, width=180)
    thumbs_frame.pack(side="right", fill="y", padx=(10,0))
    thumbs_canvas = tk.Canvas(thumbs_frame, width=160, height=420)
    thumbs_scroll = tk.Scrollbar(thumbs_frame, orient="vertical", command=thumbs_canvas.yview)
    thumbs_inner = tk.Frame(thumbs_canvas)
    thumbs_inner.bind(
        "<Configure>",
        lambda e: thumbs_canvas.configure(scrollregion=thumbs_canvas.bbox("all"))
    )
    thumbs_canvas.create_window((0, 0), window=thumbs_inner, anchor="nw")
    thumbs_canvas.configure(yscrollcommand=thumbs_scroll.set)
    thumbs_canvas.pack(side="left", fill="y", expand=False)
    thumbs_scroll.pack(side="right", fill="y")

    # btn_extraer = tk.Button(main_controls, text="Extraer imágenes embebidas", command=accion_extraer_imagenes)
    # btn_extraer.pack(fill="x", pady=(15, 0))

    # lbl_paginas = tk.Label(main_controls, text="Exportar páginas a imágenes (ej: 1-3,5,7):")
    # lbl_paginas.pack(pady=(15, 0))
    # entry_paginas = tk.Entry(main_controls, textvariable=paginas_var)
    # entry_paginas.pack(fill="x")

    # btn_exportar = tk.Button(main_controls, text="Exportar páginas seleccionadas", command=accion_exportar_paginas)
    # btn_exportar.pack(fill="x", pady=(5, 0))

    root.mainloop()

    pdf_path_var = tk.StringVar()
    paginas_var = tk.StringVar()
    total_paginas_var = tk.StringVar(value="Total de páginas: -")

    def seleccionar_pdf():
        path = filedialog.askopenfilename(
            title="Selecciona un archivo PDF",
            filetypes=[("Archivos PDF", "*.pdf")]
        )
        if path:
            pdf_path_var.set(path)
            try:
                doc = fitz.open(path)
                total = len(doc)
                total_paginas_var.set(f"Total de páginas: {total}")
                doc.close()
            except Exception as e:
                total_paginas_var.set("Total de páginas: -")
                messagebox.showerror("Error", f"No se pudo abrir el PDF: {e}")

    def accion_extraer_imagenes():
        pdf_path = pdf_path_var.get()
        if not pdf_path:
            messagebox.showwarning("Advertencia", "Selecciona un archivo PDF primero.")
            return
        if not os.path.isfile(pdf_path):
            messagebox.showerror("Error", "El archivo PDF no existe.")
            return
        cantidad = extraer_imagenes(pdf_path)
        if cantidad == 0:
            messagebox.showinfo("Resultado", "No se encontraron imágenes en el PDF.")
        else:
            messagebox.showinfo("Resultado", f"Total de imágenes extraídas: {cantidad}")

    def accion_exportar_paginas():
        pdf_path = pdf_path_var.get()
        if not pdf_path:
            messagebox.showwarning("Advertencia", "Selecciona un archivo PDF primero.")
            return
        if not os.path.isfile(pdf_path):
            messagebox.showerror("Error", "El archivo PDF no existe.")
            return
        try:
            doc = fitz.open(pdf_path)
            total = len(doc)
            doc.close()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir el PDF: {e}")
            return
        rango = paginas_var.get()
        if not rango:
            messagebox.showwarning("Advertencia", "Ingresa el rango de páginas a exportar.")
            return
        paginas = parsear_rango(rango, total)
        if not paginas:
            messagebox.showwarning("Advertencia", "No se seleccionó ninguna página válida.")
            return
        exportadas, _ = exportar_paginas(pdf_path, paginas)
        messagebox.showinfo("Resultado", f"Total de páginas exportadas: {exportadas}")

    # UI
    main_controls = tk.Frame(root, padx=20, pady=20)
    main_controls.pack(expand=True, fill="both")

    btn_pdf = tk.Button(main_controls, text="Seleccionar PDF", command=seleccionar_pdf)
    btn_pdf.pack(fill="x")

    # Label de path con altura fija para 3 líneas
    # lbl_pdf = tk.Label(main_controls, textvariable=pdf_path_var, wraplength=380, anchor="w", justify="left", height=3, bg="#f0f0f0")
    # lbl_pdf.pack(fill="x", pady=(5, 0))

    # lbl_total = tk.Label(main_controls, textvariable=total_paginas_var, font=("Arial", 12, "bold"), fg="blue")
    # lbl_total.pack(pady=(10, 0))

    # btn_extraer = tk.Button(main_controls, text="Extraer imágenes embebidas", command=accion_extraer_imagenes)
    # btn_extraer.pack(fill="x", pady=(15, 0))

    # lbl_paginas = tk.Label(main_controls, text="Exportar páginas a imágenes (ej: 1-3,5,7):")
    # lbl_paginas.pack(pady=(15, 0))
    # entry_paginas = tk.Entry(main_controls, textvariable=paginas_var)
    # entry_paginas.pack(fill="x")

    # btn_exportar = tk.Button(main_controls, text="Exportar páginas seleccionadas", command=accion_exportar_paginas)
    # btn_exportar.pack(fill="x", pady=(5, 0))

    root.mainloop()

if __name__ == "__main__":
    main()
