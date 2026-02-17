import os
import csv

print("Debug: ext-csv is ok") 

def header_reader(path):
    with open(path, newline='', encoding='utf-8') as file:
        reader = csv.reader(file)
        header = next(reader)
    return header

def main():
    print("=== CSV READER - Show columns ===\n")
    path = input("CSV file path: ")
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

if __name__ == "__main__":
    main()