import os
import glob
import argparse
import io
from PIL import Image, ImageDraw
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader

DPI = 300
MM_TO_PX = (DPI / 25.4)

def create_label(img_path, target_w_mm, target_h_mm, border_radius_mm, border_width_px=2, bg_color=(255, 255, 255)):
    target_w_px = int(target_w_mm * MM_TO_PX)
    target_h_px = int(target_h_mm * MM_TO_PX)
    radius_px = int(border_radius_mm * MM_TO_PX)
    
    # Create base image with background
    base_img = Image.new('RGBA', (target_w_px, target_h_px), bg_color)
    
    # Open image
    try:
        img = Image.open(img_path).convert('RGBA')
    except Exception as e:
        print(f"Error opening {img_path}: {e}")
        return base_img
    
    # Calculate resizing (shrink to fit)
    img_ratio = img.width / img.height
    target_ratio = target_w_px / target_h_px
    
    if img_ratio > target_ratio:
        # Image is wider relative to target -> match width
        new_w = target_w_px
        new_h = int(target_w_px / img_ratio)
    else:
        # Image is taller relative to target -> match height
        new_h = target_h_px
        new_w = int(target_h_px * img_ratio)
        
    img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    
    # Paste centered
    paste_x = (target_w_px - new_w) // 2
    paste_y = (target_h_px - new_h) // 2
    
    # We create a composite layer for the image
    img_layer = Image.new('RGBA', (target_w_px, target_h_px), (0,0,0,0))
    img_layer.paste(img, (paste_x, paste_y), img) # use alpha channel as mask if present
    
    # Now we need to apply border radius and border.
    # To clip the image to the border radius, create a mask
    mask = Image.new('L', (target_w_px, target_h_px), 0)
    draw = ImageDraw.Draw(mask)
    # The bounding box should be carefully sized
    draw.rounded_rectangle((0, 0, target_w_px-1, target_h_px-1), radius=radius_px, fill=255)
    
    # Apply mask to image layer by pasting it onto the background using the mask
    base_img.paste(img_layer, (0, 0), mask)
    
    # Draw border
    if border_width_px > 0:
        border_layer = Image.new('RGBA', (target_w_px, target_h_px), (0,0,0,0))
        b_draw = ImageDraw.Draw(border_layer)
        # Draw outline
        b_draw.rounded_rectangle(
            (border_width_px//2, border_width_px//2, target_w_px - border_width_px//2 - 1, target_h_px - border_width_px//2 - 1),
            radius=radius_px, outline=(0,0,0,255), width=border_width_px
        )
        base_img = Image.alpha_composite(base_img, border_layer)
    
    return base_img

def main():
    parser = argparse.ArgumentParser(description="Tile images on an American Letter (8.5x11) PDF with borders and rounded corners.")
    parser.add_argument("-i", "--input", required=True, help="Input folder of images (PNG/JPG)")
    parser.add_argument("-o", "--output", default="output.pdf", help="Output PDF file path")
    parser.add_argument("-W", "--width", type=float, default=30.0, help="Label width in mm (default 30)")
    parser.add_argument("-H", "--height", type=float, default=40.0, help="Label height in mm (default 40)")
    parser.add_argument("-r", "--radius", type=float, default=2.0, help="Border radius in mm (default 2)")
    parser.add_argument("-m", "--margin", type=float, default=5.0, help="Margin between labels in mm (default 5)")
    parser.add_argument("-bw", "--borderwidth", type=int, default=2, help="Border width in pixels (default 2)")
    parser.add_argument("--page-margin", type=float, default=10.0, help="Page margin in mm (default 10)")
    
    args = parser.parse_args()
    
    if not os.path.isdir(args.input):
        print(f"Error: {args.input} is not a valid directory.")
        return
        
    image_files = glob.glob(os.path.join(args.input, "*.png"))
    image_files.extend(glob.glob(os.path.join(args.input, "*.jpg"))) 
    image_files.extend(glob.glob(os.path.join(args.input, "*.jpeg")))
    
    # sort files for consistent order
    image_files.sort()
    
    if not image_files:
        print(f"No images found in {args.input}")
        return
        
    print(f"Found {len(image_files)} images.")
    
    # Generate labels
    labels = []
    for f in image_files:
        print(f"Processing {os.path.basename(f)}...")
        lbl = create_label(f, args.width, args.height, args.radius, args.borderwidth)
        labels.append(lbl)
    
    # Create PDF
    c = canvas.Canvas(args.output, pagesize=letter)
    page_w, page_h = letter
    
    # Convert parameters to points (1 mm = 2.83465 points)
    item_w_pt = args.width * mm
    item_h_pt = args.height * mm
    margin_pt = args.margin * mm
    page_margin_pt = args.page_margin * mm
    
    # Calculate grid
    avail_w = page_w - 2 * page_margin_pt
    avail_h = page_h - 2 * page_margin_pt
    
    cols = int((avail_w + margin_pt) / (item_w_pt + margin_pt))
    rows = int((avail_h + margin_pt) / (item_h_pt + margin_pt))
    
    if cols < 1 or rows < 1:
        print("Error: Label size is too large for the page.")
        return
        
    print(f"Grid: {cols} columns, {rows} rows per page.")
    
    # Center the grid on the page
    x_start = page_margin_pt + (avail_w - (cols * item_w_pt + (cols - 1) * margin_pt)) / 2
    y_start = page_h - page_margin_pt - item_h_pt # Start from top
    
    idx = 0
    while idx < len(labels):
        for r in range(rows):
            for col in range(cols):
                if idx >= len(labels):
                    break
                    
                x = x_start + col * (item_w_pt + margin_pt)
                y = y_start - r * (item_h_pt + margin_pt)
                
                # Save label to a temp buffer
                img_buffer = io.BytesIO()
                labels[idx].save(img_buffer, format="PNG")
                img_buffer.seek(0)
                img_reader = ImageReader(img_buffer)
                
                # Draw on PDF
                c.drawImage(img_reader, x, y, width=item_w_pt, height=item_h_pt)
                
                idx += 1
            if idx >= len(labels):
                break
        
        if idx < len(labels):
            c.showPage() # Create new page
            
    c.save()
    print(f"Saved PDF to {args.output}")

if __name__ == '__main__':
    main()
