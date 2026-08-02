from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for folder in (ROOT/"data"/"generated",ROOT/"outputs"/"query_results",ROOT/"outputs"/"previews"):
    for path in folder.glob("*"):
        if path.is_file() and path.name!=".gitkeep": path.unlink()
