# wan-2.2-5b-va-comfyui-o-rnatish

Heat_uz brendi uchun qisqa reklama multfilmi: boshida olovi bor qozon qahramon muzlagan uyni isitadi.

Repozitoriy nomida Wan 2.2 va ComfyUI bor, lekin ular bu yerda yo'q: ularga NVIDIA videokarta kerak edi. Video o'rniga Blender (3D) va kod bilan yasalgan.

## Nima qayerda

| Joyi | Nima |
|---|---|
| `heat_uz/heat_uz_3d.mp4` | Tayyor 3D video: diktor, subtitr, musiqa (20 soniya, 1080×1920) |
| `heat_uz/heat_uz_multfilm.mp4` | Birinchi, 2D variant |
| `heat_uz/scenes/` | 2D variantning 4 ta sahnasi alohida |
| `heat_uz/ovoz/` | Diktor ovozi, har sahnaga bittadan |
| `heat_uz/src3d/` | 3D videoning kodi |
| `heat_uz/src/` | 2D videoning kodi |

## 3D videoni qayta yasash

Kerak: Python 3.11, ffmpeg va `pip install bpy==5.0.1 fonttools numpy`.

```bash
cd heat_uz/src3d
mkdir -p work/frames
RES=576x1024 SPP=9 python film.py work/frames all   # 480 kadr, 4 yadroli protsessorda 1,5 soatcha
./redo.sh work/frames work/redo python              # qora devorli buzuq kadrlarni topib, qayta hisoblaydi
python audio3d.py work/music.wav
python subs.py work/s.ass
./compose.sh work/frames work ../heat_uz_3d.mp4
```

Uzoq to'xtovsiz hisoblashda ba'zi kadrlarda xona devori qora chiqib qolgan. Sababi aniqlanmagan, shuning uchun `redo.sh` ni o'tkazib yubormang.

## Litsenziyalar

- **Ovoz** ElevenLabs'ning bepul tarifida yozilgan. Reklamada ishlatishdan oldin ularning shartlarini tekshiring.
- **Baloo 2 shrifti** SIL Open Font License asosida: `heat_uz/BALOO2-LICENSE.txt`.
