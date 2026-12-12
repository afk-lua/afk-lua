from PIL import Image;import glob,os
f=[Image.open(p) for p in sorted(glob.glob('f/*.png'))]
d=[42 if i%3 else 41 for i in range(len(f))]
for q in (75,):
    f[0].save('../dragon.webp',save_all=True,append_images=f[1:],duration=d,loop=0,quality=q,method=4,alpha_quality=90,allow_mixed=False)
    print(q,len(f),os.path.getsize('../dragon.webp')/1e6)
