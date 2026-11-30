import os
BASE = os.path.dirname(os.path.abspath(__file__))
IMAGE_DIR = os.path.join(BASE, "images")
print("IMAGE_DIR:", IMAGE_DIR)
print("Exists?", os.path.exists(IMAGE_DIR))
print("--- files ---")
for f in sorted(os.listdir(IMAGE_DIR))[:30]:
    print(f)
print("total:", len(os.listdir(IMAGE_DIR)))
# subfolder aahe ka?
for root, dirs, files in os.walk(IMAGE_DIR):
    print("FOLDER:", root, "FILES:", len(files))
    if files:
        print(files[:5])
    if len(root.split(os.sep)) > 4:
        break