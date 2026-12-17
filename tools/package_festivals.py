"""Bundle the three festival galleries without copying unrelated previews."""
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def package(destination):
    groups = {'Spring-Festival': 'spring-', 'Dragon-Boat': 'boat-', 'Mid-Autumn': 'moon-'}
    version = (ROOT / 'VERSION').read_text().strip()
    destination.mkdir(parents=True, exist_ok=True)
    output = destination / f'ComiPet-v{version}-festival-gifs.zip'
    with ZipFile(output, 'w') as archive:
        for folder, prefix in groups.items():
            paths = sorted(p for p in (ROOT / 'assets/festivals').glob('*.png')
                           if p.stem.startswith(prefix) or p.stem == folder.lower())
            if len(paths) != 6:
                raise ValueError(f'Expected six clips for {folder}')
            for path in paths:
                gif = ROOT / 'docs/previews' / (path.stem + '.gif')
                archive.write(gif, folder + '/' + gif.name)
    return output


if __name__ == '__main__':
    print(package(ROOT / 'release-assets'))
