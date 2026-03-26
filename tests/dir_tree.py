import os

root_dir = r"D:\2. Rikkei\SHK\shk_uc1_pilot\shk-uc1-copilot"

IGNORE_DIRS = {".venv", "__pycache__", ".git"}

def print_tree(start_path, prefix=""):
    items = sorted(os.listdir(start_path))

    items = [i for i in items if i not in IGNORE_DIRS]

    for index, item in enumerate(items):
        path = os.path.join(start_path, item)

        is_last = index == len(items) - 1
        connector = "└── " if is_last else "├── "

        print(prefix + connector + item)

        if os.path.isdir(path):
            extension = "    " if is_last else "│   "
            print_tree(path, prefix + extension)

print(root_dir)
print_tree(root_dir)