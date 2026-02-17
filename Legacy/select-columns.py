import os
import csv
import json
from extract_csv import header_reader

def main():
    print("=== Select Collumns from CSV ===\n")
    
    path = input("CSV path: ")
    if not os.path.exists(path):
        print("File not found!")
        return
    try:
        columns = header_reader(path)
    except Exception as e:
        print(f"Error reading the CSV: {e}")
        return
    
    print("\nColumns found:")
    for c, name in enumerate(columns, start=1):
        print(f"{c:2}. {name}")
    print(f"\nTotal: {len(columns)}")
    
    def askfor_column(message, required=True):
        while True:
            choice = input(f"{message} (Enter a number): ")
            if not choice and not required:
                return 
            num = int(choice)
            if 1 <= num <= len(columns):
                return columns[num-1]
            else:
                print(f"Enter a number between 1 and {len(columns)}")
            
            
    mapping = {}
    print("Now, indicate which column contains each piece of information:")

    mapping['song'] = askfor_column("Name of Song", required=True)
    if not mapping['song']:
        print("Song column is required. Exiting..")
        return
    
    mapping['artist'] = askfor_column("Name of Artist/Author", required=True)
    if not mapping['artist']:
        print("Artist/Author column is required. Exiting..")
        return
    
    mapping['duration'] = askfor_column("Duration (ms)", required=True)
    if not mapping['duration']:
        print("Duration column is required. Exiting..")
        return
    
    mapping['year'] = askfor_column("year (optional - leave blank if not available)", required=False)
    
    
    print("\nMapping defined:")
    for field, col in mapping.items():
        if col:
            print(f" {field}: {col}")
        else:
            print(f" {field}: (not used)")
    confirmation = input("\n the mapping is correct? (y/n): ").lower()
    if confirmation not in ('y'):
        print("Operation cancelled.")
        return
    
    json_file = "mapping.json"
    with open(json_file, 'w', encoding='utf-8') as jf:
        json.dump(mapping, jf, indent=4, ensure_ascii=False)
    print(f"\nMapping saved to '{json_file}'")
    
    print("You can now use this mapping in the serch script")

if __name__ == "__main__":
    main()