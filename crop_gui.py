import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pymupdf
from PIL import Image, ImageTk
from datetime import datetime
import os
import threading

# =============================================================================
# Language Dictionary
# =============================================================================
# Contains all UI text strings for both English and Chinese languages.
# Each key maps to a translatable string used throughout the application.

LANG = {
    "en": {
        "title": "PDF Crop Tool",
        "open_pdf": "Open PDF",
        "start_crop": "Start Crop",
        "page": "Page:",
        "go": "Go",
        "global": "Global",
        "per_page": "Per Page",
        "apply_all": "Apply to All",
        "crop_ratio": "Crop Ratio (%)",
        "top": "Top",
        "bottom": "Bottom",
        "left": "Left",
        "right": "Right",
        "reset_crop": "Reset Crop",
        "done": "Done",
        "warning": "Warning",
        "applied_msg": "Crop ratio {crop} applied to all pages",
        "pdf_files": "PDF Files",
        "page_range_msg": "Page range: 1 ~ {total}",
        "invalid_number": "Please enter a valid number",
        "open_pdf_first": "Please open a PDF file first",
        "crop_done_msg": "Crop completed!\nSaved to: {path}",
        "language": "Language:",
        "cropping_title": "Cropping PDF...",
        "cropping_page": "Processing page {current} / {total}",
        "cancel": "Cancel",
    },
    "zh": {
        "title": "PDF 裁剪工具",
        "open_pdf": "打开 PDF",
        "start_crop": "开始裁剪",
        "page": "页码:",
        "go": "跳转",
        "global": "全局统一",
        "per_page": "单独页面",
        "apply_all": "应用到全部",
        "crop_ratio": "裁剪比例 (%)",
        "top": "上边距",
        "bottom": "下边距",
        "left": "左边距",
        "right": "右边距",
        "reset_crop": "重置裁剪框",
        "done": "完成",
        "warning": "警告",
        "applied_msg": "已将裁剪比例 {crop} 应用到所有页面",
        "pdf_files": "PDF 文件",
        "page_range_msg": "页码范围: 1 ~ {total}",
        "invalid_number": "请输入有效数字",
        "open_pdf_first": "请先打开 PDF 文件",
        "crop_done_msg": "裁剪完成!\n保存至: {path}",
        "language": "语言:",
        "cropping_title": "正在裁剪 PDF...",
        "cropping_page": "正在处理第 {current} / {total} 页",
        "cancel": "取消",
    }
}


