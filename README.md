# dslr_skyglow

A Python tool that measures night-sky surface brightness (mag/arcsec²) from raw DSLR photos.
You photograph the zenith and a star field with the same camera settings; the tool calibrates the frames,
finds the camera's photometric zero point from catalogue stars, and converts the sky level to magnitudes.

Written and tested for a Canon EOS 200D Mark II (CR3 files) with a fixed, untracked tripod.

**Status:** working end to end; validated on synthetic data and on real frames. Not yet compared with an SQM.

## How it works

1. **Extract the linear green channel:** Reads the raw `.CR3` sensor data, crops it to match Canon's JPEG dimensions (so pixel coordinates align with `astrometry.net` plate solves), subtracts the black level, and averages the two green Bayer photosites as a linear approximation to the Johnson $V$ band (in ADU per raw pixel).

2. **Calibrate frames:** Subtracts a master dark to remove thermal signal and bias, and divides by a normalised master flat to correct for lens vignetting and pixel-to-pixel sensitivity variations.

3. **Determine the photometric zero point ($\text{ZP}$):** Matches plate-solved star positions against the Tycho-2 catalog (converted to Johnson $V$), measures each star's background-subtracted aperture flux $F$, and corrects for atmospheric extinction $k$ and airmass $X$:

   $$
   \text{ZP} = V + kX + 2.5\log_{10}\!\left(\frac{F}{t_{\text{exp}}}\right)
   $$

   The zero point is taken as the sigma-clipped median across isolated, well-measured stars and calibration frames.

4. **Measure zenith sky brightness ($\text{SB}$):** Computes the sigma-clipped median sky count ($\text{ADU}$) from the central patch of each calibrated zenith frame—minimising vignetting and rejecting background stars—and converts it to $\text{mag/arcsec}^2$ using the plate-solved raw pixel scale $s$ (in arcsec/pixel):

   $$
   \text{SB} = \text{ZP} - 2.5\log_{10}\!\left(\frac{\text{ADU}}{t_{\text{exp}}}\right) + 5\log_{10}(s)
   $$

5. **Log the night:** Writes one summary row per night (zero point, sky brightness, frame-to-frame spread, and pixel scale) to `skyglow_log.csv`.



## Install

Requires **Python 3.10+**.

```bash
git clone [https://github.com/srijan-basu/dslr_skyglow.git](https://github.com/srijan-basu/dslr_skyglow.git)

cd dslr_skyglow

pip install -r requirements.txt
```

## Prepare the data for a night

### 1. Capture frames
- **Camera settings:** Use Manual mode (`M`), Manual Focus, and turn off Image Stabilization and in-camera Noise Reduction. Keep the **same ISO, exposure time, f-number, focal length, focus, and filter** across `lights`, `darks`, and `zp` frames.
- **Shoot `RAW + JPEG` for `zp` frames:** You will upload the camera-generated `.JPG` files for plate-solving and keep the matching `.CR3` files for photometry. (Canon JPEGs use a 6000×4000 crop, and `raw_loader.py` applies that exact same crop to the `.CR3` so star coordinates line up.)
- **Separate star field allowed:** `zp` frames do not need to be pointed at the zenith—any clear, star-rich patch of sky above 30° altitude works, since each star is corrected for its own airmass.

### 2. Plate-solve the `zp` JPEGs
Upload each `zp` **`.JPEG`** frame to [nova.astrometry.net](https://nova.astrometry.net/), download its star list (`axy.fits`) and WCS solution (`wcs.fits`), and rename both to match the `.CR3` filename:

- `IMG_0001.CR3` → `IMG_0001_axy.fits` and `IMG_0001_wcs.fits`

*(The `.JPG` files do not need to stay in the folder once solved.)*

### 3. Organise the night folder
Create one folder per night named `YYYY-MM-DD` (e.g. `2026-11-08`):

```text
2026-11-08/
├── lights/       # Zenith .CR3 frames
├── darks/        # Dark .CR3 frames (same ISO & exposure as lights and zp)
├── flats/        # Flat-field .CR3 frames
├── flat_darks/   # Flat-dark .CR3 frames
└── zp/           # Star-field .CR3 frames + matching <name>_axy.fits and <name>_wcs.fits
```

## Configure
Copy `config.example.json` to `config.json` (it is not committed) and fill in:

| Key | Meaning |
|---|---|
| `site.lat`, `site.lon`, `site.elevation` | Observing site (degrees, degrees, metres) |
| `site.time` | UTC time of the zp frames, ISO format, e.g. `2026-11-08T18:18:34` |
| `data_dir` | Folder of the night to process (absolute, or relative to the project) |
| `exposure_time` | Exposure of the frames in seconds |
| `ISO` | For your records |

## Run
```bash
python main.py
```
It prints the ZP of each star frame, the median ZP and the sky brightness, and logs the night to `skyglow_log.csv`.
Columns you add to the CSV by hand (AQI, notes, ...) are kept when a night is re-run.

**Catalogue caching:** The first run requires an internet connection to query the Tycho-2 catalogue from VizieR. Results are automatically cached as .ecsv files inside <night>/catalog_cache/, so subsequent runs on the same night work offline.

## Limitations

- **Fixed metadata in `config.json`:** Exposure time and capture time are read from `config.json` rather than `.CR3` EXIF headers. Every `lights`, `darks`, and `zp` frame in a night must use the same exposure time.

- **Single timestamp for airmass:** One `site.time` is used to calculate star altitudes and airmasses across all `zp` frames. Because stars shift across the sky as Earth rotates, keep all `zp` frames within about 15 minutes of `site.time` so the airmass error stays small.

- **Assumed atmospheric extinction:** The extinction coefficient `k` is fixed (default `0.25` mag/airmass) rather than measured per night; haze, humidity, or smoke will bias the zero point and resulting sky brightness.

- **Spectral mismatch:** The DSLR Bayer green channel only approximates the Johnson $V$ band (with no colour-term correction), and urban artificial lighting has a very different spectrum from reference stars.

- **Statistical error only:** The logged `sb_err` reflects frame-to-frame spread across zenith images and does not include systematic uncertainties (such as extinction or colour-band error).

- **No stray-light correction:** Glare from nearby streetlights, buildings, or windows entering the lens is not modelled or removed.