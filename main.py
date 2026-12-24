import json
import numpy as np
from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS, utils
from src.raw_loader import load_green
from src.calibration import calibrate, make_master, make_master_flat
from src.calibrate_zp import zp
from src.star_catalog import build_star_catalog
from src.sky_brightness import skyglow
from src.photometry_tools import clipped_median
from src.results import log

ROOT = Path(__file__).resolve().parent

#Load the config file
def load_config():
    path = ROOT / "config.json"
    if not path.exists():
        print(f"Copy the config.example.json to config.json and change the parameters to fit your sepcifications")
    with open(path) as f:
        return json.load(f)

#fetch file paths
def get_files(folder, pattern="*.CR3"):
    files = sorted(Path(folder).glob(pattern))
    if not files:
        raise FileNotFoundError(f"No files matching {pattern} in {folder}")
    return files


def main():
    cfg = load_config()
    data_dir = ROOT / cfg["data_dir"]
    site = cfg["site"]

    #Load raw frames 
    lights = get_files(data_dir/"lights")
    darks  = get_files(data_dir/"darks")
    flats  = get_files(data_dir/"flats")
    flat_darks = get_files(data_dir/"flat_darks")
    zp_frames = get_files(data_dir/"zp")
    print(f"Found {len(lights)} lights, {len(darks)} darks, {len(flats)} flats, {len(flat_darks)} flat darks, {len(zp_frames)} zp_frames")

    #Make master frames for calibration
    master_dark=make_master(darks)
    master_flat=make_master_flat(flats, flat_darks)

    #Calculate the ZP
    #Uses seperate axy.fits and wcs.fits for each zp frame
    zps=[]
    for z in zp_frames:
        z_calibrated = calibrate(z, master_dark, master_flat)
        _,w=load_green(z)
        axy_path = data_dir/"zp"/f"{z.stem}_axy.fits"
        wcs_path = data_dir/"zp"/f"{z.stem}_wcs.fits"
        #Create ref star catalog
        stars=build_star_catalog(axy_path, wcs_path, site["time"], site, cache_dir=data_dir/"catalog_cache", mag_max=12)

        zps.append(zp(z_calibrated, stars, cfg["exposure_time"], w, snr_min = 12))

    print(f"{'Slno.':<6}{'ZP(mag)':^10}{'err':^8}{'stars used':^10}")
    for i, (zp_med, err, n) in enumerate(zps, start=1):
        print(f"{i:<6}{zp_med:^10.5f}{err:^8.3f}{n:^10d}")

    zp_med= np.median([row[0] for row in zps])
    print(f"Median zp: {zp_med}")

    #Calculate the pixel scale in arcsec per pixel from wcs.fits
    #Using the last zp frame as pixel scale will remain same for lens and focal length
    with fits.open(wcs_path) as h:
        w = WCS(h[0].header, naxis=2)
        pxl_scl=float(np.mean(utils.proj_plane_pixel_scales(w)) * 3600)

    #Calculate the skybrightness in mag/arcsec^2 and print
    sb=[]
    for l in lights:
        frame = calibrate(l, master_dark, master_flat)
        sb.append(skyglow(frame, cfg["exposure_time"], zp_med, pxl_scl))

    print(f"{'Slno.':<6}{'SkyGlow(mag/arcsec^2)':^20}")
    for i, sbs in enumerate(sb, start=1):
        print(f"{i:<6}{sbs:^20.5f}")

    sb_med,sb_sprd,_ = clipped_median(sb)
    print(f"Sky Brightness(mag/arcsec^2)={sb_med:.5f}\tspread={sb_sprd:.5f}")

    #Log the results
    print(f"logging night: {str(data_dir.name)} ...")
    log(ROOT/"skyglow_log.csv",dict(night=data_dir.name, zp=round(zp_med,5), sb=round(sb_med,5), sb_err=round(sb_sprd, 5), pixel_scale=pxl_scl))
    print("Night succesfully logged in skyglow_log.csv")
if __name__ == "__main__":
    main()

