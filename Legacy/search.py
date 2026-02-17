import json
import csv
import os
import yt_dlp
from datetime import datetime
from typing import List, Dict, Optional
from difflib import SequenceMatcher

# ==================== PROGRESS FUNCTIONS ====================
PROGRESS_FILE = "progress.json"

def save_progress(last_line: int, csv_path: str, mapping: dict, output_file: str):
    progress = {
        'last_line': last_line,
        'csv_path': csv_path,
        'mapping': mapping,
        'output_file': output_file,
        'timestamp': datetime.now().isoformat()
    }
    with open(PROGRESS_FILE, 'w', encoding='utf-8') as f:
        json.dump(progress, f, indent=2, ensure_ascii=False)

def load_progress() -> Optional[dict]:
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None

def clear_progress():
    if os.path.exists(PROGRESS_FILE):
        os.remove(PROGRESS_FILE)

# ==================== HELPER FUNCTIONS ====================

def duration_converter(duration_str: str) -> Optional[float]:
    duration_str = duration_str.strip()
    if not duration_str:
        return None
    try:
        return float(duration_str) / 1000.0
    except ValueError:
        pass
    parts = duration_str.split(':')
    if len(parts) == 2:
        try:
            minutes = int(parts[0])
            seconds = int(parts[1])
            return minutes * 60 + seconds
        except ValueError:
            return None
    elif len(parts) == 3:
        try:
            hours = int(parts[0])
            minutes = int(parts[1])
            seconds = int(parts[2])
            return hours * 3600 + minutes * 60 + seconds
        except ValueError:
            return None
    return None


def search_youtube(query: str, max_results: int = 10) -> List[Dict]:
    ydl_opts = {
        'quiet': True,
        'extract_flat': True,
        'force_generic_extractor': False,
        'sleep_interval': 10,
        'sleep_requests': 5,
    }
    results = []
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            search_query = f"ytsearch{max_results}:{query}"
            info = ydl.extract_info(search_query, download=False)
            if info and 'entries' in info:
                for entry in info['entries']:
                    if entry:
                        video_id = entry.get('id')
                        url = f"https://www.youtube.com/watch?v={video_id}" if video_id else None
                        results.append({
                            'title': entry.get('title'),
                            'duration': entry.get('duration'),
                            'url': url
                        })
    except Exception as e:
        print(f"  Search error: {e}")
    return results

