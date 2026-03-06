# Swatch Tiler

A Python script that takes a folder of images (like swatches or labels), resizes them while maintaining aspect ratio, adds a configurable rounded border, and tiles them onto a standard US Letter (8.5x11 inches) PDF page.

## Developer Instructions

### Prerequisites
- Python 3.8+

### Setup Environment

1. **Install uv:**
   If you don't have `uv` installed, install it following the instructions at [astral.sh/uv](https://docs.astral.sh/uv/).

2. **Sync the project dependencies:**
   ```bash
   uv sync
   ```

### Usage

Run the script from the command line using `uv`:

```bash
uv run tiler.py -i <path_to_images_folder> -o output_sheet.pdf
```

#### Configuration Options

- `-i`, `--input`: **(Required)** Path to the folder containing your PNG/JPG images.
- `-o`, `--output`: Path to the output PDF file (default: `output.pdf`).
- `-W`, `--width`: Target width of the label in mm (default: `30.0`).
- `-H`, `--height`: Target height of the label in mm (default: `40.0`).
- `-r`, `--radius`: Border radius for the rounded corners in mm (default: `2.0`).
- `-m`, `--margin`: Margin spacing between the labels on the PDF in mm (default: `5.0`).
- `-bw`, `--borderwidth`: Thickness of the drawn border in pixels (default: `2`).
- `--page-margin`: Outer margin of the document page in mm (default: `10.0`).
