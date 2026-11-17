import json
import numpy as np
from pathlib import Path
from src.raw_loader import load_green
from src.calibration import calibrate, make_master, make_master_flat
from src.calibrate_zp import zp
from src.star_catalog import build_star_catalog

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
        stars=build_star_catalog(axy_path, wcs_path, site["time"], site)

        zps.append(zp(z_calibrated, stars, cfg["exposure_time"], w))

    print(f"{'Sl no.':<5}{'ZP(mag)':10}{'err':8}{'stars used':5}")
    for i, (zp_med, err, n) in enumerate(zps, start=1):
        print(f"{i:<5}{zp_med:10.5f}{err:8.3f}{n:5d}")

    #TODO: Add the final skybrightness calculations.

if __name__ == "__main__":
    main()