def similaridade(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()

def titulo_relevante(titulo: str, musica: str, artista: str, limiar: float = 0.5) -> bool:
    if similaridade(titulo, musica) >= limiar:
        return True
    if similaridade(titulo, artista) >= limiar:
        return True
    return False


def process_line(song: str, artist: str, csv_duration: float,
                 year: str = '', tolerance: float = 5.0,
                 manual_mode: bool = False) -> Optional[str]:
    # Lista de variações de query
    queries = []
    if year:
        queries.append(f'"{song}" {artist} {year}')
    queries.append(f'"{song}" {artist}')
    if year:
        queries.append(f'{song} {artist} {year}')
    queries.append(f'{song} {artist}')
    queries.append(f'{artist} {song}')
    if year:
        queries.append(f'{artist} {song} {year}')

    # Remove duplicatas
    unique_queries = []
    for q in queries:
        if q not in unique_queries:
            unique_queries.append(q)

    all_videos = []

    for q in unique_queries:
        videos = search_youtube(q, max_results=10)
        all_videos.extend(videos)
        for v in videos:
            if v['duration'] and abs(v['duration'] - csv_duration) <= tolerance:
                if titulo_relevante(v['title'], song, artist):
                    return v['url']

    # Se modo manual estiver ativado, oferece escolha
    if manual_mode:
        # Consolida vídeos únicos
        seen = set()
        unique_videos = []
        for v in all_videos:
            if v['url'] not in seen:
                seen.add(v['url'])
                unique_videos.append(v)

        if unique_videos:
            unique_videos.sort(key=lambda x: abs(x['duration'] - csv_duration) if x['duration'] else float('inf'))
            print(f"    {len(unique_videos)} vídeos encontrados no total. Os mais próximos:")
            for i, v in enumerate(unique_videos[:10], 1):
                diff = abs(v['duration'] - csv_duration) if v['duration'] else float('inf')
                print(f"      [{i}] {v['duration']}s - {v['title']} - {v['url']} (dif={diff:.2f}s)")
            choice = input("    Nenhum vídeo automático correspondeu. Digite o número do vídeo correto (ou Enter para pular): ").strip()
            if choice.isdigit():
                idx = int(choice) - 1
                if 0 <= idx < len(unique_videos):
                    return unique_videos[idx]['url']
    return None


# ==================== MAIN FUNCTION ====================

def main():
    print("=== YouTube Music Finder ===\n")

    # 1. Load mapping
    json_file = "mapping.json"
    if not os.path.exists(json_file):
        print(f"File {json_file} not found.")
        print("Please run select_columns.py first to create the mapping.")
        return
    with open(json_file, 'r', encoding='utf-8') as f:
        mapping = json.load(f)
    print("Loaded mapping:")
    for k, v in mapping.items():
        print(f"  {k}: {v}")

    # 2. CSV path
    csv_path = input("\nCSV file path: ").strip()
    if not os.path.exists(csv_path):
        print("File not found.")
        return

    # 3. Tolerance
    try:
        tolerance = float(input("Tolerance in seconds (default 5): ").strip() or "5")
    except ValueError:
        tolerance = 5.0
        print("Invalid value, using 5 seconds.")

    # 4. First artist only
    use_first = input("Use only the first artist if multiple? (y/N): ").strip().lower()
    use_first = use_first in ('y', 'yes')

    # 5. Output file
    output_file = input("\nFile to save links (default: links.txt): ").strip()
    if not output_file:
        output_file = "links.txt"

    # 6. Modo manual
    manual_mode = input("Habilitar modo manual? (s/N): ").strip().lower()
    manual_mode = manual_mode in ('s', 'sim')
    if manual_mode:
        print("Modo manual ativado. Quando necessário, você poderá escolher o vídeo manualmente.\n")
    else:
        print("Modo automático. Músicas não encontradas serão ignoradas.\n")

    # 7. Progresso
    progress = load_progress()
    resume = False
    start_line = 0
    if progress:
        print(f"\nProgresso anterior encontrado:")
        print(f"  CSV: {progress['csv_path']}")
        print(f"  Última linha processada: {progress['last_line']}")
        print(f"  Arquivo de saída: {progress['output_file']}")
        if (progress['csv_path'] == csv_path and
            progress['mapping'] == mapping and
            progress['output_file'] == output_file):
            resp = input("Deseja retomar de onde parou? (y/N): ").strip().lower()
            if resp in ('y', 'yes'):
                resume = True
                start_line = progress['last_line']
                print(f"Retomando da linha {start_line + 1}...\n")
            else:
                clear_progress()
        else:
            print("Os dados do progresso não correspondem. Ignorando.")
            clear_progress()

    # 8. Log file
    log_filename = f"log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    log_file = open(log_filename, 'w', encoding='utf-8')
    log_file.write(f"=== PROCESSING LOG - {datetime.now().strftime('%d/%m/%Y %H:%M:%S')} ===\n\n")
    if resume:
        log_file.write(f"Retomando da linha {start_line + 1}\n\n")

    print(f"\nLog file: {log_filename}")
    print("Processing...\n")

    out_mode = 'a' if resume else 'w'
    out_file = open(output_file, out_mode, encoding='utf-8')

    results = []

    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f, quotechar='"')
        total = 0
        for row in reader:
            total += 1
            if resume and total <= start_line:
                continue

            timestamp = datetime.now().strftime('%H:%M:%S')
            song = row[mapping['song']]
            artist = row[mapping['artist']]

            if use_first and ',' in artist:
                original_artist = artist
                artist = artist.split(',')[0].strip()
            else:
                original_artist = artist

            duration_str = row[mapping['duration']]
            year = row.get(mapping['year'], '') if mapping.get('year') else ''

            duration_sec = duration_converter(duration_str)

            if year and len(year) >= 4:
                year = year[:4]
            else:
                year = ''

            if duration_sec is None:
                status = "ERROR: invalid duration"
                link = ""
                log_msg = f"[{timestamp}] Line {total}: {song} - {original_artist} → {status} ('{duration_str}')"
                print(f"⚠️ [{total}] Invalid duration: {duration_str}")
            else:
                print(f"🔍 [{total}] {song} - {artist} ({year if year else 'no year'})")
                link = process_line(song, artist, duration_sec, year, tolerance, manual_mode)
                if link:
                    status = "FOUND"
                    log_msg = f"[{timestamp}] Line {total}: {song} - {original_artist} → {status}: {link}"
                    print(f"   ✅ {link}")
                    out_file.write(f"{song} - {original_artist}: {link}\n")
                    out_file.flush()
                else:
                    status = "NOT FOUND"
                    log_msg = f"[{timestamp}] Line {total}: {song} - {original_artist} → {status}"
                    print(f"   ❌ No matching video")

            log_file.write(log_msg + "\n")
            log_file.flush()
            save_progress(total, csv_path, mapping, output_file)
            results.append({
                'song': song,
                'artist': original_artist,
                'status': status,
                'link': link if link else None
            })

    log_file.write("\n" + "="*50 + "\n")
    log_file.close()
    out_file.close()
    clear_progress()

    found = [r for r in results if r['status'] == "FOUND"]
    total_lines = len(results)
    not_found = sum(1 for r in results if r['status'] == "NOT FOUND")
    duration_errors = sum(1 for r in results if r['status'] == "ERROR: invalid duration")

    print("\n=== SUMMARY ===")
    print(f"Total processed: {total_lines}")
    print(f"Found: {len(found)}")
    print(f"Not found: {not_found}")
    print(f"Duration errors: {duration_errors}")
    print(f"Log saved to: {log_filename}")
    print(f"Links saved to: {output_file}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")