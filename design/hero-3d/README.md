# Ruang interview 3D

Sumber film pembuka landing dan pose Gembul di ruang interview (K-40).

| File | Isi |
|---|---|
| `lib.py` | Alat bantu bentuk, material, dan bulu |
| `cat.py` | Gembul |
| `room.py` | Koridor, pintu, ruangan, dan perabot |
| `engine.py` | Pengaturan render, cahaya, dan kamera |
| `film.py` | Gerak kamera, pintu, dan kursi (217 frame, 24 fps) |
| `avatar.py` | Pose diam untuk ruang interview, persona Ramah dan Tegas |

## Render ulang

Butuh Python 3.13, `bpy` 5.3, GPU NVIDIA, ffmpeg, dan ImageMagick.

```bash
python3.13 -m venv ~/.cache/ib-blender && ~/.cache/ib-blender/bin/pip install bpy numpy
```

```bash
./render.sh
```

```bash
./encode.sh
```

`render.sh` butuh lebih dari satu jam di RTX 3050. Aman dihentikan: frame yang sudah jadi tidak dirender ulang. `encode.sh` menulis hasilnya ke `apps/web/public/hero`.
