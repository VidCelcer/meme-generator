# 🐳 Meme Generator (Docker)

Spletna aplikacija za izdelavo memov v klasičnem formatu (zgornji + spodnji tekst).
Napisana v **Pythonu 3.12** z ogrodjem **Flask** in knjižnico **Pillow**, zagnana v **Docker** kontejnerju.

## Funkcionalnosti
- nalaganje slike prek HTML obrazca (PNG, JPG, GIF, WEBP, BMP, do 10 MB)
- vnos zgornjega in spodnjega teksta
- generiranje nove slike (bel tekst z neprekinjeno črno obrobo, samodejna velikost in prelom vrstic)
- prikaz mema v brskalniku + prenos kot PNG
- pasica, ki pokaže, da aplikacija teče v Docker kontejnerju (z ID-jem kontejnerja)
- `/health` endpoint za preverjanje delovanja

## Kako poteka obdelava
1. **Prejem datoteke**: Flask sprejme `multipart/form-data` POST na `/generate` (`request.files["image"]`).
2. **Obdelava**: Pillow odpre sliko v pomnilniku, popravi orientacijo (EXIF), pretvori v RGB in prilagodi velikost.
   Tekst se pretvori v velike črke, razbije v vrstice in nariše z obrobo (`ImageDraw.text(..., stroke_width=...)`).
3. **Vrnitev slike**: rezultat se shrani kot PNG v pomnilnik, kodira v base64 in prikaže na strani `result.html`.

## Zagon z Dockerjem
```bash
docker build -t meme-generator .
docker run -p 5000:5000 meme-generator
```
Nato odpri <http://localhost:5000>.

### Z docker compose
```bash
docker compose up --build
```

### Preverjanje
```bash
docker ps
curl http://localhost:5000/health
```

## Struktura
```
meme-generator/
├── app.py                 # Flask aplikacija + obdelava s Pillow
├── templates/             # HTML predloge (obrazec, rezultat)
├── static/style.css
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── .github/workflows/docker-build.yml   # CI: docker build ob vsakem pushu
```

## CI
GitHub Actions ob vsakem pushu na `main` zgradi Docker sliko, zažene kontejner in preveri `/health`.
