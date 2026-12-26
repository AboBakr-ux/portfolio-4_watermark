import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageDraw, ImageFont, ImageTk

file_paths = []
thumbnails = []
images = []
COLUMNS = 3

window = tk.Tk()
window.title("watermark application")
window.minsize(520, 380)


def render_overlay(base_img, text="", logo_img=None, x_pct=85, y_pct=88, scale_pct=20, opacity=75):
    canvas_img = base_img.convert("RGBA").copy()
    w, h = canvas_img.size
    alpha = int((opacity / 100) * 255)

    # 1. إضافة صورة لوجو كعلامة مائية (لو موجودة)
    if logo_img is not None:
        logo_w = max(24, int(w * (scale_pct / 100)))
        ratio = logo_w / logo_img.width
        logo_h = max(16, int(logo_img.height * ratio))
        logo_resized = logo_img.convert("RGBA").resize((logo_w, logo_h), Image.Resampling.LANCZOS)

        # تطبيق الشفافية على قناة ألفا للوجو
        logo_alpha = logo_resized.getchannel("A").point(lambda p: int(p * (opacity / 100)))
        logo_resized.putalpha(logo_alpha)

        lx = int((w - logo_w) * (x_pct / 100))
        ly = int((h - logo_h) * (y_pct / 100))
        canvas_img.paste(logo_resized, (lx, ly), logo_resized)

    # 2. إضافة نص فوق الصورة (لو مكتوب)
    if text.strip():
        overlay = Image.new("RGBA", (w, h), (255, 255, 255, 0))
        draw = ImageDraw.Draw(overlay)

        font_size = max(16, int(w * (scale_pct / 500)))
        try:
            font = ImageFont.load_default(size=font_size)
        except TypeError:
            font = ImageFont.load_default()

        bbox = draw.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]

        tx = int((w - tw) * (x_pct / 100))
        ty = int((h - th) * (y_pct / 100))

        draw.text((tx + 2, ty + 2), text, fill=(0, 0, 0, alpha // 2), font=font)
        draw.text((tx, ty), text, fill=(255, 255, 255, alpha), font=font)

        canvas_img = Image.alpha_composite(canvas_img, overlay)

    return canvas_img


def open_editor(idx):
    editor = tk.Toplevel(window)
    editor.title(f"Photo Editor - Image #{idx + 1}")
    editor.geometry("580x560")

    original_img = images[idx].copy()
    state = {"logo": None, "result": original_img}

    preview_lbl = tk.Label(editor, bg="#222")
    preview_lbl.pack(pady=8, fill="x", padx=10)

    def refresh_preview(img_to_show):
        preview = img_to_show.copy()
        preview.thumbnail((520, 250))
        photo = ImageTk.PhotoImage(preview)
        preview_lbl.config(image=photo)
        preview_lbl.image = photo

    refresh_preview(original_img)

    controls = tk.Frame(editor)
    controls.pack(pady=6, padx=10, fill="x")

    tk.Label(controls, text="Text:").grid(row=0, column=0, sticky="e", padx=4, pady=3)
    text_entry = tk.Entry(controls, width=30)
    text_entry.insert(0, "© My Brand")
    text_entry.grid(row=0, column=1, columnspan=2, sticky="w", padx=4, pady=3)

    logo_status = tk.Label(controls, text="No logo selected", fg="gray")
    logo_status.grid(row=1, column=1, sticky="w", padx=4)

    def pick_logo():
        path = filedialog.askopenfilename(
            title="Select watermark logo",
            filetypes=[("PNG / Images", "*.png *.jpg *.jpeg *.webp *.bmp")],
        )
        if path:
            state["logo"] = Image.open(path).convert("RGBA")
            logo_status.config(text=path.split("/")[-1], fg="green")
            update_now()

    tk.Button(controls, text="Add Logo Image", command=pick_logo).grid(row=1, column=0, padx=4, pady=3)

    tk.Label(controls, text="X Position (%):").grid(row=2, column=0, sticky="e", padx=4)
    x_scale = tk.Scale(controls, from_=0, to=100, orient="horizontal", length=220)
    x_scale.set(85)
    x_scale.grid(row=2, column=1, sticky="w")

    tk.Label(controls, text="Y Position (%):").grid(row=3, column=0, sticky="e", padx=4)
    y_scale = tk.Scale(controls, from_=0, to=100, orient="horizontal", length=220)
    y_scale.set(88)
    y_scale.grid(row=3, column=1, sticky="w")

    tk.Label(controls, text="Size (%):").grid(row=4, column=0, sticky="e", padx=4)
    size_scale = tk.Scale(controls, from_=5, to=60, orient="horizontal", length=220)
    size_scale.set(20)
    size_scale.grid(row=4, column=1, sticky="w")

    tk.Label(controls, text="Opacity (%):").grid(row=5, column=0, sticky="e", padx=4)
    op_scale = tk.Scale(controls, from_=10, to=100, orient="horizontal", length=220)
    op_scale.set(75)
    op_scale.grid(row=5, column=1, sticky="w")

    def update_now(*_):
        edited = render_overlay(
            original_img,
            text=text_entry.get(),
            logo_img=state["logo"],
            x_pct=x_scale.get(),
            y_pct=y_scale.get(),
            scale_pct=size_scale.get(),
            opacity=op_scale.get(),
        )
        state["result"] = edited
        refresh_preview(edited)

    # تحديث فوري عند تحريك أي Slider
    for sc in (x_scale, y_scale, size_scale, op_scale):
        sc.config(command=update_now)

    def apply_to_gallery():
        images[idx] = state["result"].copy()
        render_grid()
        messagebox.showinfo("Updated", "Gallery updated.")

    def save_to_file():
        save_path = filedialog.asksaveasfilename(
            title="Save edited image",
            defaultextension=".png",
            initialfile=f"edited_{idx + 1}.png",
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg *.jpeg")],
        )
        if not save_path:
            return
        out = state["result"]
        if save_path.lower().endswith((".jpg", ".jpeg")):
            out = out.convert("RGB")
        out.save(save_path)
        messagebox.showinfo("Saved", f"Saved to:\n{save_path}")

    actions = tk.Frame(editor)
    actions.pack(pady=10)
    tk.Button(actions, text="Apply Text", command=update_now).grid(row=0, column=0, padx=5)
    tk.Button(actions, text="Apply to Gallery", command=apply_to_gallery).grid(row=0, column=1, padx=5)
    tk.Button(actions, text="Save File", command=save_to_file).grid(row=0, column=2, padx=5)


def add_image():
    filepaths = filedialog.askopenfilenames(
        title="Select image file",
        filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp")],
    )
    if filepaths:
        for path in filepaths:
            file_paths.append(path)
            images.append(Image.open(path).convert("RGBA"))
        render_grid()


def render_grid():
    for widget in gallery_frame.winfo_children():
        widget.destroy()
    thumbnails.clear()

    for idx, img in enumerate(images):
        row = idx // COLUMNS
        column = idx % COLUMNS

        card = tk.Frame(gallery_frame, padx=4, pady=4, bd=1, relief="solid")
        card.grid(row=row, column=column, padx=5, pady=5)

        preview = img.copy()
        preview.thumbnail((140, 110))
        photo = ImageTk.PhotoImage(preview)
        thumbnails.append(photo)

        canvas = tk.Canvas(card, width=140, height=110, bg="white", highlightthickness=0)
        canvas.pack()
        canvas.create_image(70, 55, image=photo)

        edit_btn = tk.Button(card, text="Edit", command=lambda i=idx: open_editor(i))
        edit_btn.pack(fill="x", pady=(4, 0))


select_img = tk.Button(window, text="Add image", command=add_image)
select_img.grid(row=0, column=0, padx=8, pady=8, sticky="w")

gallery_frame = tk.Frame(window)
gallery_frame.grid(row=1, column=0, columnspan=3, padx=8, pady=8, sticky="nsew")

window.mainloop()