"""Pemuat dataset CASA-AI.
Membaca dataset VISEM-Tracking dan menyusunnya ke format YOLO untuk training.
Membagi data (80% latih, 10% validasi, 10% uji) per video agar tidak terjadi kebocoran data.
"""

import argparse
import shutil
import random
import yaml
from pathlib import Path
from tqdm import tqdm

# ID kelas sesuai publikasi penulis asli dataset VISEM-Tracking:
# https://www.kaggle.com/datasets/vlbthambawita/visemtracking
DEFAULT_NAMES = {0: 'sperm', 1: 'cluster', 2: 'small or pinhead'}


def _class_names(source_path, names):
    """Tentukan nama kelas dari argumen atau dari berkas dataset.yaml/data.yaml di folder sumber."""
    if names is None:
        mappings = []
        for filename in ('dataset.yaml', 'data.yaml', 'dataset.yml', 'data.yml'):
            yaml_path = source_path / filename
            if yaml_path.is_file():
                with yaml_path.open(encoding='utf-8') as handle:
                    metadata = yaml.safe_load(handle)
                if isinstance(metadata, dict) and 'names' in metadata:
                    mappings.append(_class_names(source_path, metadata['names']))
        if mappings:
            if any(mapping != mappings[0] for mapping in mappings[1:]):
                raise ValueError('Conflicting source class names; provide --names explicitly.')
            return mappings[0]
        return DEFAULT_NAMES.copy()
    if isinstance(names, (list, tuple)):
        names = dict(enumerate(names))
    if not isinstance(names, dict):
        raise ValueError('Class names must be a list or a mapping of class IDs to names.')
    names = {int(key): value for key, value in names.items()}
    if not names or sorted(names) != list(range(len(names))):
        raise ValueError('Class IDs must be consecutive, starting at 0.')
    if any(not isinstance(value, str) or not value.strip() for value in names.values()):
        raise ValueError('Each class must have a nonempty name.')
    return names


def create_yolo_dataset(source_dir: str, target_dir: str, names=None):
    """Susun dataset format YOLO dari folder VISEM-Tracking, dibagi per video."""
    print("Preparing YOLO dataset...")
    source_path = Path(source_dir)
    target_path = Path(target_dir)

    train_path = source_path / 'Train'
    if not train_path.is_dir():
        raise FileNotFoundError(f"Source directory {train_path} not found.")
    names = _class_names(source_path, names)

    # Ambil semua ID video
    video_ids = [d.name for d in train_path.iterdir() if d.is_dir()]
    video_ids.sort()
    if not video_ids:
        raise ValueError(f'No video sequences found in {train_path}.')

    # Arsip yang dipublikasikan berisi beberapa frame tanpa anotasi. Frame mentah
    # itu tetap di sumber, tetapi training hanya memakai pasangan gambar/label.
    sequence_files = {}
    skipped_total = 0
    for vid_id in video_ids:
        img_dir = train_path / vid_id / 'images'
        lbl_dir = train_path / vid_id / 'labels'
        if not img_dir.is_dir() or not lbl_dir.is_dir():
            raise FileNotFoundError(f'Missing images or labels for video {vid_id}.')
        img_files = sorted(list(img_dir.glob('*.jpg')) + list(img_dir.glob('*.png')))
        if not img_files:
            raise ValueError(f'No images found for video {vid_id}.')
        paired_files = []
        skipped = 0
        for img_file in img_files:
            lbl_file = lbl_dir / (img_file.stem + '.txt')
            if not lbl_file.is_file():
                skipped += 1
                continue
            with lbl_file.open(encoding='utf-8') as handle:
                for line in handle:
                    parts = line.split()
                    if parts and int(parts[0]) not in names:
                        raise ValueError(f'Unknown class {parts[0]} in {lbl_file}.')
            paired_files.append(img_file)
        if not paired_files:
            raise ValueError(f'No image/label pairs found for video {vid_id}.')
        if skipped:
            print(f'Warning: video {vid_id}: skipped {skipped} images without labels; raw files preserved.')
        skipped_total += skipped
        sequence_files[vid_id] = paired_files

    print(f'Paired images: {sum(len(files) for files in sequence_files.values())}; '
          f'skipped images without labels: {skipped_total}.')

    splits = ['train', 'valid', 'test']
    for split in splits:
        (target_path / 'images' / split).mkdir(parents=True, exist_ok=True)
        (target_path / 'labels' / split).mkdir(parents=True, exist_ok=True)
    
    # Acak dengan urutan yang dapat diulang
    random.Random(42).shuffle(video_ids)

    # Pembagian: 80% / 10% / 10%
    n_total = len(video_ids)
    n_train = int(0.8 * n_total)
    n_valid = int(0.1 * n_total)
    
    train_vids = video_ids[:n_train]
    valid_vids = video_ids[n_train:n_train+n_valid]
    test_vids = video_ids[n_train+n_valid:]

    print(f"Total videos: {n_total}")
    print(f"Train videos: {len(train_vids)} {train_vids}")
    print(f"Valid videos: {len(valid_vids)} {valid_vids}")
    print(f"Test videos: {len(test_vids)} {test_vids}")

    def copy_sequence(vid_id, split):
        """Salin semua frame berlabel dari satu video ke split tujuan."""
        vid_dir = train_path / str(vid_id)
        lbl_dir = vid_dir / 'labels'
        img_files = sequence_files[vid_id]
        
        for img_file in tqdm(img_files, desc=f"Copying {vid_id} -> {split}"):
            lbl_file = lbl_dir / (img_file.stem + '.txt')
            
            dest_img = target_path / 'images' / split / f"{vid_id}_{img_file.name}"
            dest_lbl = target_path / 'labels' / split / f"{vid_id}_{lbl_file.name}"
            
            shutil.copy(img_file, dest_img)
            shutil.copy(lbl_file, dest_lbl)

    print("\nStarting copy process...")
    for vid in train_vids: copy_sequence(vid, 'train')
    for vid in valid_vids: copy_sequence(vid, 'valid')
    for vid in test_vids: copy_sequence(vid, 'test')

    # Buat dataset.yaml
    yaml_path = target_path / 'dataset.yaml'
    # Pakai garis miring biasa agar yaml kompatibel lintas platform
    dataset_yaml = {
        'path': target_path.absolute().as_posix(),
        'train': 'images/train',
        'val': 'images/valid',
        'test': 'images/test',
        'names': names
    }
    
    with open(yaml_path, 'w', encoding='utf-8') as f:
        yaml.dump(dataset_yaml, f, sort_keys=False)
        
    print(f"\nDataset preparation complete! Created {yaml_path}")

if __name__ == "__main__":
    model_dir = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path,
                        default=model_dir.parent / 'dataset' / 'VISEM_Tracking_Train_v4',
                        help='Extracted VISEM dataset directory containing Train/.')
    parser.add_argument('--target', type=Path, default=model_dir / 'dataset',
                        help='Output directory for the YOLO images, labels, and dataset.yaml.')
    parser.add_argument('--names', nargs='+',
                        help='Explicit class names in class-ID order, overriding source metadata.')
    args = parser.parse_args()
    create_yolo_dataset(args.source, args.target, args.names)
