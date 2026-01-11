import os
import random
import argparse

def create_c_project(root_dir, num_files=50, depth=3):
    """
    Generates a random C project structure.
    """
    print(f"Generating C project in {root_dir}...")
    os.makedirs(root_dir, exist_ok=True)

    c_content = """
#include <stdio.h>
#include "header_{id}.h"

void func_{id}() {{
    printf("Function {id} called\\n");
}}
"""
    h_content = """
#ifndef HEADER_{id}_H
#define HEADER_{id}_H

void func_{id}();

#endif
"""

    dirs = [root_dir]
    
    # Create directory structure
    current_level_dirs = [root_dir]
    for _ in range(depth):
        next_level_dirs = []
        for d in current_level_dirs:
            # Randomly create subdirectories
            if random.random() > 0.3:
                for i in range(random.randint(1, 3)):
                    new_dir = os.path.join(d, f"subdir_{random.randint(1000, 9999)}")
                    os.makedirs(new_dir, exist_ok=True)
                    next_level_dirs.append(new_dir)
                    dirs.append(new_dir)
        current_level_dirs = next_level_dirs

    # Create files
    for i in range(num_files):
        target_dir = random.choice(dirs)
        file_id = f"{i}_{random.randint(1000, 9999)}"
        
        # Write .c file
        with open(os.path.join(target_dir, f"source_{file_id}.c"), "w") as f:
            f.write(c_content.format(id=file_id))
            
        # Write .h file
        with open(os.path.join(target_dir, f"header_{file_id}.h"), "w") as f:
            f.write(h_content.format(id=file_id))

    print(f"Generated {num_files * 2} files in {len(dirs)} directories.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a dummy C project")
    parser.add_argument("output_dir", help="Directory to generate the project in")
    parser.add_argument("--files", type=int, default=50, help="Number of C/H pairs to generate")
    args = parser.parse_args()
    
    create_c_project(args.output_dir, args.files)
