from PIL import Image
import os

def convert_to_ico():
    input_png = 'icon.png'
    output_ico = 'icon.ico'
    
    if not os.path.exists(input_png):
        print(f"Error: {input_png} not found.")
        return

    img = Image.open(input_png)
    
    # 標準的なアイコンサイズをすべて含める
    icon_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    img.save(output_ico, sizes=icon_sizes)
    print(f"{output_ico} created successfully.")

if __name__ == '__main__':
    try:
        convert_to_ico()
    except ImportError:
        print("Error: Pillow is not installed. Please run 'pip install Pillow'.")
