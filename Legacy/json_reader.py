import json

with open('mapping.json', 'r', encoding='utf-8') as jf:
    mapping = json.load(jf)

print(mapping)