class CropPDFApp:
    """
    Main application class for the PDF Crop Tool.

    This GUI application allows users to:
    - Open and preview PDF documents
    - Define crop areas by dragging edges on the preview
    - Apply crop settings globally or per-page
    - Crop the entire document with progress feedback
    """

    def __init__(self, root):
        self.root = root
        self.root.geometry("1000x700")

        # Current language setting (default: English)
        self.lang = "en"

        # PDF document state
        self.doc = None                # pymupdf document object
        self.current_page = 0          # Currently displayed page index (0-based)
        self.total_pages = 0           # Total number of pages in the PDF
        self.pdf_path = ""             # File path of the opened PDF
        self.page_image = None         # PIL Image of the current page
        self.page_photo = None         # ImageTk.PhotoImage for canvas display

        # Crop box interaction state
        self.crop_rect = None          # Canvas rectangle ID for the crop box
        self.crop_lines = {}           # Coordinates of each draggable edge
        self.dragging_edge = None      # Which edge is being dragged (top/bottom/left/right)
        self.edge_margin = 8           # Pixel margin for edge hit detection

        # Crop ratios: (top%, bottom%, left%, right%) as percentages
        self.global_crop = (0.0, 0.0, 0.0, 0.0)  # Global crop ratio
        self.page_crops = {}           # Per-page crop overrides {page_num: (top, bottom, left, right)}
        self.use_global = True         # Whether to use global or per-page crop

        # Canvas display parameters
        self.scale = 1.0               # Current zoom scale for the page image
        self.offset_x = 0              # X offset for centering image on canvas
        self.offset_y = 0              # Y offset for centering image on canvas

        # Build the UI and set initial text
        self._build_ui()
        self._update_texts()

    def t(self, key):
        """Get translated text for the current language."""
        return LANG[self.lang].get(key, key)

    def _build_ui(self):
        """Build the entire user interface."""

        # ---------------------------------------------------------------------
        # Top Toolbar
        # ---------------------------------------------------------------------
        self.toolbar = ttk.Frame(self.root)
        self.toolbar.pack(fill=tk.X, padx=5, pady=5)

        # Open PDF button
        self.btn_open = ttk.Button(self.toolbar, command=self.open_pdf)
        self.btn_open.pack(side=tk.LEFT, padx=2)

        # Start Crop button
        self.btn_crop = ttk.Button(self.toolbar, command=self.crop_pdf)
        self.btn_crop.pack(side=tk.LEFT, padx=2)

        ttk.Separator(self.toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=8)

        # Page navigation: label, entry, go button, total pages
        self.lbl_page = ttk.Label(self.toolbar)
        self.lbl_page.pack(side=tk.LEFT, padx=2)

        self.page_var = tk.StringVar(value="1")
        self.page_entry = ttk.Entry(self.toolbar, textvariable=self.page_var, width=6)
        self.page_entry.pack(side=tk.LEFT, padx=2)

        self.btn_go = ttk.Button(self.toolbar, command=self.goto_page)
        self.btn_go.pack(side=tk.LEFT, padx=2)

        self.total_label = ttk.Label(self.toolbar, text=" / 0")
        self.total_label.pack(side=tk.LEFT, padx=2)

        ttk.Separator(self.toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=8)

        # Crop mode selection: Global vs Per Page
        self.use_global_var = tk.BooleanVar(value=True)
        self.radio_global = ttk.Radiobutton(self.toolbar, variable=self.use_global_var,
                                            value=True, command=self.toggle_mode)
        self.radio_global.pack(side=tk.LEFT, padx=2)

        self.radio_perpage = ttk.Radiobutton(self.toolbar, variable=self.use_global_var,
                                             value=False, command=self.toggle_mode)
        self.radio_perpage.pack(side=tk.LEFT, padx=2)

        # Apply current crop ratio to all pages
        self.btn_apply_all = ttk.Button(self.toolbar, command=self.apply_to_all)
        self.btn_apply_all.pack(side=tk.LEFT, padx=8)

        # Language selector dropdown
        ttk.Separator(self.toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=8)

        self.lbl_lang = ttk.Label(self.toolbar)
        self.lbl_lang.pack(side=tk.LEFT, padx=2)

        self.lang_var = tk.StringVar(value="English")
        lang_combo = ttk.Combobox(self.toolbar, textvariable=self.lang_var,
                                  values=["English", "中文"], state="readonly", width=8)
        lang_combo.pack(side=tk.LEFT, padx=2)
        lang_combo.bind("<<ComboboxSelected>>", self.on_lang_change)

        # ---------------------------------------------------------------------
        # Main Area (Canvas + Info Panel)
        # ---------------------------------------------------------------------
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Canvas for PDF page preview
        canvas_frame = ttk.Frame(main_frame)
        canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(canvas_frame, bg="gray80", cursor="crosshair")
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Right-side info panel for crop ratio controls
        self.info_frame = ttk.LabelFrame(main_frame, width=180)
        self.info_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        self.info_frame.pack_propagate(False)

        # Crop ratio input fields (top, bottom, left, right)
        self.crop_vars = {
            "top": tk.DoubleVar(value=0.0),
            "bottom": tk.DoubleVar(value=0.0),
            "left": tk.DoubleVar(value=0.0),
            "right": tk.DoubleVar(value=0.0),
        }

        # Create label + entry pairs for each crop edge
        self.crop_labels = {}
        for key in ["top", "bottom", "left", "right"]:
            row = ttk.Frame(self.info_frame)
            row.pack(fill=tk.X, padx=5, pady=3)
            lbl = ttk.Label(row)
            lbl.pack(side=tk.LEFT)
            self.crop_labels[key] = lbl
            entry = ttk.Entry(row, textvariable=self.crop_vars[key], width=8)
            entry.pack(side=tk.RIGHT)
            # Update crop box when user presses Enter or leaves the field
            entry.bind("<Return>", lambda e, k=key: self.on_manual_input(k))
            entry.bind("<FocusOut>", lambda e, k=key: self.on_manual_input(k))

        # Reset crop button
        self.btn_reset = ttk.Button(self.info_frame, command=self.reset_crop)
        self.btn_reset.pack(fill=tk.X, padx=5, pady=10)

        # Crop box visual settings
        self.crop_color = "#FF0000"    # Red border for crop box
        self.crop_width = 2            # Border width in pixels

        # ---------------------------------------------------------------------
        # Canvas Event Bindings
        # ---------------------------------------------------------------------
        self.canvas.bind("<ButtonPress-1>", self.on_press)    # Mouse click
        self.canvas.bind("<B1-Motion>", self.on_drag)         # Mouse drag
        self.canvas.bind("<ButtonRelease-1>", self.on_release)  # Mouse release
        self.canvas.bind("<Motion>", self.on_motion)          # Mouse hover
        self.canvas.bind("<Configure>", lambda e: self.redraw())  # Window resize

    def _update_texts(self):
        """Update all UI element texts based on the current language."""
        self.root.title(self.t("title"))
        self.btn_open.config(text=self.t("open_pdf"))
        self.btn_crop.config(text=self.t("start_crop"))
        self.lbl_page.config(text=self.t("page"))
        self.btn_go.config(text=self.t("go"))
        self.radio_global.config(text=self.t("global"))
        self.radio_perpage.config(text=self.t("per_page"))
        self.btn_apply_all.config(text=self.t("apply_all"))
        self.lbl_lang.config(text=self.t("language"))
        self.info_frame.config(text=self.t("crop_ratio"))
        self.btn_reset.config(text=self.t("reset_crop"))

        # Update crop edge labels
        for key in ["top", "bottom", "left", "right"]:
            self.crop_labels[key].config(text=f"{self.t(key)}:")

    def on_lang_change(self, event=None):
        """Handle language selection change from the dropdown."""
        self.lang = "zh" if self.lang_var.get() == "中文" else "en"
        self._update_texts()

    def toggle_mode(self):
        """Switch between global and per-page crop mode."""
        self.use_global = self.use_global_var.get()
        if self.use_global:
            # Save current crop as global and clear per-page overrides
            self.global_crop = self.get_current_crop()
            self.page_crops.clear()
        else:
            # Initialize per-page crop with the current global value
            self.page_crops[self.current_page] = self.global_crop
        self.load_page(self.current_page)

    def apply_to_all(self):
        """Apply the current crop ratio to all pages (global mode)."""
        crop = self.get_current_crop()
        self.global_crop = crop
        self.page_crops.clear()
        messagebox.showinfo(self.t("done"), self.t("applied_msg").format(crop=crop))

    def get_current_crop(self):
        """Get the crop ratio for the current page."""
        if self.use_global:
            return self.global_crop
        return self.page_crops.get(self.current_page, self.global_crop)

    def set_current_crop(self, crop):
        """Set the crop ratio for the current page."""
        if self.use_global:
            self.global_crop = crop
        else:
            self.page_crops[self.current_page] = crop

    def open_pdf(self):
        """Open a PDF file selected by the user."""
        path = filedialog.askopenfilename(filetypes=[(self.t("pdf_files"), "*.pdf")])
        if not path:
            return

        # Load the PDF document
        self.pdf_path = path
        self.doc = pymupdf.open(path)
        self.total_pages = len(self.doc)
        self.current_page = 0
        self.page_crops.clear()
        self.global_crop = (0.0, 0.0, 0.0, 0.0)

        # Update page navigation
        self.total_label.config(text=f" / {self.total_pages}")
        self.page_var.set("1")

        # Display the first page
        self.load_page(0)

    def goto_page(self):
        """Navigate to the page number entered by the user."""
        if not self.doc:
            return
        try:
            page = int(self.page_var.get()) - 1  # Convert to 0-based index
            if 0 <= page < self.total_pages:
                self.load_page(page)
            else:
                messagebox.showwarning(self.t("warning"),
                                       self.t("page_range_msg").format(total=self.total_pages))
        except ValueError:
            messagebox.showwarning(self.t("warning"), self.t("invalid_number"))

    def load_page(self, page_num):
        """Load and render the specified page (0-based index)."""
        if not self.doc or page_num < 0 or page_num >= self.total_pages:
            return

        self.current_page = page_num
        self.page_var.set(str(page_num + 1))  # Display as 1-based

        # Render PDF page to image using pymupdf
        page = self.doc[page_num]
        zoom = 2.0  # Render at 2x resolution for clarity
        mat = pymupdf.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        self.page_image = img
        self.image_width = pix.width
        self.image_height = pix.height

        self.redraw()

    def redraw(self):
        """Redraw the canvas with the current page image and crop box."""
        if not self.page_image:
            return

        self.canvas.delete("all")

        # Calculate scale to fit image within canvas
        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()
        iw, ih = self.image_width, self.image_height

        scale_x = (cw - 20) / iw
        scale_y = (ch - 20) / ih
        self.scale = min(scale_x, scale_y, 1.0)

        # Calculate display dimensions and centering offsets
        display_w = int(iw * self.scale)
        display_h = int(ih * self.scale)
        self.offset_x = (cw - display_w) // 2
        self.offset_y = (ch - display_h) // 2

        # Resize image for display and create PhotoImage
        resized = self.page_image.resize((display_w, display_h), Image.LANCZOS)
        self.page_photo = ImageTk.PhotoImage(resized)

        # Draw the page image on canvas
        self.canvas.create_image(self.offset_x, self.offset_y, anchor=tk.NW,
                                 image=self.page_photo, tags="page")

        # Draw the crop box overlay
        self.draw_crop_rect()

    def draw_crop_rect(self):
        """Draw the crop box overlay with masked regions and draggable edges."""
        crop = self.get_current_crop()
        top, bottom, left, right = crop

        # Calculate display dimensions
        iw, ih = self.image_width, self.image_height
        display_w = int(iw * self.scale)
        display_h = int(ih * self.scale)

        # Calculate crop box coordinates on canvas (in pixels)
        x1 = self.offset_x + display_w * left / 100
        y1 = self.offset_y + display_h * top / 100
        x2 = self.offset_x + display_w * (1 - right / 100)
        y2 = self.offset_y + display_h * (1 - bottom / 100)

        # Remove old crop overlay
        self.canvas.delete("crop")

        # Draw semi-transparent mask for regions to be cropped out
        # Top mask
        self.canvas.create_rectangle(self.offset_x, self.offset_y,
                                     self.offset_x + display_w, y1,
                                     fill="black", stipple="gray50", tags="crop")
        # Bottom mask
        self.canvas.create_rectangle(self.offset_x, y2,
                                     self.offset_x + display_w, self.offset_y + display_h,
                                     fill="black", stipple="gray50", tags="crop")
        # Left mask
        self.canvas.create_rectangle(self.offset_x, y1,
                                     x1, y2,
                                     fill="black", stipple="gray50", tags="crop")
        # Right mask
        self.canvas.create_rectangle(x2, y1,
                                     self.offset_x + display_w, y2,
                                     fill="black", stipple="gray50", tags="crop")

        # Draw the crop box border (red rectangle)
        self.canvas.create_rectangle(x1, y1, x2, y2,
                                     outline=self.crop_color, width=self.crop_width, tags="crop")

        # Store edge coordinates for drag detection
        self.crop_lines = {
            "top": (x1, y1, x2, y1),
            "bottom": (x1, y2, x2, y2),
            "left": (x1, y1, x1, y2),
            "right": (x2, y1, x2, y2),
        }

        # Update the crop ratio display in the info panel
        self.crop_vars["top"].set(round(top, 2))
        self.crop_vars["bottom"].set(round(bottom, 2))
        self.crop_vars["left"].set(round(left, 2))
        self.crop_vars["right"].set(round(right, 2))

    def on_press(self, event):
        """Handle mouse button press - start dragging an edge."""
        self.dragging_edge = self._hit_test_edge(event.x, event.y)

    def on_drag(self, event):
        """Handle mouse drag - update the crop box edge position."""
        if not self.dragging_edge or not self.doc:
            return

        crop = list(self.get_current_crop())
        iw, ih = self.image_width, self.image_height
        display_w = int(iw * self.scale)
        display_h = int(ih * self.scale)

        # Convert mouse position to percentage of page dimensions
        rel_x = (event.x - self.offset_x) / display_w * 100
        rel_y = (event.y - self.offset_y) / display_h * 100

        # Clamp values to valid range
        rel_x = max(0, min(100, rel_x))
        rel_y = max(0, min(100, rel_y))

        # Update the appropriate edge, ensuring minimum 5% crop area
        if self.dragging_edge == "top":
            crop[0] = max(0, min(rel_y, 100 - crop[1] - 5))
        elif self.dragging_edge == "bottom":
            crop[1] = max(0, min(100 - rel_y, 100 - crop[0] - 5))
        elif self.dragging_edge == "left":
            crop[2] = max(0, min(rel_x, 100 - crop[3] - 5))
        elif self.dragging_edge == "right":
            crop[3] = max(0, min(100 - rel_x, 100 - crop[2] - 5))

        self.set_current_crop(tuple(crop))
        self.draw_crop_rect()

    def on_release(self, event):
        """Handle mouse button release - stop dragging."""
        self.dragging_edge = None

    def on_motion(self, event):
        """Handle mouse movement - update cursor to indicate draggable edges."""
        edge = self._hit_test_edge(event.x, event.y)
        if edge in ("top", "bottom"):
            self.canvas.config(cursor="sb_v_double_arrow")
        elif edge in ("left", "right"):
            self.canvas.config(cursor="sb_h_double_arrow")
        else:
            self.canvas.config(cursor="crosshair")

    def _hit_test_edge(self, x, y):
        """
        Check if the mouse position (x, y) is near a crop box edge.

        Returns the edge name ("top", "bottom", "left", "right") or None.
        """
        if not self.crop_lines:
            return None

        for edge, (x1, y1, x2, y2) in self.crop_lines.items():
            if edge in ("top", "bottom"):
                if abs(y - y1) < self.edge_margin and x1 <= x <= x2:
                    return edge
            else:
                if abs(x - x1) < self.edge_margin and y1 <= y <= y2:
                    return edge
        return None

    def on_manual_input(self, key):
        """Handle manual crop ratio input from the text entry fields."""
        try:
            val = float(self.crop_vars[key].get())
            val = max(0, min(100, val))
            crop = list(self.get_current_crop())
            idx = {"top": 0, "bottom": 1, "left": 2, "right": 3}[key]
            crop[idx] = val
            self.set_current_crop(tuple(crop))
            self.draw_crop_rect()
        except ValueError:
            pass

    def reset_crop(self):
        """Reset the crop box to no cropping (0% on all sides)."""
        self.set_current_crop((0.0, 0.0, 0.0, 0.0))
        self.draw_crop_rect()

    def crop_pdf(self):
        """Start the PDF cropping process with a progress dialog."""
        if not self.doc:
            messagebox.showwarning(self.t("warning"), self.t("open_pdf_first"))
            return

        # Generate output file path with timestamp
        base, ext = os.path.splitext(self.pdf_path)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = f"{base}_cropped_{timestamp}{ext}"

        # Create progress dialog window
        self.progress_win = tk.Toplevel(self.root)
        self.progress_win.title(self.t("cropping_title"))
        self.progress_win.geometry("350x120")
        self.progress_win.resizable(False, False)
        self.progress_win.transient(self.root)  # Make it a child of main window
        self.progress_win.grab_set()            # Block interaction with main window

        # Center the progress window relative to the main window
        self.progress_win.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - 350) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - 120) // 2
        self.progress_win.geometry(f"+{x}+{y}")

        # Progress label showing current page
        self.progress_label = ttk.Label(self.progress_win,
                                        text=self.t("cropping_page").format(current=0, total=self.total_pages))
        self.progress_label.pack(pady=(15, 5))

        # Progress bar
        self.progress_bar = ttk.Progressbar(self.progress_win, length=300, mode="determinate",
                                            maximum=self.total_pages)
        self.progress_bar.pack(pady=5)

        # Cancel button
        self.cancel_flag = False
        btn_cancel = ttk.Button(self.progress_win, text=self.t("cancel"),
                                command=self._cancel_crop)
        btn_cancel.pack(pady=5)

        # Disable main window buttons to prevent duplicate operations
        self.btn_crop.config(state="disabled")
        self.btn_open.config(state="disabled")

        # Start the crop operation in a background thread
        self.crop_thread = threading.Thread(target=self._do_crop, args=(output_path,), daemon=True)
        self.crop_thread.start()

    def _cancel_crop(self):
        """Set the cancel flag to stop the crop operation."""
        self.cancel_flag = True

    def _do_crop(self, output_path):
        """
        Perform the actual PDF cropping in a background thread.

        Iterates through all pages, applies crop ratios, and saves the result.
        Uses root.after() to update the UI from the main thread.
        """
        out = pymupdf.open()

        for i in range(self.total_pages):
            # Check if user cancelled the operation
            if self.cancel_flag:
                out.close()
                self.root.after(0, self._crop_cancelled)
                return

            page = self.doc[i]
            rect = page.rect
            w, h = rect.width, rect.height

            # Get crop ratio for this page (global or per-page)
            if self.use_global:
                crop = self.global_crop
            else:
                crop = self.page_crops.get(i, self.global_crop)

            # Calculate pixel margins from percentages
            top, bottom, left, right = crop
            margin_x_left = w * left / 100
            margin_x_right = w * right / 100
            margin_y_top = h * top / 100
            margin_y_bottom = h * bottom / 100

            # Create the clipping rectangle
            clip = pymupdf.Rect(margin_x_left, margin_y_top,
                                w - margin_x_right, h - margin_y_bottom)

            # Create new page with cropped dimensions and copy content
            new_page = out.new_page(width=clip.width, height=clip.height)
            new_page.show_pdf_page(new_page.rect, self.doc, page.number, clip=clip)

            # Update progress bar from the main thread
            self.root.after(0, self._update_progress, i + 1)

        # Save the cropped PDF
        out.save(output_path)
        out.close()

        # Notify completion from the main thread
        self.root.after(0, self._crop_finished, output_path)

    def _update_progress(self, current):
        """Update the progress bar and label (called from main thread)."""
        self.progress_bar["value"] = current
        self.progress_label.config(
            text=self.t("cropping_page").format(current=current, total=self.total_pages))

    def _crop_finished(self, output_path):
        """Handle crop completion - close progress dialog and show success message."""
        self.progress_win.destroy()
        self.btn_crop.config(state="normal")
        self.btn_open.config(state="normal")
        messagebox.showinfo(self.t("done"), self.t("crop_done_msg").format(path=output_path))

    def _crop_cancelled(self):
        """Handle crop cancellation - close progress dialog."""
        self.progress_win.destroy()
        self.btn_crop.config(state="normal")
        self.btn_open.config(state="normal")


def main():
    """Application entry point."""
    root = tk.Tk()
    app = CropPDFApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
